from dataclasses import dataclass

import numpy as np
from pmx import Reader

S = 170 / 8 / 954
mm = S * 80
COVER = "BarLapPillowCover:"
SKIN = "BarLapPillowSkin"


@dataclass
class Part:
    name: str
    tex: str
    f: np.ndarray
    header: bytes
    header_names: int

    @property
    def ids(self):
        return np.unique(self.f)


class Mesh:
    def __init__(self, folder, name):
        self.name = name
        self.folder = folder / name
        data = self.raw = (self.folder / (name + ".pmx")).read_bytes()
        r = Reader(data)
        r.take(17)
        for k in range(4):
            r.text()
        self.hd = data[: r.pos]
        nv = r.count()
        offsets = []
        p = np.empty((nv, 8))
        for i in range(nv):
            offsets.append(r.pos)
            p[i] = r.read("8f")
            r.take([4, 12, 32][r.read("B")[0]] + 4)
        self.verts = np.array(offsets + [r.pos])
        self.p = p[:, [0, 2, 1]] / S
        self.n = p[:, [3, 5, 4]]
        self.uv = p[:, 6:]
        m = r.count()
        f = np.frombuffer(data, "<i4", m, offset=r.take(4 * m)).reshape(-1, 3)
        self.texstart = r.pos
        tex = self.tex = [r.text() for i in range(r.count())]
        self.texend = r.pos
        self.parts = []
        start = 0
        for i in range(r.count()):
            h = r.pos
            nm = r.text()
            r.text()
            end = r.pos
            r.take(65)
            tx, sp, mode, shared = r.read("iiBB")
            r.take(1 if shared else 4)
            r.text()
            count = r.count() // 3
            self.parts.append(
                Part(nm, tex[tx], f[start : start + count], data[h : r.pos - 4], end - h)
            )
            start += count
        assert start == len(f)
        self.bstart = r.pos
        self.d = {o.name: o for o in self.parts}

    def part(self, n):
        return self.d[n]

    def sections(self, z=717, positive=True):
        for o in self.parts:
            tri = self.p[o.f]
            a = tri[:, :, 2]
            tri = tri[(a.min(1) <= z) & (a.max(1) > z)]
            if not len(tri):
                continue
            b = np.roll(tri, -1, axis=1)
            active = (tri[:, :, 2] <= z) != (b[:, :, 2] <= z)
            u, v = tri[active], b[active]
            p = u + (v - u) * ((z - u[:, 2]) / (v[:, 2] - u[:, 2]))[:, None]
            p = p.reshape(-1, 2, 3)
            if positive:
                p = p[p[:, :, 0].mean(1) >= 0]
            if p.size:
                yield o.name, p
