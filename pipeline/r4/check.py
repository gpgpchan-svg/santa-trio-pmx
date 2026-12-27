import numpy as np
from pmx import Model

from .fit import CONFIG, collar_faces, extra, position
from .mesh import COVER, SKIN, Mesh, mm


def sample(m):
    height = CONFIG[m.name][3]
    lines = next(v for n, v in m.sections(height, False) if n == COVER + "Velvet_Bodice").reshape(
        -1, 3
    )
    x, y, h = lines.T
    peaks = []
    for sign in (-1, 1):
        pts = lines[x * sign > 2]
        peak = pts[pts[:, 1].argmin()]
        peaks.append(peak)
        assert not np.isclose(peak[0], 0)
    return np.array([np.ptp(x), peaks[1][0] - peaks[0][0], -np.mean(np.array(peaks)[:, 1])]) * mm


def signature(m, ids):
    v = []
    for i in ids:
        b = m.raw[m.verts[i] : m.verts[i + 1]]
        v.append(b[:24] + b[32:])
    return v


def triangles(m, skip):
    return np.vstack([o.f for o in m.parts if not skip(o.name)])


def sorted_rows(a):
    return a[np.lexsort(a.T)]


def matching(source, pub, ids):
    # New indices past source length are exact, unmodified duplicates from support seams.
    mapping = np.r_[np.arange(len(source.p)), ids]
    open0 = triangles(source, lambda n: n.startswith(COVER))
    open1 = triangles(pub, lambda n: n.startswith(COVER))
    assert np.array_equal(sorted_rows(open0), sorted_rows(mapping[open1]))
    assert np.array_equal(
        sorted_rows(triangles(source, lambda n: n == SKIN)),
        sorted_rows(mapping[triangles(pub, lambda n: n == SKIN)]),
    )
    used = np.unique(open1)
    assert signature(pub, used) == signature(source, mapping[used])
    assert np.array_equal(source.uv[source.part(SKIN).ids], pub.uv[source.part(SKIN).ids])
    return len(used)


def check(who, source, folder):
    m = Mesh(source, who)
    fitted = Mesh(folder, who)
    raw, up = Model(m.raw), Model(fitted.raw)
    up.check_release(who)
    target, n, active = position(m)
    back = []
    for o, sel in sorted(extra(m, active), key=lambda t: t[0].name != "Santa.Form"):
        if o.name == "Santa.Form":
            collar = collar_faces(m, o)
            back.extend(np.intersect1d(np.unique(o.f[collar]), np.unique(o.f[~collar])))
        f = o.f[sel]
        if o.name.endswith(("Yoke", "Bodice")):
            left = m.uv[f][:, :, 0].mean(1) < 0.5
            back.extend(np.unique(f[left]))
            back.extend(np.unique(f[~left]))
        else:
            back.extend(np.unique(f))
    used = matching(m, fitted, np.array(back))
    assert len(fitted.p) == len(m.p) + len(back)
    base = triangles(m, lambda n: n == SKIN)
    assert np.max(abs(fitted.p[: len(m.p)] - target)) < 5e-5
    assert np.array_equal(fitted.p[: len(m.p)][~active], m.p[~active])
    f = base[active[base].any(1)]
    norm = []
    for p in (m.p, fitted.p):
        t = p[f]
        norm.append(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    area = np.linalg.norm(norm[1], axis=1) / np.linalg.norm(norm[0], axis=1)
    assert np.all(np.sum(norm[0] * norm[1], axis=1) > 0)
    assert area.min() > 0.17 and area.max() < 3
    # Retain separation at pre-existing seam twins. No new gap is allowed.
    which = np.unique(base)
    _, indices, inv = np.unique(m.p[which], axis=0, return_inverse=True, return_index=True)
    new_gap = np.linalg.norm(fitted.p[which] - fitted.p[which[indices[inv]]], axis=1).max() * mm
    assert new_gap < 0.001, (who, new_gap)
    assert m.raw[raw.end_morphs :] == fitted.raw[up.end_morphs :]
    assert m.raw[m.bstart : raw.morph_offset] == fitted.raw[fitted.bstart : up.morph_offset]
    uvs = []
    for o in fitted.parts:
        tri = fitted.uv[o.f]
        e = tri[:, 1:] - tri[:, 0:1]
        uvs.extend(abs(e[:, 0, 0] * e[:, 1, 1] - e[:, 0, 1] * e[:, 1, 0]))
    assert min(uvs) > 0 and np.all((fitted.uv >= 0) & (fitted.uv <= 1))
    old, new = sample(m), sample(fitted)
    assert new[0] < old[0] and new[1] < old[1]
    faces = np.vstack([o.f for o in fitted.parts])
    edges = np.sort(np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    assert counts.max() <= 2 and len(np.unique(faces)) == up.vertices
    xyz = fitted.p[faces]
    assert np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1).min() > 0
    result = dict(
        materials=up.materials,
        textures=len(up.textures),
        maxWeightError=up.max_error,
        nonManifoldEdges=0,
        unreferencedVertices=0,
        vertices=up.vertices,
        triangles=up.triangles,
        active=int(active.sum()),
        duplicate=len(back),
        openMatchedVertices=used,
        seamMaxMM=round(float(new_gap), 7),
        minAreaRatio=float(area.min()),
        maxAreaRatio=float(area.max()),
        areaBelowHalf=int((area < 0.5).sum()),
        flippedTriangles=0,
        degenerateUV=0,
        bones=len(up.bones),
        morphs=len(up.morphs),
        rigidBodies=len(up.bodies),
        joints=up.joints,
        cutHeight=CONFIG[who][3],
        metrics=["front panel span mm", "apex spacing mm", "forward distance mm"],
        before=old.round(2).tolist(),
        after=new.round(2).tolist(),
    )
    print(
        who,
        "mm",
        old.round(1),
        new.round(1),
        "seam",
        new_gap,
        "area",
        area.min(),
        area.max(),
        flush=True,
    )
    return result
