"""Final in-game collar fit, evaluated at PMX precision after profile alignment."""
import numpy as np


def smooth(t):
    t = np.clip(t, 0., 1.)
    return t*t*(3-2*t)


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=1)[:, None], 1.e-9)


def fit_collar(key, positions, attrs, faces, head_count, patch_count, rect):
    # Work on welded positions so split UV copies move together. Keep the UV chart.
    p = positions.astype(np.float32).astype(float)
    attr = attrs.astype(np.float32).astype(float)
    origin, index = np.unique(p, axis=0, return_inverse=True)
    tri = index[faces]
    patch = np.unique(faces[-patch_count:])
    ring = index[patch]
    top = np.intersect1d(tri[:head_count], ring)
    bottom = np.intersect1d(tri[head_count:-patch_count], ring)
    pairs = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    src, dst = np.unique(np.vstack((pairs, pairs[:, ::-1])), axis=0).T
    count = np.bincount(src, minlength=len(origin)).clip(1)

    def average(a):
        result = np.zeros_like(a)
        np.add.at(result, src, a[dst])
        return result / count[:, None]

    def normals(q):
        a, b, c = q[tri].transpose(1, 0, 2)
        return np.cross(b-a, c-a)

    q = origin.copy()
    x, y, z = origin.T
    blend = np.zeros(len(q))
    blend[ring] = .38
    blend[top] = blend[bottom] = 0.
    blend *= 1 - smooth((z-.48)/.66)
    if key == 'mannequin':
        # This collar folds into the front of the throat. Keep the head rim fixed.
        band = (smooth((y-18.145)/.205) * (1-smooth((y-18.41)/.17)) *
                smooth((.7-np.abs(x+.05))/.42) * smooth((.47-z)/.3))
        band[top] = 0
        blend = np.minimum(blend + .46*band, .67)
        for _ in range(4):
            q += (average(q)-q)*blend[:, None]*[.34, .36, .95]
        q[bottom, 2] -= .106*band[bottom]
        q[ring, 2] -= .052*band[ring]
    else:
        for _ in range(2):
            q += (average(q)-q)*blend[:, None]*[.65, .35, .61]

    # Reduce displacement only at sharp bends until all faces retain orientation.
    before = normals(origin)
    area = np.linalg.norm(before, axis=1)
    for _ in range(15):
        after = normals(q)
        ok = (after*before).sum(1) > np.maximum(.2*area**2, .23*area*np.linalg.norm(after, axis=1))
        if ok.all():
            break
        i = np.unique(tri[~ok])
        q[i] = origin[i] + .7*(q[i]-origin[i])
    else:
        raise ValueError(f'{key}: collapsed collar triangle')

    summed = np.zeros_like(q)
    for j in range(3):
        np.add.at(summed, tri[:, j], after)
    softened = unit(unit(summed)*.72 + unit(average(unit(summed)))*.28)
    alpha = np.zeros(len(q))
    alpha[ring], alpha[bottom], alpha[top] = .66, .44, .15
    if key == 'mannequin':
        alpha = np.maximum(alpha, band*.65)
    weight = alpha[index, None]
    use = weight[:, 0] > 1.e-4
    mixed = unit(attr[:, :3]*(1-weight) + softened[index]*weight)
    attr[use, :3] = mixed[use]

    # Shift the lower samples toward the chart interior without crossing islands.
    u, v, width, height = rect
    dim = 1 if height < width else 0
    phase = (attr[patch, 3+dim]*1024 - (v if dim else u) - 3.5)/9.
    fade = (1-smooth((p[patch, 2]-.16)/.64))*smooth((1-phase)/.45)
    attr[patch, 3+dim] -= fade*phase*.05*9/1024
    return q[index], attr
