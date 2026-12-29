"""Compare the PMXs and both static side projections to the earlier release."""
from pathlib import Path
import json
import subprocess

from PIL import Image

from check_rig import audit_join
from donor import parse, np

ROOT = Path(__file__).resolve().parent
BASE = '99d9387899f151695cebd0a18f74c6b70ce698e8'


ALIGNED = 'c43e64d93d0565d44398b1c8e4d3d34e4f91e8ff'


def previous(key, name, revision=BASE):
    return subprocess.check_output(
        ['git', 'show', f'{revision}:guests/build/{key}/{name}'], cwd=ROOT)


def image_shift(folder, view, expected):
    # 820 px cover 8.2 units. Compare hair, eyes and brow above the moving neck.
    images = []
    for state in ('before', 'after'):
        with Image.open(folder / f'{view}-{state}.png') as im:
            assert im.size == (820, 820)
            images.append(np.array(im, dtype=np.int16))
    a, b = images
    assert np.array_equal(a[500:], b[500:]), 'shoulder moved in projection'
    errors = []
    for shift in range(-45, 46):
        errors.append(np.mean(abs(a[60:320,140:680:2]-b[60:320,140+shift:680+shift:2])))
    measured = int(np.argmin(errors))-45
    assert abs(measured-expected) <= 1.0, (view, measured, expected)
    return measured


def check(key, r):
    folder = ROOT / 'build' / key
    prev = previous(key, 'body.pmx')
    # Compare the archived pose renders against the alignment pass, then verify
    # that the released mesh contains exactly the reproducible collar correction.
    from collar import fit_collar
    current = previous(key, 'body.pmx', ALIGNED)
    a, b = parse(prev), parse(current)
    final = parse((folder / 'body.pmx').read_bytes())
    bridge = r['neckBridge']
    p, attr = fit_collar(key, b['p'], b['attr'], b['f'], b['materials'][0][-1],
                         bridge['addedFaces'], bridge['uvRect'])
    assert np.array_equal(p.astype(np.float32), final['p'])
    assert np.array_equal(attr.astype(np.float32), final['attr'])
    for field in ('f', 'weights'):
        assert np.array_equal(b[field], final[field])
    for field in ('head', 'rawBones', 'tail', 'rawMats'):
        assert b[field] == final[field]
    audit_join(final, bridge['addedFaces'])
    dz = r['posture']['moveBack']
    assert (folder/'face.png').read_bytes() == previous(key, 'face.png')
    assert np.array_equal(a['attr'][:,3:], b['attr'][:,3:])
    for name in ('f','weights'):
        assert np.array_equal(a[name], b[name])
    for name in ('head','rawBones','tail','rawMats'):
        assert a[name] == b[name]
    delta = b['p']-a['p']
    cut = b['materials'][0][-1]
    n = r['neckBridge']['addedFaces']
    head = np.unique(b['f'][:cut])
    body = np.unique(b['f'][cut:-n])
    assert not delta[body].any() and not delta[:,:2].any()
    assert abs(delta[head,2]-dz).max() < 1e-6
    assert delta[:,2].min() >= -1e-6 and delta[:,2].max() < dz+1e-6
    if dz==0:
        assert prev == current
    audit_join(b,n)
    for mesh, name in ((a,'forwardBefore'),(b,'forwardAfter')):
        p,inv = np.unique(mesh['p'],axis=0,return_inverse=True)
        strip = np.unique(inv[mesh['f'][-n:]])
        upper = p[np.intersect1d(strip,inv[head]),2]
        lower = p[np.intersect1d(strip,inv[body]),2]
        gap = (lower.min()+lower.max()-upper.min()-upper.max())*.5
        assert abs(gap-r['posture'][name]) < 1e-6
    assert 0 <= gap <= .10
    views = ROOT / 'preview' / key
    shifts = [image_shift(views,name,sign*100*dz)
              for name,sign in [('profile',1),('opposite',-1)]]
    print(key, round(dz,4), 'PMX', shifts, 'px', 'PASS')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Run without -O to enable checks.')
    for key, report in json.loads((ROOT/'verification.json').read_text()).items():
        check(key, report)
