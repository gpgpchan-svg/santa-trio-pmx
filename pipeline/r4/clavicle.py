"""Measure the baked highlight against the two shoulder roots in the exported, dressed rest pose."""

import subprocess
from pathlib import Path

import numpy as np
from pmx import Reader, read_bones

from .mesh import Mesh, S, mm


def inspect_side(m, texture, x, zroot):
    # Raycast along the front axis, then read the texture at interpolated UV coordinates.
    f = np.vstack([o.f for o in m.parts if o.tex == "Yoke.png"])
    tri = m.p[f]
    f = f[(tri[:, :, 0].min(axis=1) <= x) & (tri[:, :, 0].max(axis=1) >= x)]
    a, b, c = m.p[f].transpose(1, 0, 2)
    e = b - a
    d = c - a
    det = e[:, 0] * d[:, 2] - e[:, 2] * d[:, 0]
    heights = np.arange(zroot - 16, zroot + 9, 0.05)
    readings = []
    for z in heights:
        u = ((x - a[:, 0]) * d[:, 2] - (z - a[:, 2]) * d[:, 0]) / (det + 1e-16)
        v = (e[:, 0] * (z - a[:, 2]) - e[:, 2] * (x - a[:, 0])) / (det + 1e-16)
        hit = (u >= 0) & (v >= 0) & (u + v <= 1)
        if not hit.any():
            continue
        dist = a[:, 1] + u * e[:, 1] + v * d[:, 1]
        k = np.argmin(np.where(hit, dist, np.inf))
        uv = np.array([1 - u[k] - v[k], u[k], v[k]]) @ m.uv[f[k]]
        i, j = np.floor(uv * 1024).astype(int)
        rgb = texture[j, i, :3]
        readings.append((z, rgb @ [0.2126, 0.7152, 0.0722]))
    z, brightness = np.array(readings).T
    assert brightness.max() - np.median(brightness) > 6
    crest = np.mean(z[brightness >= brightness.max() - 0.2])
    error = (crest - zroot) * mm
    assert abs(error) < 4, (m.name, x, error)
    return dict(
        shoulderRootZ=round(zroot, 2), ridgeZ=round(crest, 2), ridgeMinusRootMM=round(error, 2)
    )


def measure(who, folder):
    m = Mesh(folder, who)
    r = Reader(m.raw)
    r.pos = m.bstart
    positions = {}
    read_bones(r, positions)
    read = "process.stdout.write(require('pngjs').PNG.sync.read(require('fs').readFileSync(process.argv[1])).data)"
    pixels = subprocess.check_output(
        ["node", "-e", read, m.folder / "Yoke.png"], cwd=Path(__file__).resolve().parent
    )
    tex = np.frombuffer(pixels, dtype=np.uint8).reshape(1024, 1024, 4)
    return {
        side: inspect_side(m, tex, positions[side][0] / S, positions[side][1] / S)
        for side in ["左肩", "右肩"]
    }
