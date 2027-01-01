"""Reader and structural checks for the Santa Trio PMX 2.0 export profile."""

import math
import re
import struct
from collections import Counter
from dataclasses import dataclass

MODELS = {"GPT": "Gipi", "Gem": "Gemini", "Clo": "Claude"}
ALIAS = "BarSpeechA"
BROW_MORPHS = ["BrowSmile", "BrowFocus"]
TOUCH_MASK = 1 << 14
# Rows 2-4 of the first eight front columns share centres. Choose staggered
# columns within each sector so that the three selectable centres are distinct.
SECTORS = [(1, 0, 2), (4, 3, 5), (7, 6, 8), (9, 9, 9)]
SKIRT = {
    f"Skirt_{29-col if mirror else col:02}_{row+2}":
    f"Skirt_{3-sector if mirror else 4+sector}_{row}"
    for mirror in (False, True)
    for sector, columns in enumerate(SECTORS)
    for row, col in enumerate(columns)
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def region(name):
    if name in SKIRT.values():
        return "skirt"
    if re.fullmatch(r"[左右]横?髪[1-3]", name):
        return "hair"
    if name in ("左胸", "右胸"):
        return "chest"
    return None


class Reader:
    def __init__(self, data):
        self.data = data
        self.pos = 0
        self.bone_fmt = "i"
        self.vertex_fmt = "I"

    def take(self, size):
        start = self.pos
        self.pos += size
        check(size >= 0 and self.pos <= len(self.data), f"Truncated data at {start}")
        return start

    def read(self, fmt):
        fmt = "<" + fmt
        return struct.unpack_from(fmt, self.data, self.take(struct.calcsize(fmt)))

    def count(self, limit=1000000):
        value, = self.read("i")
        check(0 <= value <= limit, f"Invalid count {value} at {self.pos - 4}")
        return value

    def text(self):
        start = self.take(self.count())
        return self.data[start:self.pos].decode("utf-8")

    def floats(self, count):
        values = self.read(f"{count}f")
        check(all(map(math.isfinite, values)), f"Nonfinite number near {self.pos}")
        return values


@dataclass
class Body:
    start: int
    fields: int
    name: str
    english: str
    bone: int
    group: int
    mask: int
    mode: int
    center: tuple
    radius: float
    mass: float


def read_body(r, bone_count):
    start = r.pos
    name, english = r.text(), r.text()
    fields = r.pos
    bone, group, mask, shape = r.read(r.bone_fmt + "BHB")
    check(0 <= bone < bone_count and 0 <= group < 16 and shape == 0,
          f"Invalid binding or shape for {name}")
    radius = r.floats(3)[0]
    center = r.floats(3)
    r.floats(3)
    mass = r.floats(5)[0]
    mode, = r.read("B")
    check(mode in (0, 1, 2) and radius > 0 and (mass > 0 or mode == 0),
          f"Invalid physics parameters for {name}")
    return Body(start, fields, name, english, bone, group, mask, mode, center, radius, mass)


def vertices(r):
    count = r.count(120000)
    check(count > 0, "Missing vertices")
    influence = Counter()
    max_error = 0.0
    for i in range(count):
        v = r.floats(8)
        check(sum(x*x for x in v[3:6]) > 1e-12, f"Zero normal on vertex {i}")
        kind, = r.read("B")
        if kind == 0:
            bones, weights = r.read(r.bone_fmt), (1.0,)
        elif kind == 1:
            bones = r.read("2" + r.bone_fmt)
            a, = r.floats(1)
            weights = (a, 1-a)
        elif kind == 2:
            bones, weights = r.read("4" + r.bone_fmt), r.floats(4)
        else:
            raise ValueError(f"Unexpected vertex weight type {kind} on vertex {i}")
        max_error = max(max_error, abs(sum(weights) - 1))
        for index, weight in zip(bones, weights):
            check(0 <= weight <= 1, f"Weight outside [0,1] at vertex {i}")
            if index == -1 and weight == 0:
                continue
            influence[index] += int(weight > 1e-6)
        r.floats(1)
    check(max_error <= 1e-5, f"Weight normalization error {max_error}")
    return count, influence, max_error


def materials(r, textures, index_count, slots=None):
    material_count = r.count(500)
    faces = 0
    for _ in range(material_count):
        name = r.text()
        r.text()
        r.floats(11)
        flags, = r.read("B")
        r.floats(5)
        tex, sphere, sphere_mode, shared = r.read("iiBB")
        check(-1 <= tex < len(textures) and -1 <= sphere < len(textures),
              f"Bad texture index in {name}")
        check(sphere_mode <= 3 and shared in (0, 1), f"Invalid material {name}")
        toon, = r.read("B" if shared else "i")
        check((0 <= toon < 10) if shared else (-1 <= toon < len(textures)),
              f"Bad toon index in {name}")
        r.text()
        n = r.count()
        check(n % 3 == 0, f"Invalid triangle count in {name}")
        if slots is not None:
            slots.append((name, textures[tex] if tex >= 0 else None, flags, n // 3))
        faces += n
    check(faces == index_count, "Material ranges do not cover the index buffer")
    return material_count


def read_bones(r, positions=None):
    n = r.count(5000)
    names, parents = [], []
    for _ in range(n):
        names.append(r.text())
        r.text()
        pos = r.floats(3)
        if positions is not None:
            positions[names[-1]] = pos
        parent, _, flags = r.read(r.bone_fmt + "iH")
        check(-1 <= parent < n, "Invalid bone parent")
        parents.append(parent)
        if flags & 1:
            check(-1 <= r.read(r.bone_fmt)[0] < n, "Invalid tail bone")
        else:
            r.floats(3)
        if flags & 0x300:
            check(0 <= r.read(r.bone_fmt)[0] < n, "Invalid append transform source")
            r.floats(1)
        if flags & 0x400:
            r.floats(3)
        if flags & 0x800:
            r.floats(6)
        if flags & 0x2000:
            r.take(4)
        if flags & 0x20:
            check(0 <= r.read(r.bone_fmt)[0] < n, "Invalid IK target")
            r.count()
            r.floats(1)
            for _ in range(r.count(n)):
                index, limited = r.read(r.bone_fmt + "B")
                check(0 <= index < n and limited in (0, 1), "Invalid IK link")
                if limited:
                    r.floats(6)
    check(len(set(names)) == n, "Repeated bone name")
    for i in range(n):
        seen = set()
        while i != -1:
            check(i not in seen, "Bone parent cycle")
            seen.add(i)
            i = parents[i]
    return names


def read_morphs(r, vertex_count, material_count, brows):
    names, groups = [], {}
    for _ in range(r.count(500)):
        name, english = r.text(), r.text()
        panel, kind = r.read("BB")
        n = r.count()
        check(n and panel <= 4 and name not in names, f"Invalid or repeated morph {name}")
        names.append(name)
        is_brow = name in BROW_MORPHS
        if is_brow:
            check(panel == kind == 1, f"Expected brow vertex morph in {name}")
            seen = set()
        if kind == 0:
            check(name == english == ALIAS and panel == 3 and n == 1, "Unexpected group")
            groups[name] = r.read("if")
        elif kind == 1:
            active = False
            for _ in range(n):
                index, = r.read(r.vertex_fmt)
                check(index < vertex_count, f"Invalid vertex in {name}")
                if is_brow:
                    check(index in brows and index not in seen, f"Invalid brow vertex in {name}")
                    seen.add(index)
                active |= any(r.floats(3))
            check(active, f"Empty vertex displacement in {name}")
        elif kind == 8:
            for _ in range(n):
                material, op = r.read("iB")
                check(-1 <= material < material_count and op <= 1, f"Bad material in {name}")
                r.floats(28)
        else:
            raise ValueError(f"Unexpected morph kind {kind} in {name}")
    check({"まばたき", "笑い", *"あいうえお"} <= set(names), "Missing facial morph")
    if groups:
        check(groups[ALIAS] == (names.index("あ"), 1.0), "Incorrect speech target")
    return names


class Model:
    def __init__(self, data):
        r = Reader(data)
        header = r.read("4sf9B")
        vertex_size, bone_size = header[5], header[8]
        check(vertex_size in (2, 4) and bone_size in (2, 4) and
              header == (b"PMX ", 2.0, 8, 1, 0, vertex_size, 4, 4, bone_size, 4, 4),
              "Expected PMX 2.0 UTF-8, 2/4-byte vertex and bone indices, other indices 4 bytes and no extra UVs")
        r.bone_fmt = "h" if bone_size == 2 else "i"
        r.vertex_fmt = "H" if vertex_size == 2 else "I"
        self.names = [r.text(), r.text()]
        self.end_names = r.pos
        r.text()
        r.text()
        self.vertices, self.weights, self.max_error = vertices(r)
        count = r.count()
        check(count and count % 3 == 0, "Invalid triangle buffer length")
        self.triangles = count // 3
        check(self.vertices <= 1 << (8 * vertex_size), "Too many vertices for the index size")
        offset = r.take(vertex_size * count)
        for a, b, c in struct.iter_unpack("<3" + r.vertex_fmt, memoryview(data)[offset:r.pos]):
            check(max(a, b, c) < self.vertices and a != b and b != c and c != a,
                  "Invalid or repeated triangle index")
        self.texture_offset = r.pos
        self.textures = [r.text() for _ in range(r.count(256))]
        check(len(self.textures) == len(set(self.textures)), "Repeated texture")
        for name in self.textures:
            check(re.fullmatch(r"[A-Za-z0-9_-]+\.png", name), "Invalid texture path")
        self.material_slots = []
        self.materials = materials(r, self.textures, count, self.material_slots)
        self.bone_positions = {}
        self.bones = read_bones(r, self.bone_positions)
        check(all(0 <= i < len(self.bones) for i in self.weights), "Invalid skin bone")
        self.morph_offset = r.pos
        brows = set()
        start = offset
        for material, _, _, triangles in self.material_slots:
            stop = start + triangles * 3 * vertex_size
            if material == "Santa.Brow.Native":
                indices = memoryview(data)[start:stop]
                brows.update(i for i, in struct.iter_unpack("<" + r.vertex_fmt, indices))
            start = stop
        self.morphs = read_morphs(r, self.vertices, self.materials, brows)
        self.end_morphs = r.pos
        for _ in range(r.count(256)):
            r.text()
            r.text()
            r.take(1)
            for _ in range(r.count()):
                kind, = r.read("B")
                index, = r.read("i" if kind else r.bone_fmt)
                check(kind in (0, 1) and 0 <= index < len(self.morphs if kind else self.bones),
                      "Invalid display entry")
        self.bodies = [read_body(r, len(self.bones)) for _ in range(r.count(2000))]
        check(len({b.name for b in self.bodies}) == len(self.bodies), "Repeated rigid body")
        self.joints = r.count(2000)
        linked = set()
        for _ in range(self.joints):
            r.text()
            r.text()
            kind, a, b = r.read("Bii")
            check(kind == 0 and 0 <= a < len(self.bodies) and 0 <= b < len(self.bodies)
                  and a != b, "Invalid joint binding")
            linked.update((a, b))
            r.floats(24)
        check(all(i in linked for i, body in enumerate(self.bodies) if body.mode),
              "Dynamic body with no joint")
        check(r.pos == len(data), "Unexpected trailing PMX content")

    def check_release(self, actor, *, current=False):
        body01 = current and actor in MODELS.values()
        self._check_profile(actor, current, body01)
        if body01:
            check(self.morphs[-2:] == BROW_MORPHS, "Missing dialogue brow morphs")

    def check_body01(self, actor):
        """Validate a new Body 01 actor without changing the published cast."""
        self._check_profile(actor, current=True, body01=True)

    def _check_profile(self, actor, current, body01):
        name = "Singularity " + actor
        check(self.names == [name, f"{actor} - Santa Body 01" if body01 else name], "Unexpected PMX model name")
        if body01:
            base = ["困る", "眉上", "笑い", "まばたき", *"あいうえお", "にこり", "BarSkirtFold", ALIAS, "照れ"]
            check(self.morphs in (base, base + BROW_MORPHS), "Unexpected Body 01 morphs")
        else:
            check(len(self.morphs) == 16 and self.morphs[-1] == ALIAS, "Missing speech alias")
        check(len(self.bones) == (245 if current else 218)
              and (len(self.bodies), self.joints) == ((165, 282) if body01 else (149, 132)),
              "Unexpected rig counts")
        if current:
            helpers = {side + joint + end for side in "左右"
                       for joint in ("Elbow", "Knee") for end in ("_F", "_B")}
            check((helpers | {"上半身1"}).issubset(self.bones), "Missing R5 helper")
        check(sum(b.name.startswith("Skirt_") for b in self.bodies) == 120,
              "Unexpected skirt body count")
        touched, centers = Counter(), set()
        originals = {v: k for k, v in SKIRT.items()}
        for b in self.bodies:
            area = "skirt" if current and b.name.startswith("Skirt_") else region(b.name)
            check(b.group != 14, "Touch group is occupied")
            if not area:
                check(b.mode != 1, "Unexpected grab target")
                continue
            check(b.mode == 1 and b.mask and b.name == b.english,
                  f"Inactive touch target {b.name}")
            check(self.bones[b.bone] == originals.get(b.name, b.name) and self.weights[b.bone],
                  f"Missing skin binding for {b.name}")
            if area == "chest":
                check(b.mask == TOUCH_MASK, "Invalid chest collision mask")
            if area == "skirt":
                centers.add(b.center)
            touched[area] += 1
        # R5 shares several front centres. Body 01 has one per skirt body.
        check(touched == {"hair": 10, "chest": 2, "skirt": 120 if current else 24}
              and len(centers) == (120 if body01 else 88 if current else 24),
              "Invalid touch target layout")
