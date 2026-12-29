"""Join the original open neck rim to the collar, retaining all Tripo head points and UVs."""
from pathlib import Path
import json
import numpy as np
from donor import parse
from check_rig import audit_join
from collar import fit_collar
from transfer import save
from build import materials, norm, ids

CUT = 18.735


def edges(f):
    directed = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    _, idx, counts = np.unique(np.sort(directed, axis=1), axis=0,
                               return_index=True, return_counts=True)
    return directed[idx[counts == 1]]


def rim(f, xyz):
    # Work in position space. Islands split by UV seams can share the same edge.
    open_edges = edges(f)
    region = xyz[open_edges, 1].mean(1)
    pairs = set(map(tuple, open_edges[(region > 17.9) & (region < 19.55)].tolist()))
    loops = []
    while pairs:
        a, v = min(pairs)
        pairs.remove((a, v))
        chain = [a]
        while v != a:
            chain.append(v)
            e = next((e for e in sorted(pairs) if e[0] == v), None)
            if not e:
                break
            pairs.remove(e)
            v = e[1]
        if v == a and len(chain) > 8:
            loops.append(np.array(chain))
    assert len(loops) == 1, 'ambiguous neck opening'
    return loops[0]


def angles(q):
    # Start at the nape. A small arc-length contribution handles the folds near the ears.
    mid = (q.min(0) + q.max(0)) / 2
    phi = np.arctan2(mid[0] - q[:, 0], q[:, 2] - mid[2]) / (2 * np.pi)
    q0 = int(np.argmin(abs(phi)))
    phi = np.roll(phi, -q0)
    phi = np.unwrap(phi, period=1) - phi[0]
    dist = np.linalg.norm(np.roll(q, -1, axis=0) - q, axis=1)
    arc = np.cumsum(np.roll(dist, -q0)) / dist.sum()
    t = .78 * phi + .22 * np.r_[0, arc[:-1]]
    assert np.diff(np.r_[t, 1]).min() > .0001
    return q0, np.r_[t, 1.]


def ribbon(low, high, offset):
    # Minimize skinny triangles and penalize inward turns at folds behind the ears.
    a, _, p = low
    b, _, q = high
    radius = np.array([0.,0.,(q[:,2].min()+q[:,2].max()+p[:,2].min()+p[:,2].max())/4])
    def cost(u, v, w, phase):
        n = np.cross(v-u, w-u)
        mag = np.linalg.norm(n)
        r = (u+v+w)/3 - radius
        r[1] = 0
        facing = np.dot(n,r) / max(1e-12,mag*np.linalg.norm(r))
        edges = ((v-u)**2+(w-u)**2+(w-v)**2).sum()
        return edges/max(mag,1e-9) + 2000*max(.35-facing,0)**2 + 100*phase**2
    scores = np.full((len(a),len(b)),np.inf)
    scores[0,0] = 0
    choices = {}
    for i, s in enumerate(a):
        for j, t in enumerate(b):
            x, y = offset+i, offset+len(a)+j
            if i:
                scores[i,j] = scores[i-1,j]+cost(p[i],p[i-1],q[j],s-t)
                choices[i,j] = (i-1,j,[x,x-1,y])
            if j:
                score = scores[i,j-1]+cost(p[i],q[j-1],q[j],s-t)
                if score < scores[i,j]:
                    scores[i,j] = score
                    choices[i,j] = (i,j-1,[x,y-1,y])
    i,j = len(a)-1,len(b)-1
    faces = []
    while i or j:
        i,j,tri = choices[i,j]
        faces.append(tri)
    return faces[::-1]


def chart_coords(rect, param):
    x, y, w, h = rect
    coords = param if w >= h else param[:, ::-1]
    return ([x+3.5, y+3.5] + coords*[w-7, h-7])/1024


def chart(uv, f, param):
    # Permit only empty rectangles outside even the original triangles' bounding boxes.
    tri = np.floor(uv[f]*1024).astype(int)
    busy = np.zeros((1024, 1024), dtype=np.int32)
    for (x, y), (r, s) in zip(tri.min(1), tri.max(1)):
        busy[y:s+1, x:r+1] = 1
    table = np.pad(busy.cumsum(0, dtype=np.int32).cumsum(1, dtype=np.int32), ((1,0),(1,0)))
    for width, height in [(80,20),(72,18),(60,16),(56,16),(48,16),(40,16)]:
        for w, h in [(width,height),(height,width)]:
            sums = table[h:,w:]+table[:-h,:-w]-table[h:,:-w]-table[:-h,w:]
            if sums.min() == 0:
                y, x = np.unravel_index(sums.argmin(), sums.shape)
                rect = [int(x), int(y), w, h]
                return chart_coords(rect, param), rect
    raise ValueError('no padded chart fits the neck')


# Manual ear canal landmarks in the 620 px side views at commit 99d9387.
# The 5.30-unit orthographic view is centred on Z=0 and +Z points to the back.
EAR_X = {'mannequin': 346, 'gold-sweep': 340, 'silver-suit': 355,
         'round-glasses': 314, 'black-jacket': 373}


def align_profile(key, bottom, top, bones):
    """Estimate forward offset on the actual neck opening, bounded by the arm pivots."""
    collar_z, jaw_z = [float((q[:,2].max()+q[:,2].min())*.5) for q in (bottom, top)]
    gap = collar_z - jaw_z
    ear_z = (EAR_X[key] - 310.) * 5.30 / 620
    shoulder_z = (bones[5]['xyz'][2]+bones[32]['xyz'][2])*.5
    # Retain a small natural forward incline. Ignore near-neutral differences.
    limit = max(0., shoulder_z-ear_z)
    dz = round(min(gap-.045,limit), 4) if gap > .070 else 0.
    assert 0 <= dz <= .4 and abs(gap-dz) <= .10
    return dict(collarZ=collar_z, jawRimZBefore=jaw_z, jawRimZAfter=jaw_z+dz,
                forwardBefore=gap, forwardAfter=gap-dz, moveBack=dz,
                referenceEarPx=EAR_X[key], estimatedEarZBefore=ear_z,
                estimatedEarZAfter=ear_z+dz, upperArmPivotZ=shoulder_z,
                neckBoneZ=bones[58]['xyz'][2], headBoneZ=bones[59]['xyz'][2])


def stitch(key):
    pmx = Path('build') / key / 'body.pmx'
    data = parse(pmx.read_bytes())
    path = Path('cache') / (key+'.json')
    raw = json.loads(path.read_text())
    qa = path.with_name(key+'-qa.json')
    report = json.loads(qa.read_text())
    assert 'neckBridge' not in report, 'start with build.py'
    p, attr, wt = data['p'], data['attr'], data['weights']
    xyz, first, inv = np.unique(p, axis=0, return_index=True, return_inverse=True)
    head, body = np.split(data['f'], [data['materials'][0][-1]])
    height = p[:,1] - .24*(p[:,2]-.4)
    keep = height[body].max(1) <= CUT
    body = body[keep]
    lo = rim(inv[body], xyz)
    hi = rim(inv[head], xyz)[::-1]
    shift, ta = angles(xyz[lo])
    lo = np.roll(lo, -shift)
    shift, tb = angles(xyz[hi])
    hi = np.roll(hi, -shift)
    lo = np.r_[lo,lo[0]]
    hi = np.r_[hi,hi[0]]
    mid = np.linspace(0, 1, 21)
    def sample(arr, t):
        return np.column_stack([np.interp(mid, t, v) for v in arr.T])
    bottom, top = xyz[lo], xyz[hi]
    lower = sample(bottom, ta)
    upper = sample(top, tb)
    assert np.all(upper[:,1] > lower[:,1])
    # A curved transition from the collar to the jaw. Leave the jaw and collar edges exact.
    rings = [(ta, 0., bottom)]
    for t in ([.33,.66] if key=='mannequin' else [.5]):
        q = lower*(1-t) + upper*t
        avg = (np.roll(q[:-1],1,axis=0)+np.roll(q[:-1],-1,axis=0))/2
        q[:-1] = .72*q[:-1] + .28*avg
        q[-1] = q[0]
        # Ease the sides inwards slightly between the jaw and the shirt.
        q[:,0] = q[:,0]*.965 + q[:-1,0].mean()*.035
        rings.append((mid,t,q))
    rings.append((tb,1.,top))
    patch, start = [], 0
    for low, high in zip(rings, rings[1:]):
        patch.extend(ribbon(low,high,start))
        start += len(low[0])
    patch = np.asarray(patch)
    patch_p = np.vstack([q for _,_,q in rings])
    param = np.vstack([np.c_[phi, np.full(len(phi),t)] for phi,t,_ in rings])
    layout = raw.pop('releaseUV', None)
    if layout:
        rect = layout['rect']
        uv = chart_coords(rect, param)
    else:
        uv, rect = chart(attr[:,3:],data['f'],param)
    # One common weight field on both copies of the junction. Keep the head fully rigid.
    old = np.vstack((head,body))
    active, remap = np.unique(old.ravel(),return_inverse=True)
    if layout:
        # Use the approved UV splits after trimming. Resolve each corner to a
        # newly generated source vertex and require identical welded topology.
        saved = np.asarray(layout['faces'])
        assert saved.shape == old.shape
        ids, first_corner = np.unique(saved.ravel(), return_index=True)
        assert np.array_equal(ids, np.arange(len(ids)))
        active = old.ravel()[first_corner]
        assert np.array_equal(inv[active[saved]], inv[old])
        remap = saved.ravel()
        kept = np.asarray(layout['attr'])[:len(active)]
    final = np.vstack((remap.reshape(-1,3), patch+len(active)))
    # Freeze the UV layout and triangulation first. Move the head as a rigid unit.
    # Only the new neck rings interpolate the offset. No collar vertices move.
    report['posture'] = align_profile(key, bottom, top, data['bones'])
    dz = report['posture']['moveBack']
    report['headTranslation'][2] += dz
    positions = np.vstack((p[active],patch_p))
    positions[np.unique(final[:len(head)]),2] += dz
    positions[len(active):,2] += dz * param[:,1]
    blend = np.clip((height-18.12)/1.15,0,1)
    affected = np.isin(inv,lo)
    wt[affected] = 0
    wt[affected,58] = 1-blend[affected]
    wt[affected,59] = blend[affected]
    weights = np.vstack((wt[active],np.zeros((len(patch_p),73))))
    base = blend[first[lo]]
    t = param[:,1]
    ww = np.interp(param[:,0],ta,base)
    ww = ww + (1-ww)*(t*t*(3-2*t))
    weights[len(active):,58] = 1-ww
    weights[len(active):,59] = ww
    attrs = np.vstack((attr[active],np.c_[np.zeros_like(patch_p),uv]))
    if layout:
        attrs[:len(active), 3:] = kept[:, 3:]
    # Use area-weighted normals on the new bridge and share them across its UV splits.
    unique, loc = np.unique(positions,axis=0,return_inverse=True)
    v0,v1,v2 = positions[final].transpose(1,0,2)
    fn = np.cross(v1-v0,v2-v0)
    assert np.min(np.linalg.norm(fn,axis=1))>1e-9
    orient = np.sign(np.median((fn[:len(head)]*attrs[final[:len(head),0],:3]).sum(1)))
    n = np.zeros_like(unique)
    for j in range(3):
        np.add.at(n,loc[final[:,j]],fn*orient)
    near = np.isin(loc, loc[len(active):])
    if layout:
        # Keep the authored normal only for platform rounding of at most one
        # float32 step outside the bridge. Compute all seam normals afresh.
        normals = attrs[:len(active), :3]
        ulp = np.abs(np.spacing(normals.astype(np.float32)))
        close = ~near[:len(active)] & np.all(np.abs(normals-kept[:, :3]) <= ulp, axis=1)
        normals[close] = kept[close, :3]
    n = norm(n)[loc]
    shared = near.copy()
    shared[len(active):] = False
    n[shared] = norm(n[shared]*.6 + attrs[shared,:3]*.4)
    _, source = np.unique(loc,return_index=True)
    attrs[near,:3] = n[source[loc[near]]]
    assert len(final) <= 9000
    positions, attrs = fit_collar(key, positions, attrs, final, len(head), len(patch), rect)
    report.update(save(pmx, data, positions, attrs, final, weights,
                       materials([('Head',len(head)),('Body',len(body)+len(patch))])))
    reread = parse(pmx.read_bytes())
    report['materials'] = reread['materials']
    report['neckBridge'] = dict(headEdges=len(hi)-1, bodyEdges=len(lo)-1,
        removedCapFaces=int((~keep).sum()), addedFaces=len(patch), uvRect=rect,
        **audit_join(reread,len(patch)))
    report['uvCharts'] += 1
    report['uvSeamCopies'] = len(positions)-len(unique)
    report['preJoinUvCoverageEstimate'] = report.pop('uvCoverageEstimate')
    # Retain the source projection for every original texel, including the collar border.
    raw['upperRim'] = np.c_[tb,np.array(raw['p'])[first[hi]]].tolist()
    lowraw = np.array(raw['p'])[first[lo]]
    lown = np.array(raw['n'])[first[lo]]
    lowpos = np.column_stack([np.interp(param[:,0],ta,col) for col in lowraw.T])
    lownrm = np.column_stack([np.interp(param[:,0],ta,col) for col in lown.T])
    raw['spans'] = [np.ptp(np.asarray(raw['p'])[np.array(raw['g'])==k],axis=0).tolist() for k in (0,1)]
    raw['p'] = np.vstack((np.array(raw['p'])[active],np.c_[param,lowpos[:,0]])).tolist()
    raw['n'] = np.vstack((np.array(raw['n'])[active],np.c_[lowpos[:,1:],lownrm[:,2]])).tolist()
    raw['uv'] = np.vstack((attrs[:len(active), 3:], uv)).tolist()
    raw['g'] = np.r_[np.array(raw['g'])[active],np.full(len(patch_p),2)].tolist()
    raw['f'] = final.tolist()
    path.write_text(json.dumps(raw))
    qa.write_text(json.dumps(report,indent=2))
    print(key,report['triangles'],report['neckBridge'],flush=True)


if __name__ == '__main__':
    for key in ids:
        stitch(key)
