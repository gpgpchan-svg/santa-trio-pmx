"""Check the released PMX files and ZIP using only Python and NumPy."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

from donor import parse, np

ROOT = Path(__file__).resolve().parent
IDS = ('mannequin', 'gold-sweep', 'silver-suit', 'round-glasses', 'black-jacket')


def audit_join(a, added):
    # PMX stores UV seams as duplicate vertices. Both ends must agree after skinning.
    p, first, inv = np.unique(a['p'], axis=0, return_index=True, return_inverse=True)
    f = inv[a['f']]
    patch = f[-added:]
    directed = np.concatenate([f[:, [0,1]], f[:, [1,2]], f[:, [2,0]]])
    from collections import Counter
    count = Counter(map(tuple, directed.tolist()))
    for tri in patch:
        for u, v in zip(tri, np.roll(tri, -1)):
            assert u != v and count[u, v] == count[v, u] == 1, 'unpaired neck edge'
    touched = np.where(np.isin(inv, np.unique(patch)))[0]
    err = np.max(abs(a['weights'][touched] - a['weights'][first[inv[touched]]]))
    assert err < 1e-7, 'neck split weights'
    assert np.allclose(a['attr'][touched,:3], a['attr'][first[inv[touched]],:3], atol=1e-6)
    h = np.unique(f[:a['materials'][0][-1]])
    b = np.unique(f[a['materials'][0][-1]:-added])
    assert len(np.intersect1d(h, patch)) > 8 and len(np.intersect1d(b, patch)) > 8
    u,v,w = p[patch].transpose(1,0,2)
    normals = np.cross(v-u,w-u)
    vertex_normals = a['attr'][a['f'][-added:],:3].mean(axis=1)
    assert np.all((normals * vertex_normals).sum(1)>0), 'inward neck triangle'
    return dict(patchOpenEdges=0, seamWeightMismatch=float(err))


def check(key, base, report, archive):
    folder = ROOT / 'build' / key
    pmx = (folder / 'body.pmx').read_bytes()
    png = (folder / 'face.png').read_bytes()
    for name, data, field in (('body.pmx', pmx, 'hashPMX'), ('face.png', png, 'hashPNG')):
        assert hashlib.sha256(data).hexdigest() == report[field]
        assert data == archive.read(f'guest-{key}/{name}')
    assert png[:8] == b'\x89PNG\r\n\x1a\n' and png[16:24] == (1024).to_bytes(4, 'big') * 2
    assert len(pmx) + len(png) == report['totalBytes'] < 1_000_000
    a = parse(pmx)
    neck = report['neckBridge']
    assert audit_join(a,neck['addedFaces']) == dict(patchOpenEdges=0,seamWeightMismatch=0.)
    assert a['rawBones'] == base['rawBones'] and a['tail'] == base['tail']
    assert len(a['bones']) == 73 and a['bones'][59]['parent'] == 58
    assert [b['name'] for b in a['bones'][58:60]] == ['首', '頭']
    assert a['tex'] == ['face.png'] and [m[:2] for m in a['materials']] == [['Head', 0], ['Body', 0]]
    f, w, p = a['f'], a['weights'], a['p']
    assert len(f) == report['triangles'] <= 9000
    cut = a['materials'][0][-1]
    head, body = np.unique(f[:cut]), np.unique(f[cut:])
    assert len(head) and len(body) and len(np.union1d(head, body)) == len(p)
    assert np.isfinite(w).all() and w.min() >= -1e-7
    assert np.max(np.abs(w.sum(axis=1) - 1)) < 1e-6 and np.all(w[head, 59] == 1)
    blended = int(np.count_nonzero((w[body, 58] > .001) & (w[body, 59] > .001)))
    assert blended > 0
    for side, arm, leg in [(-1, 4, 63), (1, 31, 69)]:
        x = side * p[body, 0]
        for region, start, end in ((x > 2.85, arm, arm + 27),
                                   ((x > 0) & (p[body, 1] < 10.2), leg, leg + 4)):
            selected = body[region]
            assert len(selected) and w[selected, start:end].sum(axis=1).min() > .999999
    engine = json.loads((ROOT / 'preview' / key / 'engine.json').read_text())
    assert engine == report['engine']
    assert engine['sharedSkeleton'] == [True, True] and engine['skeletons'] == [73]
    assert engine['triangles'] == [0, cut, len(f) - cut]
    assert engine['vertices'] == [0, len(head), len(body)]
    print(f"{report['name']}  {len(f):,} triangles  {len(pmx) + len(png):,} bytes  "
          f"{blended} neck vertices blended  PASS")


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable checks')
    jensen = parse((ROOT.parent / 'models' / 'Jensen' / 'body.pmx').read_bytes())
    reports = json.loads((ROOT / 'verification.json').read_text())
    assert set(reports) == set(IDS)
    with ZipFile(ROOT / 'TalkingBar-5-PMX-1K.zip') as z:
        assert len(z.namelist()) == len(IDS) * 2 and z.testzip() is None
        for key in IDS:
            check(key, jensen, reports[key], z)
