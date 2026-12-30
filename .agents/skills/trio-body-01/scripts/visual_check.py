"""Compare locked PMX renders. Never resize, align or edit an input for measurement."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

import cv2 as cv
import numpy as np


def read_frame(filename, background, tolerance):
    data = Path(filename).read_bytes()
    image = cv.imdecode(np.frombuffer(data, np.uint8), cv.IMREAD_UNCHANGED)
    if image is None or image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] not in (3, 4):
        raise ValueError(f"Expected an 8-bit RGB/RGBA image: {filename}")
    bgr = image[:, :, :3]
    if image.shape[2] == 4 and image[:, :, 3].min() < 128:
        alpha = image[:, :, 3]
        mask = cv.compare(alpha, 128, cv.CMP_GE)
        a = alpha[:, :, None].astype(np.float32) / 255
        bgr = np.rint(bgr * a + 128 * (1 - a)).astype(np.uint8)
        mode = "alpha"
    elif background is not None:
        mask = cv.bitwise_not(cv.inRange(bgr, tuple(c - tolerance for c in background),
                                       tuple(c + tolerance for c in background)))
        mode = "flat"
    else:
        raise ValueError(f"Provide real alpha or specify --background for a flat backdrop: {filename}")
    if cv.countNonZero(mask) in (0, mask.size):
        raise ValueError(f"Empty foreground or no background: {filename}")
    return bgr, mask, {"file": str(filename), "sha256": sha256(data).hexdigest(), "mask": mode}


def compare(a, b):
    def edge(mask):
        return cv.subtract(mask, cv.erode(mask, np.ones((3, 3), np.uint8)))

    def distance(src, dst):
        field = cv.distanceTransform(255 - dst, cv.DIST_L2, cv.DIST_MASK_PRECISE)
        return cv.mean(field, mask=src)[0]

    x, y = a[1], b[1]
    ex, ey = edge(x), edge(y)
    delta = cv.absdiff(a[0], b[0]).max(axis=2)
    return {
        "iou": cv.countNonZero(x & y) / cv.countNonZero(x | y),
        "mean_boundary_px": (distance(ex, ey) + distance(ey, ex)) / 2,
        "silhouette_pixels_changed": cv.countNonZero(x ^ y),
        "mean_max_channel_delta": float(delta.mean()),
        "max_channel_delta": int(delta.max()),
    }, delta


def region(delta, roi):
    h, w = delta.shape
    if roi:
        x, y, rw, rh = roi
        if min(x, y) < 0 or min(rw, rh) < 1 or x + rw > w or y + rh > h:
            raise ValueError("ROI outside the image")
        return roi
    side = max(1, min(w, h) // 4)
    # Enforce a complete window even for changes next to a frame boundary.
    sums = cv.integral(delta, sdepth=cv.CV_64F)
    scores = sums[side:, side:] - sums[:-side, side:] - sums[side:, :-side] + sums[:-side, :-side]
    if scores.max() == 0:
        return [(w-side)//2, (h-side)//2, side, side]
    x, y = cv.minMaxLoc(scores)[3]
    return [x, y, side, side]


def strip(frames, heat, caption, crop=None):
    tiles = []
    for image, label in zip([*frames, heat], ("Reference", "Before", "After", "Change x2")):
        tile = np.full((330, 320, 3), (39, 29, 20), np.uint8)
        if image is not None:
            if crop:
                x, y, w, h = crop
                image = image[y:y+h, x:x+w]
            h, w = image.shape[:2]
            scale = min(316 / w, 294 / h)
            size = (max(1, round(w * scale)), max(1, round(h * scale)))
            thumb = cv.resize(image, size, interpolation=cv.INTER_AREA if scale < 1 else cv.INTER_NEAREST)
            x, y = (320 - size[0]) // 2, 32 + (294 - size[1]) // 2
            tile[y:y+size[1], x:x+size[0]] = thumb
        cv.putText(tile, label if image is not None else "No aligned reference",
                   (12, 22), cv.FONT_HERSHEY_SIMPLEX, .55, (222, 210, 196), 1, cv.LINE_AA)
        tiles.append(tile)
    row = cv.vconcat([np.full((36, 1280, 3), (64, 47, 30), np.uint8), cv.hconcat(tiles)])
    cv.putText(row, caption, (12, 25), cv.FONT_HERSHEY_SIMPLEX, .55, (247, 248, 244), 1, cv.LINE_AA)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--view", nargs=4, action="append", required=True,
                        metavar=("NAME", "ALIGNED_REF_OR_DASH", "BEFORE", "AFTER"))
    parser.add_argument("--background", help="Flat RGB backdrop as six hexadecimal digits")
    parser.add_argument("--tolerance", type=int, default=12)
    parser.add_argument("--roi", type=int, nargs=4, metavar=("X", "Y", "W", "H"))
    parser.add_argument("--note", default="", help="Revision, camera preset, lighting and change under review")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error("Use a fresh directory to keep prior evidence")
    if not 0 <= args.tolerance < 255:
        parser.error("Tolerance must be between 0 and 254")
    bg = None
    if args.background:
        try:
            bg = bytes.fromhex(args.background.lstrip("#"))[::-1]
        except ValueError:
            parser.error("Use RRGGBB")
        if len(bg) != 3:
            parser.error("Use RRGGBB")
    report = {"opencv": cv.__version__, "note": args.note,
              "background_rgb": args.background, "tolerance": args.tolerance, "views": []}
    overview, details = [], []
    for i, (name, ref, before, after) in enumerate(args.view, 1):
        a, b = (read_frame(f, bg, args.tolerance) for f in (before, after))
        r = None if ref == "-" else read_frame(ref, bg, args.tolerance)
        if a[0].shape != b[0].shape or (r and r[0].shape != a[0].shape):
            parser.error(f"{name}: geometry must already match, no implicit resizing")
        change, delta = compare(a, b)
        box = region(delta, args.roi)
        row = {"view": name, "before": a[2], "after": b[2], "change": change,
               "size_wh": list(a[0].shape[1::-1]), "zoom_xywh": box}
        title = name if name.isascii() else f"View {i}"
        title += f"    Before / after    IoU {change['iou']:.5f}    Edge {change['mean_boundary_px']:.3f} px"
        if r:
            row["reference"] = r[2]
            old = row["before_vs_reference"] = compare(r, a)[0]
            new = row["after_vs_reference"] = compare(r, b)[0]
            title += f"    Ref IoU {old['iou']:.5f} -> {new['iou']:.5f}"
        report["views"].append(row)
        print(title)
        heat = cv.applyColorMap(cv.convertScaleAbs(delta, alpha=2), cv.COLORMAP_INFERNO)
        frames = [r[0] if r else None, a[0], b[0]]
        overview.append(strip(frames, heat, title))
        details.append(strip(frames, heat, title, box))
    args.out.mkdir(parents=True)
    for filename, rows in (("overview", overview), ("detail", details)):
        (args.out / (filename + ".png")).write_bytes(cv.imencode(".png", cv.vconcat(rows))[1].tobytes())
    (args.out / "metrics.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
