"""Measure the pinned Tripo source PNGs. Does not modify pixels or contact any service."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1] / "inputs" / "tripo"
ACTORS = ("Gipi", "Gemini", "Claude")
VIEWS = ("front", "left", "back", "right")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify_files():
    data = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    require(data["slots"] == list(VIEWS), "Changed view order")
    require(
        data["task"] == "multiview_to_model"
        and data["settings"]
        == {
            "family": "smart_mesh",
            "model_version": "Nexus-v2.0-20260801",
            "texture": False,
            "quad": True,
            "face_limit": 20000,
        },
        "Unexpected recipe",
    )
    files = {}
    for item in data["sets"]:
        actor, part = item["character"], item["part"]
        require(actor in ACTORS and part in ("head", "body"), "Unexpected actor or part")
        require(set(item["images"]) == set(VIEWS), "Missing view")
        for slot in VIEWS:
            meta = item["images"][slot]
            key = f"{actor}/{part}/{slot}.png"
            p = ROOT / key
            require(
                key == meta["path"] and key not in files and p.is_file() and not p.is_symlink(), key
            )
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            require(digest == meta["sha256"], f"Source hash mismatch: {key}")
            with Image.open(p) as im:
                require(im.format == "PNG" and im.size == (meta["width"], meta["height"]), key)
                im.verify()
            files[key] = digest
    require(len(files) == 24 and len(set(files.values())) == 24, "Expected 24 distinct images")
    # Guest references share this parent but have no entries in the trio manifest.
    trio_pngs = {
        p.relative_to(ROOT).as_posix()
        for actor in ACTORS
        for p in (ROOT / actor).rglob("*.png")
    }
    require(set(files) == trio_pngs, "Extra PNG in trio inputs")
    sums = (ROOT / "SHA256SUMS").read_text(encoding="utf-8").splitlines()
    require(
        len(sums) == 24 and set(sums) == {digest + "  " + k for k, digest in files.items()},
        "Manifest drift",
    )


def read(actor, part, v):
    with Image.open(ROOT / actor / part / (v + ".png")) as im:
        return np.array(im.convert("RGB"), dtype=int)


def largest(mask):
    labels, n = ndi.label(mask, np.ones((3, 3)))
    require(n > 0, "No foreground component at annotation")
    return labels == np.bincount(labels.ravel())[1:].argmax() + 1


def bounds(a, threshold=28, whole=False):
    pad = 20 if whole else 16
    mask = np.max(abs(a - np.median(a[:pad, :pad], (0, 1))), 2) > threshold
    y, x = np.where(mask if whole else largest(mask))
    return [int(x.min()), int(y.min()), int(x.max()), int(y.max())]


def pupil(a, pt, amber):
    x, y = pt
    w, h = (36, 24) if amber else (46, 36)
    r, g, b = a[y - h : y + h, x - w : x + w].transpose(2, 0, 1)
    if amber:
        weights = (r < 133) & (g < 94) & (b < 126) & (np.hypot(*np.ogrid[-h:h, -w:w]) < 11)
    else:
        weights = np.maximum(0, b - r - 37) * np.maximum(0, np.minimum(b, g) - r + 4)
    require(weights.sum() >= 5, "Unreliable pupil mask")
    j, i = np.indices(weights.shape)
    return [
        round(float(x - w + (i * weights).sum() / weights.sum()), 2),
        round(float(y - h + (j * weights).sum() / weights.sum()), 2),
    ]


def face(actor, info):
    a = read(actor, "head", "front")
    p, q = [pupil(a, t, actor == "Claude") for t in info["eyes"]]
    dy = info["chin"] - (p[1] + q[1]) / 2
    ratio = (q[0] - p[0]) / dy
    off = abs(p[1] - q[1]) / dy
    x, y, X, Y = bounds(a, 32)
    require(
        0.76 <= ratio <= 0.93
        and off <= 0.02
        and min(x, y, a.shape[1] - X - 1, a.shape[0] - Y - 1) > 1,
        f"{actor} face",
    )
    return dict(
        pupilProxy=[p, q], spacingRatio=round(ratio, 4), heightDifferenceRatio=round(off, 4)
    )


def side(actor, v, marks):
    x, e, ear, chin = marks
    a = read(actor, "head", v)
    r, g, b = a[e - 40 : e + 16, x - 72 : x + 72].transpose(2, 0, 1)
    _, i = np.nonzero(largest((r < 122) & (g < 90) & (b < 114)))
    start, end = int(x - 72 + i.min()), int(x - 72 + i.max())
    width = end - start + 1
    gap = abs(ear - (end if v == "left" else start))
    require(width / (chin - e) <= 0.30 and gap / (chin - e) >= 0.50, f"{actor} {v} eye")
    return dict(
        lashX=[start, end],
        widthRatio=round(width / (chin - e), 3),
        templeRatio=round(gap / (chin - e), 3),
    )


def sleeve_angles(a):
    r, g, b = a.transpose(2, 0, 1)
    sleeve = (r > g * 1.6) & (g < 105) & (b < 125) & (r > 65)
    samples = []
    for y in range(218, 360, 2):
        xs = np.where(sleeve[y])[0]
        runs = [
            chunk for chunk in np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1) if len(chunk) > 4
        ]
        if len(runs) >= 3:
            samples.append([y, runs[0].mean(), runs[-1].mean()])
    yy, x1, x2 = np.array(samples).T
    return [
        round(float(abs(np.arctan(np.polyfit(x, yy, 1)[0]) * 180 / np.pi)), 2) for x in (x1, x2)
    ]


def body(actor, views):
    # Retain the original two height conventions for comparison with historical QA.
    tpose = actor == "Gipi"
    out = {}
    for v in VIEWS:
        a = read(actor, "body", v)
        x, y, X, Y = bounds(a, whole=tpose)
        height = Y - y + int(tpose)
        pct = {k: round(100 * (j - y) / height, 3) for k, j in views[v].items()}
        if v == "front":
            reference = pct
        diff = {k: round(pct[k] - reference[k], 3) for k in pct}
        err = max(abs(delta) for delta in diff.values())
        require(
            err <= (1 if tpose else 2) and min(x, y, a.shape[1] - X - 1, a.shape[0] - Y - 1) > 0,
            f"{actor} {v} body",
        )
        rec = dict(bbox=[x, y, X, Y], normalizedPct=pct, deltaPP=diff, maxAbsPP=err)
        if not tpose and v in ("front", "back"):
            angles = sleeve_angles(a)
            require(all(35 <= j <= 45 for j in angles), f"{actor} {v} arms")
            rec["sleeveDegrees"] = angles
        out[v] = rec
    return out


def measure():
    verify_files()
    annotations = json.loads((ROOT / "landmarks.json").read_text(encoding="utf-8"))
    result = {}
    for actor in ACTORS:
        m = annotations[actor]
        row = dict(
            front=face(actor, m["front"]),
            profile={v: side(actor, v, m["profile"][v]) for v in ("left", "right")},
            body=body(actor, m["body"]),
        )
        result[actor] = row
        print(
            actor,
            "iris",
            row["front"]["spacingRatio"],
            "profile widths",
            [d["widthRatio"] for d in row["profile"].values()],
            "body max pp",
            max(d["maxAbsPP"] for d in row["body"].values()),
        )
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--save",
        type=Path,
        help="Write a new measurement file instead of comparing with the published report",
    )
    opt = cli.parse_args()
    report = measure()
    if opt.save:
        with opt.save.open("x", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
    else:
        require(
            report == json.loads((ROOT / "measurements.json").read_text(encoding="utf-8")),
            "Changed input measurements",
        )
    print("PASS  24 PNGs, 6 input sets and all annotated limits")
