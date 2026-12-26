"""Dedicated 1K metallic piping atlas on the exact movable front velvet, no added geometry.
Use after upper.apply and before mesh_seams.clean. The same cover material is therefore
toggled by both the engine and the PMX morph, with no residual stripe on the alternate surface.
"""
from pathlib import Path
from subprocess import run
import json
import numpy as np
from scipy.interpolate import PchipInterpolator
# Absolute z in the 954-unit body frame, indexed by the original cylindrical azimuth.
# Knots track projected lower fur landmarks and reference arch, including the outer turn.
ARCH={
 'GPT':[710.,716.2,722.5,728.2,732.1,733.0,730.3,724.7,718.5,714.7,712.7,711.2,710.2],
 'Gem':[705.8,711.2,717.0,722.3,726.4,728.2,727.5,724.0,719.7,716.5,714.2,712.3,711.0],
 'Clo':[702.4,708.4,715.4,721.1,725.2,726.0,724.9,721.1,716.4,712.9,710.7,709.0,708.0]
}
def apply(parts,textures,who,dest):
 d,=[o for o in parts if o['name']=='BarLapPillowCover:Velvet_Bodice']
 assert textures[d['tex']]=='Velvet.png'
 # Rescale a chart of the original artwork; one affine transform over the whole cover.
 # Keep the original UV as the only source for matching the neighbouring velvet.
 lo=np.array([.32,.51]);size=np.array([.36,.19])
 uv=(d['uv']-lo)/size
 assert uv.min()>.001 and uv.max()<.999,(who,uv.min(),uv.max())
 u=lo[0]+size[0]*(np.arange(1024)+.5)/1024
 angle=abs(u-.5)*(2*np.pi/.68)
 arch=PchipInterpolator(np.arange(13)*.1,ARCH[who])
 a=np.minimum(angle,1.2)
 z=arch(a)
 width={'GPT':2.45,'Gem':2.85,'Clo':2.95}[who]*np.hypot(1.,arch.derivative()(a)/91.)
 cfg={'who':who,'lo':lo.tolist(),'size':size.tolist(),'z':z.tolist(),'width':width.tolist(),'angle':angle.tolist()}
 run(['node',str(Path(__file__).with_name('piping.cjs')),str(Path(dest).resolve())],input=json.dumps(cfg),text=True,check=True)
 d['uv']=uv
 d['tex']=len(textures)
 textures.append('Piping.png')
