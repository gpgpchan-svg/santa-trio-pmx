"""Validate the published model pack using the Python standard library."""

import argparse
import hashlib
import struct
import sys
import zlib
from pathlib import Path

from pmx import MODELS, Model, check

HERE = Path(__file__).resolve().parent
DEFAULT_MODELS = HERE.parent / "models"
BODY01_SIZES = {
    "Body01.png": (2048, 2048), "Knit01.png": (2048, 2048),
    "Velvet01.png": (3072, 3072), "SkyTrim.png": (1024, 1152),
    "Flush.png": (256, 256), "Lacquer.png": (256, 256),
}


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def manifest(baseline=False, *, r4=False):
    name = "source/BASELINE.sha256" if baseline else ("source/R4.sha256" if r4 else "models.sha256")
    lines = (HERE.parent / name).read_text(encoding="utf-8").splitlines()
    hashes = {path.removeprefix("./"): digest for digest, path in (s.split("  ", 1) for s in lines)}
    check(len(lines) == len(hashes) == (49 if baseline else 52 if r4 else 61), "Invalid release manifest")
    return hashes


def png(data, portrait, texture_size=(1024, 1024)):
    check(data.startswith(b"\x89PNG\r\n\x1a\n"), "Bad PNG signature")
    offset, size = 8, None
    pixels = bytearray()
    while True:
        start = offset
        check(start + 12 <= len(data), "Truncated PNG")
        length, kind = struct.unpack_from(">I4s", data, start)
        offset = start + 12 + length
        check(offset <= len(data), "Truncated PNG chunk")
        chunk = data[start+8:offset-4]
        crc, = struct.unpack_from(">I", data, offset-4)
        check(zlib.crc32(kind + chunk) == crc, f"Bad PNG checksum for {kind!r}")
        if kind == b"IHDR":
            check(start == 8 and length == 13, "Invalid PNG header")
            w, h, depth, color, comp, filt, interlace = struct.unpack(">II5B", chunk)
            check((w, h) == ((645, 760) if portrait else texture_size), "Unexpected PNG size")
            check(depth == 8 and color in (2, 6) and comp == filt == interlace == 0,
                  "Expected 8-bit RGB or RGBA, non-interlaced PNG")
            stride = 1 + w * (4 if color == 6 else 3)
            size = stride * h
        elif kind == b"IDAT":
            pixels.extend(chunk)
        elif kind == b"IEND":
            check(not length and offset == len(data), "Bad PNG end")
            break
        check(size is not None, "Missing PNG header")
    check(size and pixels, "No image data")
    decoder = zlib.decompressobj()
    raw = decoder.decompress(pixels, size + 1)
    check(decoder.eof and not decoder.unused_data and len(raw) == size, "Invalid image stream")
    check(max(raw[::stride]) <= 4, "Invalid PNG row filter")


def validate_actor(actor, files, hashes, *, current=False):
    pmx_file = actor + ".pmx"
    check(pmx_file in files, f"Missing {pmx_file}")
    model = Model(files[pmx_file])
    model.check_release(actor, current=current)
    sizes = BODY01_SIZES if current and actor in MODELS.values() else {}
    if current and actor == "Gemini":
        sizes = {**sizes, "GemProfile.png": (1060, 1484), "Prism01.png": (512, 1024),
                 "Lash.png": (512, 512), "NeckLight.png": (16, 64)}
    check(set(files) == {pmx_file, "portrait.png", *model.textures},
          f"{actor} has missing or extra model files")
    for name, data in files.items():
        if name != pmx_file:
            try:
                png(data, name == "portrait.png", sizes.get(name, (1024, 1024)))
            except (ValueError, zlib.error) as exc:
                raise ValueError(f"{actor}/{name} - {exc}") from exc
        relative = actor + "/" + name
        check(hashes.get(relative) == sha256(data), f"Release hash mismatch for {relative}")
    print(f"{actor} OK  {model.vertices} vertices  {model.triangles} triangles  "
          f"{len(model.textures)} textures  {len(model.bones)} bones  "
          f"{len(model.morphs)} morphs  {len(model.bodies)} bodies  "
          f"{model.joints} joints  max weight error {model.max_error:.3g}")
    return model


def verify(root, baseline=False, *, r4=False):
    hashes = manifest(baseline, r4=r4)
    for actor in MODELS.values():
        folder = root / actor
        check(folder.is_dir() and not folder.is_symlink(), f"Missing model directory {actor}")
        files = {}
        for p in folder.iterdir():
            check(p.is_file() and not p.is_symlink() and p.stat().st_size <= 16*1024*1024,
                  f"Unexpected directory, link or oversized file in {actor}")
            files[p.name] = p.read_bytes()
        validate_actor(actor, files, hashes, current=not (baseline or r4))
    print(f"PASS  {len(hashes)} files")


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("models", nargs="?", type=Path, default=DEFAULT_MODELS)
    args.add_argument("--baseline", action="store_true", help="Check the 49-file pre-fit pack")
    options = args.parse_args()
    try:
        verify(options.models, baseline=options.baseline)
    except (ValueError, OSError, struct.error, zlib.error) as exc:
        sys.exit(f"FAIL  {exc}")
