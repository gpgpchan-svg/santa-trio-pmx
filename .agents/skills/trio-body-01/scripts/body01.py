"""Start a new working copy or check a Santa Body 01 derivative. Python 3.12, stdlib only."""
import argparse
import json
import math
import re
import struct
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "pipeline"))
from pmx import MODELS, Model, Reader, check
from verify import manifest, png, sha256

WORK = ROOT / "work" / "body01"


def field(text):
    data = text.encode("utf-8")
    return struct.pack("<i", len(data)) + data


def start(actor, base):
    check(re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,47}", actor), "Use a short ASCII asset ID")
    check(not re.fullmatch(r"CON|PRN|AUX|NUL|COM\d|LPT\d", actor, re.I), "Reserved filename")
    check(actor.casefold() not in {p.name.casefold() for p in (ROOT / "models").iterdir()},
          "Choose a new character ID")
    out = WORK / actor
    check(out.resolve() == out and not out.exists(), f"Expected a new work folder: {out}")
    donor = ROOT / "models" / base
    hashes = manifest()
    files = {}
    for path in donor.iterdir():
        check(path.is_file() and not path.is_symlink(), f"Unexpected file: {path}")
        data = path.read_bytes()
        check(hashes.get(f"{base}/{path.name}") == sha256(data), f"Changed source: {path}")
        files[path.name] = data
    raw = files.pop(base + ".pmx")
    source = Model(raw)
    source.check_release(base, current=True)
    check(set(files) == {"portrait.png", *source.textures}, "Incomplete source folder")
    # Only the two names and two comments change. Preserve everything from vertex count on.
    r = Reader(raw)
    r.read("4sf9B")
    header = raw[:r.pos]
    for _ in range(4):
        r.text()
    title = f"Singularity {actor}"
    label = f"Working copy of {base} 01"
    pmx = out / (actor + ".pmx")
    out.mkdir(parents=True, exist_ok=False)
    for name, blob in files.items():
        (out / name).write_bytes(blob)
    pmx.write_bytes(header + field(title) + field(f"{actor} - Santa Body 01")
                    + field(label) * 2 + raw[r.pos:])
    return pmx


def arm_angles(points, side):
    a, b, c = (points[side + key] for key in ("腕", "ひじ", "手首"))

    def angle(u, v):
        dx, dy = abs(v[0] - u[0]), u[1] - v[1]
        check(math.hypot(dx, dy) > 1e-6, f"Degenerate arm: {side}")
        return round(math.degrees(math.atan2(dy, dx)), 2)

    return dict(upper=angle(a, b), forearm=angle(b, c), whole=angle(a, c))


def inspect(path):
    data = path.read_bytes()
    model = Model(data)
    model.check_body01(path.stem)
    for name in [*model.textures, "portrait.png"]:
        image = path.with_name(name)
        check(image.is_file() and not image.is_symlink(), f"Missing local PNG: {name}")
        blob = image.read_bytes()
        size = struct.unpack_from(">II", blob, 16)
        check(all(0 < side <= 4096 for side in size), f"Check texture size: {name} {size}")
        png(blob, name == "portrait.png", size)
    weights = {name: model.weights[i] for i, name in enumerate(model.bones)}
    required = ["下半身", "上半身", "上半身1", "上半身2", "首", "頭"]
    for side in "左右":
        required.extend(side + key for key in ("腕", "ひじ", "手首", "足D", "ひざD", "足首D",
                                              "Knee_F", "Knee_B", "Elbow_F", "Elbow_B"))
        required.extend("Leg_" + side + key for key in "FMB")
    for key in required:
        check(weights.get(key), f"No weighted vertices for {key}")
    excluded = {}
    for name, texture, flags, triangles in model.material_slots:
        if name.endswith(".NoOutline"):
            check(not flags & 0x10 and triangles > 0, f"Check toon edge or empty slot: {name}")
            excluded[name] = dict(texture=texture, triangles=triangles)
    return dict(pmx=str(path), sha256=sha256(data), vertices=model.vertices, triangles=model.triangles,
                bones=len(model.bones), morphs=model.morphs, bodies=len(model.bodies), joints=model.joints,
                arm_degrees={s: arm_angles(model.bone_positions, s) for s in "左右"},
                max_weight_error=model.max_error, weighted_vertices={k: weights[k] for k in required},
                no_outline=excluded, textures=model.textures)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="task", required=True)
    new = commands.add_parser("start", help="Clone one verified donor under work/body01")
    new.add_argument("actor")
    new.add_argument("--base", choices=list(MODELS.values()), default="Gipi")
    commands.add_parser("check", help="Read a Body 01 PMX and its PNGs").add_argument("pmx", type=Path)
    args = cli.parse_args()
    pmx = start(args.actor, args.base) if args.task == "start" else args.pmx
    print(json.dumps(inspect(pmx), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError, KeyError, struct.error, zlib.error) as exc:
        sys.exit(f"FAIL  {exc}")
