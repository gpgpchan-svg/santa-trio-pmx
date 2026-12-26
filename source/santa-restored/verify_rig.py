"""Use the original validator, with the allowed counts extended for optional skirt rigs."""
from pathlib import Path
from types import ModuleType
import validate as upstream
source=Path(upstream.__file__).read_text()
rule='nj==28 and len(bodies)==41'
assert source.count(rule)==1
source=source.replace(rule,'(nb,nj,len(bodies)) in ((92,28,41),(116,52,65),(156,92,105),(198,132,149),(210,132,149),(218,132,149))')
source=source.replace('  if flag&32:', '  if flag&1024:assert abs(np.linalg.norm(r("3f"))-1)<.0001\n  if flag&32:')
m=ModuleType('validate_extended');m.__file__=upstream.__file__
exec(compile(source,m.__file__,'exec'),m.__dict__)
audit=m.audit
Data=m.Data
