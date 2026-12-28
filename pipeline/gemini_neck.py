"""Build a copy of Gemini 01 with a soft toon ramp on the two neck materials."""

import argparse
from pathlib import Path
from shutil import copyfile
from struct import pack

from PIL import Image
from pmx import Model, Reader, check, vertices

RAMP = "NeckLight.png"
NECK = {"BarLapPillowCover:Yoke", "BarLapPillowSkin"}


def make_ramp():
    # Keep the shared toon1 endpoints and ease through the old colour step.
    strip = Image.new("RGB", (16, 64))
    for row in range(64):
        u = max(0, min(1, (1 - row / 63 - .08) / .85))
        value = round(205 + 50 * u * u * (3 - 2 * u))
        strip.paste((value,) * 3, (0, row, 16, row + 1))
    return strip


def relight(data):
    model = Model(data)
    model.check_release("Gemini", current=True)
    reader = Reader(data)
    reader.pos = model.end_names
    reader.text()
    reader.text()
    vertices(reader)
    reader.take(4 * reader.count())
    offset = reader.pos
    names = [reader.text() for _ in range(reader.count())]
    if RAMP not in names:
        names.append(RAMP)
    out = bytearray(data[:offset])
    out.extend(pack("<i", len(names)))
    for name in names:
        encoded = name.encode("utf8")
        out.extend(pack("<i", len(encoded)) + encoded)

    # Copy all other material fields and the skeleton through EOF unchanged.
    start = reader.pos
    found = set()
    for _ in range(reader.count()):
        key = reader.text()
        reader.text()
        reader.take(11 * 4 + 1 + 5 * 4 + 4 + 4 + 1)
        toon = reader.pos
        shared, = reader.read("B")
        index, = reader.read("B" if shared else "i")
        if key in NECK:
            check((shared, index) in [(1, 0), (0, names.index(RAMP))],
                  f"Unexpected toon setting for {key}")
            out.extend(data[start:toon])
            out.extend(pack("<Bi", 0, names.index(RAMP)))
            start = reader.pos
            found.add(key)
        reader.text()
        reader.count()
    check(found == NECK, "Both neck materials are required")
    out.extend(data[start:])
    return bytes(out)


def build(source, output):
    data = relight((source / "Gemini.pmx").read_bytes())
    actor = Model(data)
    actor.check_release("Gemini", current=True)
    files = {"portrait.png", *actor.textures} - {RAMP}
    check(all((source / f).is_file() for f in files), "Missing source textures")
    output.mkdir(parents=True, exist_ok=False)
    for name in files:
        copyfile(source / name, output / name)
    make_ramp().save(output / RAMP)
    (output / "Gemini.pmx").write_bytes(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.source, args.output)
