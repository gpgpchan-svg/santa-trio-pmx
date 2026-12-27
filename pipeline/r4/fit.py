"""Fitted garment variant for the three Santa deck actors. Native units are 954 per 1.70 m."""

import json
import shutil
import struct
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
from pmx import Model, Reader

from .mesh import COVER, SKIN, Mesh, S

BASE = Path(__file__).resolve().parent

# X lateral, Y negative forward, Z up. All controls describe local forces on the dressed surface only.
# inward sweep, forward redistribution, support height, rest apex height, centre neckline relief
CONFIG = {
    "Gipi": (10.2, 5.6, 3.1, 715.0, 2.0),
    "Claude": (12.4, 7.0, 4.0, 720.0, 6.4),
    "Gemini": (4.4, 2.8, 1.8, 720.0, 1.6),
}
FIXED = {"Santa.Fixed.Bodice", "Santa.Fixed.Collar", "Santa.Form", "Santa.Fixed.Yoke"}


def ramp(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def bell(x, w):
    return np.exp(-((x / w) ** 2))


def map_surface(p, who):
    inward, forward, rise, h, drop = CONFIG[who]
    x, y, z = p.T
    d = abs(x)
    front = ramp((33 - y) / 63.0)
    zspan = ramp((z - (h - 48)) / 38) * ramp((h + 52 - z) / 40)
    envelope = front * zspan * ramp((99 - d) / 24.0)
    # The side wall rolls in towards the sternum. A finite slope at the centre keeps both halves separate.
    dx = -inward * np.tanh(x / 26.0) * envelope * (1 - 0.16 * ramp((d - 50) / 25))
    cup = bell(d - 32, 32)
    inset = ramp((-y - 4) / 38)
    dy = -forward * (0.73 * cup + 0.27 * bell(x, 66)) * inset * zspan
    dy += 1.55 * bell(x, 6.5) * inset * zspan
    dz = rise * zspan * inset * (0.18 + 0.82 * cup)
    # Shape the inside of the V over the upper chest; do not drag the gold line down with it.
    notch = bell(x, 20.0) * ramp((z - 707) / 32.0) * ramp((775 - z) / 30.0) * ramp((-y - 5) / 20)
    dz -= drop * notch
    # Lift the overlap under the neckline as the two inner edges meet.
    dy -= (
        0.38
        * forward
        * bell(d - 11, 10.0)
        * ramp((z - 715) / 24)
        * ramp((773 - z) / 24)
        * ramp((-y - 7) / 18)
    )
    # Compact support. Coordinates are identical for every coincident UV split, independent of material.
    cuff = 1 - ramp((d - 64) / 15.0) * ramp((y + 20) / 25.0)
    return p + np.stack([dx, dy, dz], 1) * (ramp((98 - d) / 19.0) * cuff)[:, None]


def position(m):
    use = np.zeros(len(m.p), bool)
    for d in m.parts:
        if d.name.startswith(COVER) or d.name in FIXED:
            use[d.ids] = True
    p = m.p.copy()
    p[use] = map_surface(p[use], m.name)
    mask = np.linalg.norm(p - m.p, axis=1) > 1e-5
    p[~mask] = m.p[~mask]
    n = m.n.copy()
    j = np.stack(
        [
            (map_surface(m.p[mask] + a, m.name) - map_surface(m.p[mask] - a, m.name)) / 0.002
            for a in np.eye(3) * 0.001
        ],
        axis=1,
    )
    assert np.linalg.det(j).min() > 0.20, np.linalg.det(j).min()
    ns = np.linalg.solve(j, m.n[mask, :, None])[:, :, 0]
    n[mask] = ns / np.linalg.norm(ns, axis=1)[:, None]
    return p, n, mask


def collar_faces(m, o):
    x, y, z = m.p.T
    c = (abs(x) < 68) & (z > 756) & (z < 802) & (y < 19)
    return c[o.f].any(1)


def extra(m, mask):
    for d in m.parts:
        if d.name in FIXED:
            active = mask[d.f].any(axis=1)
            if d.name == "Santa.Fixed.Yoke":
                active[:] = True
            if d.name == "Santa.Form":
                active |= collar_faces(m, d)
            if active.any():
                yield d, active


def bbox(uv, pad=7):
    lo = np.maximum(0, np.floor(uv.min(0) * 1024).astype(int) - pad)
    hi = np.minimum(1024, np.ceil(uv.max(0) * 1024).astype(int) + pad)
    return (*lo, *hi)


def st(s):
    b = s.encode("utf8")
    return struct.pack("<i", len(b)) + b


def named(o, key):
    s = st(key) * 2
    return replace(o, name=key, header=s + o.header[o.header_names :], header_names=len(s))


def torso_uv(p):
    x, y, z = p
    uv = (0.5 + (x + 0.002 * y) / 196, (833 - z + 0.008 * y) / 168)
    assert min(uv) > 0 and max(uv) < 1, (p, uv)
    return uv


def build(who, source, folder):
    if (folder / who).resolve() == (source / who).resolve():
        raise ValueError("Choose a separate output folder")
    m = Mesh(source, who)
    if "Yoke.png" in m.tex:
        raise ValueError("Use the original Santa Trio, not a previously fitted PMX")
    vertex_count = len(m.p)
    orig = Model(m.raw)
    orig.check_release(who)
    p, n, mask = position(m)
    out = folder / who
    out.mkdir(parents=True, exist_ok=False)
    for f in m.tex + ["portrait.png"]:
        if f != "Folded.png":
            shutil.copyfile(m.folder / f, out / f)
    # The engine toggles all cover panels but only one replacement mesh. Retain all original
    # faces and UVs in the replacement. Duplicate exactly the fixed triangles touched by support.
    top = m.part(SKIN)
    tex = m.uv[top.f]
    res = [
        bbox(tex[sel].reshape(-1, 2), 5)
        for sel in np.array_split(
            np.argsort(tex[:, :, 1].mean(1)),
            [sum(tex[:, :, 1].mean(1) < 0.45), sum(tex[:, :, 1].mean(1) < 0.77)],
        )
    ]
    sections = [top.f]
    parts = m.parts.copy()
    flat = m.raw
    a, b = m.verts[0], m.verts[-1]
    body = bytearray(flat[a:b])
    for idx in np.flatnonzero(mask):
        struct.pack_into(
            "<6f", body, m.verts[idx] - a, *(p[idx, [0, 2, 1]] * S), *n[idx, [0, 2, 1]]
        )
    cloned = []
    tiles = []
    collar_ids = []
    for o, sel in sorted(extra(m, mask), key=lambda t: t[0].name != "Santa.Form"):
        j = m.parts.index(o)
        f = o.f[sel]
        key = o.name.split(".")[-1]
        if key == "Yoke":
            assert sel.all()
            hdr = bytearray(o.header)
            struct.pack_into("<i", hdr, o.header_names + 65, len(m.tex))
            parts[j] = named(replace(o, header=bytes(hdr)), COVER + "Support_Yoke")
            for v in o.ids:
                struct.pack_into("<ff", body, m.verts[v] - a + 24, *torso_uv(m.p[v]))
        else:
            assert not sel.all()
            parts[j] = replace(o, f=o.f[~sel])
            if key == "Form":
                # Project the front of the shoulders across the previous skin UV break. Split only UV seams.
                collar = collar_faces(m, o)
                ids, remap = np.unique(o.f[collar], return_inverse=True)
                edge = np.intersect1d(ids, np.unique(o.f[~collar]))
                bridge = {i: vertex_count + j for j, i in enumerate(edge)}
                collar_ids.extend(edge)
                for i in edge:
                    body.extend(body[m.verts[i] - a : m.verts[i + 1] - a])
                start = m.verts[-1] - a
                offsets = dict(
                    zip(edge, start + np.cumsum([0] + [m.verts[i + 1] - m.verts[i] for i in edge]))
                )
                for i in ids:
                    struct.pack_into(
                        "<ff", body, offsets.get(i, m.verts[i] - a) + 24, *torso_uv(m.p[i])
                    )
                hdr = bytearray(o.header)
                struct.pack_into("<i", hdr, o.header_names + 65, len(m.tex))
                ids = np.array([bridge.get(i, i) for i in ids])
                parts.append(
                    named(
                        replace(o, header=bytes(hdr), f=ids[remap].reshape(-1, 3)),
                        COVER + "Support_Neck",
                    )
                )
                if np.any(sel & ~collar):
                    parts.append(named(replace(o, f=o.f[sel & ~collar]), COVER + "Support_Form"))
            else:
                parts.append(named(replace(o, f=f), COVER + "Support_" + key))
        pieces = [f]
        if key in ("Bodice", "Yoke"):
            left = m.uv[f][:, :, 0].mean(1) < 0.5
            pieces = [f[left], f[~left]]
        for side, triangles in enumerate(pieces):
            ids, loc = np.unique(triangles, return_inverse=True)
            lo, t, r, bt = bbox(m.uv[ids])
            w, h = r - lo, bt - t
            tx, ty = {
                "Form": (816, 20),
                "Collar": (0, 8),
                "Yoke": (10 if not side else 1014 - w, 304),
                "Bodice": (10 if not side else 1014 - w, 616),
            }[key]
            tiles.append([o.tex, *map(int, [lo, t, w, h, tx, ty])])
            sections.append(loc.reshape(-1, 3) + vertex_count + len(collar_ids) + len(cloned))
            # Read from the input, not the fitted mesh. Positions, split normals and all bone data are identical.
            for i in ids:
                chunk = bytearray(flat[m.verts[i] : m.verts[i + 1]])
                struct.pack_into("<ff", chunk, 24, *(m.uv[i] + np.array([tx - lo, ty - t]) / 1024))
                body.extend(chunk)
            cloned.extend(ids)
    parts[m.parts.index(top)] = replace(top, f=np.vstack(sections))
    # All other material ids remain valid. Extend the standalone PMX material switch, using an additive
    # alpha for the original alternate layer. The game also supports this via mesh visibility alone.
    r = Reader(flat)
    r.pos = orig.morph_offset
    for i in range(r.count()):
        name = r.text()
        r.text()
        panel, kind = r.read("BB")
        start = r.pos
        count = r.count()
        if kind == 1:
            ids = np.frombuffer(flat, "<i4", 4 * count, offset=r.pos).reshape(-1, 4)[:, 0]
            assert not np.any(mask[ids]), name
        r.take({8: 117, 1: 16, 0: 8}[kind] * count)
        if name == "BarUpperPanelFold":
            assert kind == 8
            fold = start, r.pos
    assert r.pos == orig.end_morphs
    a, b = fold
    panels = [i for i, o in enumerate(parts) if o.name.startswith(COVER)]
    mat = struct.pack("<i", len(panels) + 1)
    for i in panels:
        mat += struct.pack("<iB28f", i, 0, *([1] * 3 + [0] + [1] * 24))
    mat += struct.pack("<iB28f", m.parts.index(top), 1, *([0] * 3 + [1] + [0] * 24))
    ix = np.vstack([o.f for o in parts]).astype("<i4")
    data = b"".join(
        [
            m.hd,
            struct.pack("<i", vertex_count + len(collar_ids) + len(cloned)),
            body,
            struct.pack("<i", ix.size),
            ix.tobytes(),
            struct.pack("<i", len(m.tex) + 1),
            flat[m.texstart + 4 : m.texend],
            st("Yoke.png"),
            struct.pack("<i", len(parts)),
            b"".join(o.header + struct.pack("<i", o.f.size) for o in parts),
            flat[m.bstart : a],
            mat,
            flat[b:],
        ]
    )
    parsed = Model(data)
    parsed.check_release(who)
    assert parsed.bones == orig.bones and parsed.morphs == orig.morphs
    assert flat[orig.end_morphs :] == data[parsed.end_morphs :]
    assert parsed.vertices <= 120000 and len(cloned) and np.max(ix) < parsed.vertices
    subprocess.run(
        ["node", str(BASE / "atlas.cjs"), m.folder, out],
        check=True,
        input=json.dumps({"tiles": tiles, "reserved": np.asarray(res).tolist()}),
        text=True,
    )
    subprocess.run(["node", str(BASE / "yoke.cjs"), out, who], check=True)
    (out / (who + ".pmx")).write_bytes(data)
    return parsed.vertices
