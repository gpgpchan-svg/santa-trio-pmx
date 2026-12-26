"""Rebuild the R1C body and rig unchanged and give PMX the original Tripo eye and lock surfaces."""
from pathlib import Path
import sys,os,shutil,json
here=Path(__file__).resolve().parent;os.chdir(here)
root=Path(os.getenv('SANTA_R1',here.parent/'santa-trio')).resolve()
rig=root/'rig';polish=root/'polish'
who=sys.argv[1];assert who in ('GPT','Clo','Gem')
os.environ['ACTOR']=who
dest=here/'output'/who;dest.mkdir(exist_ok=True,parents=True)
stage=here/'work'/who;stage.mkdir(exist_ok=True,parents=True)
(here/'qa').mkdir(exist_ok=True)
old=rig if who=='GPT' else polish/'generated'/who
src=(old/'heads.py').read_text()
src=src[:src.index(" # The four physical")] + src[src.index(' if gem:\n  bow='):]
src=src.replace(' # A clean eyelid support',""" from native import assign
 assign(p,raw,f,g,w,M,n,done,addmat,uv,hair)
 # A clean eyelid support""")
src=src[:src.index(' eyes();oral()')]+' oral()\n'+src[src.index('def oral():'):]
src=src.replace(" addmat('Ear',(y>4)&(y<35)&(ax<51)&(z>831)&(z<879),4)","")
# Any residual case after the connected face pass is either a separate mouth interior or a lock.
src=src.replace("addmat('Face',front&~fringe&~lock,4,2,vu/1254)","addmat('Face',front&~fringe&~lock&(ax<16)&(z<854),4,2,vu/1254)")
src=src[:src.index('def oral():')] + '''def oral():
 from oral import interior
 interior(who,parts,add,grid,boneweights,textures)
'''
(stage/'heads_native.py').write_text(src)
sys.path[:0]=[str(stage),str(here),str(old),str(polish),str(rig)]
import numpy as np
from costume import costume,textures,parts,add,neckweight
from heads_native import face
writer=(rig/'writer.py').read_text().replace("key in 'あいうえお'", "key in ('あ','い','う','え','お','にこり')").replace("key=='まばたき'", "key in ('まばたき','笑い')").replace("key=='困る'", "key in ('困る','眉上')")
writer=writer.replace("vec([.02]*3);w('f',15);vec([.61]*3)", "vec([.075,.029,.04] if o.get('velvet') else [.02]*3);w('f',12 if o.get('velvet') else 15);vec([.61]*3)")
writer=writer.replace("else [.02]*3);w('f',12", "else [.21,.145,.082] if o.get('metal') else [.02]*3);w('f',38 if o.get('metal') else 12")
writer=writer.replace('bi(APPEND[name]),1.',"bi(APPEND[name]),.5 if name.endswith('股補助') else 1.")
writer="from shoulder import ratio,axis as rig_axis\n"+writer
writer=writer.replace(".5 if name.endswith('股補助') else 1.",".5 if name.endswith('股補助') else ratio.get(name,1.)")
writer=writer.replace("int(name in IK or name in APPEND),0x1a", "int(name in IK or name in APPEND or (name[0] in '左右' and (name[1:] in ('腕','ひじ','手首') or '捩' in name or '指' in name))),0x1a|(1024 if name in rig_axis else 0)")
writer=writer.replace("  if name in IK:","  if name in rig_axis:vec(rig_axis[name][[0,2,1]])\n  if name in IK:")
# PMX shared toon07 is the engine's neutral white ramp. Keep the painted facial tones.
writer=writer.replace("o['tex'],-1,0,1,0)", "o['tex'],-1,0,1,6 if o.get('face_toon') else 0)")
assert "o.get('face_toon')" in writer
(stage/'writer_native.py').write_text(writer)
from writer_native import save
from mesh_seams import clean
from verify_rig import audit
for t in textures:shutil.copyfile(rig/'paint/maps'/t,dest/t)
textures.extend(['Ocular.png','Dermis.png'])
shutil.copyfile(stage/'Dermis.png',dest/'Dermis.png')
shutil.copyfile(stage/'Ocular.png',dest/'Ocular.png')
costume()
v=np.load(root/who/'assembly/neck.npz');p=v['vert'];add('Santa.Neck',p,v['f'],neckweight(p))
face()
if who=='GPT':
 from bind_pose import apply
 apply(parts)
else:
 from hand_fit import transform
 from garment import apply as fit_inner
 transform(parts);fit_inner()
from fabrics import apply as materials
materials(parts,textures,dest)
from upper import apply as neckline
for d in parts:d["name"]=d["name"].replace("BarLapPillowCover:Native_", "BarLapPillowCover:Velvet_")
neckline(parts,textures,who)
from piping import apply as piping
piping(parts,textures,who,dest)
from upper import yoke
yoke(parts,textures)
from collar import apply as underside
underside(parts,textures,who)
from hip_fit import apply as hip_fit
hip_fit(parts,who)
from lace import apply as lace
lace(parts,textures,who,dest)
from strap import apply as strap
from shoes import apply as shoes
from jewelry import apply as ornaments
strap(parts,textures,who,dest)
shoes(parts,textures,who,dest)
ornaments(parts,textures,who,dest)
for ornament in parts:
 if ornament["name"] in ("Santa.Buckle","Santa.Gold","Santa.Pendant","Santa.Knot","Santa.Star52","Santa.Star53","Santa.Drop19","Santa.Drop69","Santa.Flower"):
  ornament["metal"]=True
for part in parts:
 # Force the engine to sample the soft alpha ramp even with a strict alpha threshold.
 if part['name']=='Santa.Upper.Native' and float(os.getenv('TIP_ALPHA','.54'))<1:part['opacity']=.99999
 if part['name'] in ('Santa.Skin.Native','Santa.Eye.Native','Santa.Upper.Native','Santa.Lower.Native','Santa.Brow.Native','Santa.Lips','Santa.Head.front','Santa.Mouth','Santa.UpperTeeth','Santa.LowerTeeth','Santa.Tongue','Santa.CheeksInner'):
  part['face_toon']=True
 clean(part)
assert len(set(p['name'] for p in parts))==len(parts)
import writer_native,skirt_rig,shoulder
shoulder.apply(parts)
import arm_fit,knee_fit
arm_fit.apply(parts)
knee_fit.apply(parts)
import sleeve_field; sleeve_field.apply(parts)
shoulder.ratio.update({'左膝補助':.5,'右膝補助':.5})
skirt_rig.prepare(parts,writer_native)
save(dest,parts,textures)
if float(os.getenv('TIP_ALPHA','.54'))<1:
 from cull import cull
 pmxfile=next(dest.glob('*.pmx'))
 cull(pmxfile,pmxfile)
if os.getenv('FAST')!='1':
 row=audit(dest)
 assert row['zero_area']==row['zero_uv']==row['nonmanifold_index_edges']==0
 assert row['normal_unit_error']<1e-4 and not row['active_pairs_start_penetration_mm']
 (here/'qa'/(who+'-audit.json')).write_text(json.dumps(row,ensure_ascii=False,indent=2))
