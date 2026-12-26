from opacity import offsets,here
def cull(path,dest):
 data=bytearray(path.read_bytes())
 spot=offsets(path)['Santa.Upper.Native']+32
 assert data[spot]==1
 data[spot]=0
 dest.parent.mkdir(exist_ok=True,parents=True)
 dest.write_bytes(data)
if __name__=='__main__':
 for w in ('GPT','Gem','Clo'):
  path=next((here/'output'/w).glob('*.pmx'))
  cull(path,here/'variants'/'front'/w/path.name)
