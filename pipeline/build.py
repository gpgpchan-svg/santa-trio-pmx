"""Recreate the pre-fit trio from an R1G.1 folder or ZIP and three portraits."""

import argparse
import contextlib
import struct
import sys
import zipfile
from itertools import combinations
from pathlib import Path

from pmx import ALIAS, MODELS, SKIRT, TOUCH_MASK, Model, check, region
from verify import DEFAULT_MODELS, manifest, sha256, validate_actor

SOURCE_PMX = {
    "GPT": "30d78fb50036201623684068c104442ea8584004a9dfa3b244f7b0509c03c5d8",
    "Gem": "269c3bad274b2a84061edabb52928ce48087b6e89ea0344b24285b8dedc2f388",
    "Clo": "4c6ba5e5aceefde30d64c356e5571d38ef129a0dd928e6409626db877f2e6132",
}


def text(value):
    encoded = value.encode("utf-8")
    return struct.pack("<i", len(encoded)) + encoded


def collision_pairs(model):
    return {(i, j) for (i, a), (j, b) in combinations(enumerate(model.bodies), 2)
            if a.mask & (1 << b.group) and b.mask & (1 << a.group)}


def convert(data, model, actor):
    # Offsets refer to the original bytes. Insertions do not renumber anything.
    check(ALIAS not in model.morphs, "Source already contains the speech alias")
    alias = text(ALIAS)*2 + struct.pack("<BBiif", 3, 0, 1, model.morphs.index("あ"), 1.0)
    patches = [
        (17, model.end_names, text("Singularity " + actor)*2),
        (model.morph_offset, model.morph_offset + 4, struct.pack("<i", len(model.morphs)+1)),
        (model.end_morphs, model.end_morphs, alias),
    ]
    for body in model.bodies:
        name = SKIRT.get(body.name, body.name)
        if name != body.name:
            patches.append((body.start, body.fields, text(name)*2))
        if region(name):
            check(body.mode == 2, f"Unexpected source mode for {name}")
            patches.append((body.fields+64, body.fields+65, b"\x01"))
        if region(name) == "chest":
            check(body.mask == 0, f"Unexpected source mask for {name}")
            patches.append((body.fields+5, body.fields+7, struct.pack("<H", TOUCH_MASK)))

    chunks, cursor = [], 0
    for start, end, replacement in sorted(patches):
        check(cursor <= start <= end <= len(data), "Overlapping PMX changes")
        chunks.extend((data[cursor:start], replacement))
        cursor = end
    chunks.append(data[cursor:])
    return b"".join(chunks)


def read_file(path):
    check(path.is_file() and not path.is_symlink() and path.stat().st_size <= 16*1024*1024,
          f"Missing or invalid file {path.name}")
    return path.read_bytes()


def load(source, relative):
    if isinstance(source, Path):
        return read_file(source / relative)
    check(source.namelist().count(relative) == 1, f"Missing or duplicate {relative}")
    check(source.getinfo(relative).file_size <= 16*1024*1024, f"Large file {relative}")
    return source.read(relative)


def assemble(source, portraits):
    hashes = manifest(baseline=True)
    output = {}
    for src, actor in MODELS.items():
        raw = load(source, f"{src}/{src}-Bar-R1.pmx")
        check(sha256(raw) == SOURCE_PMX[src], f"Expected R1G.1 PMX for {src}")
        model = Model(raw)
        final = convert(raw, model, actor)
        files = {name: load(source, f"{src}/{name}") for name in model.textures}
        files[actor + ".pmx"] = final
        files["portrait.png"] = read_file(portraits / actor / "portrait.png")
        parsed = validate_actor(actor, files, hashes)
        check(collision_pairs(parsed) == collision_pairs(model), "Collision pairs changed")
        output[actor] = files
    return output


def build(args):
    if not args.check_only:
        check(not args.output.exists(), "Choose a new output directory")
    # Never extract arbitrary ZIP members or copy unrelated files from the source.
    with contextlib.ExitStack() as stack:
        source = args.source
        if not source.is_dir():
            source = stack.enter_context(zipfile.ZipFile(source))
        output = assemble(source, args.portraits)
    if args.check_only:
        print("PASS  Rebuilt 49 baseline files in memory")
        return
    args.output.mkdir(parents=True, exist_ok=False)
    for actor, files in output.items():
        folder = args.output / actor
        folder.mkdir()
        for name, blob in files.items():
            with (folder / name).open("xb") as f:
                f.write(blob)
            check((folder / name).read_bytes() == blob, f"Copy failed for {actor}/{name}")
    print("PASS  Wrote 49 baseline files")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path, help="Folder or ZIP with GPT/, Gem/ and Clo/")
    cli.add_argument("--portraits", type=Path, default=DEFAULT_MODELS,
                     help="Root with <actor>/portrait.png for each actor")
    cli.add_argument("--output", type=Path, default=Path("rebuilt-base"),
                     help="New output directory (default: rebuilt-base)")
    cli.add_argument("--check-only", action="store_true", help="Validate in memory without writing")
    try:
        build(cli.parse_args())
    except (OSError, ValueError, struct.error, zipfile.BadZipFile) as exc:
        sys.exit(f"FAIL  {exc}")
