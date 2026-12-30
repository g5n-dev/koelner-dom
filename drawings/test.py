"""Small, deterministic geometric regression cases. No third-party modules."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,math,struct,subprocess

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('executable',type=Path)
binary=parser.parse_args().executable.resolve()
def project(meshes):
    with TemporaryDirectory()as tmp:
        root=Path(tmp)
        lines=[f'801 801 100 -4 -4 .002 38 99 {len(meshes)}']
        for i,(verts,tris)in enumerate(meshes):
            with (root/f'{i:04}.geo').open('wb')as geom:
                geom.write(struct.pack('<4I',i,len(verts),len(tris),0))
                for p in verts:geom.write(struct.pack('<3f',*p))
                for t in tris:geom.write(struct.pack('<4I',*t))
            lines.append(f'{i} {i} 1 0 0 0 0 1 0 0 0 0 1 0')
        (root/'test.view').write_text('\n'.join(lines)+'\n',encoding='ascii')
        subprocess.run([str(binary),str(root),str(root/'test.view'),str(root/'segments')],check=True)
        return list(struct.iter_unpack('<2I4d',(root/'segments').read_bytes()))
def box(a,b,c,d,z):
    v=[(x,y,r)for r in (z-1,z)for x,y in [(a,b),(c,b),(c,d),(a,d)]]
    t=[(0,2,1,0),(0,3,2,0),(4,5,6,0),(6,7,4,0)]
    for j in range(4):
        k=(j+1)%4
        t.extend([(j,k,k+4,0),(j,k+4,j+4,0)])
    return v,t

assert __debug__
cube=box(-2,-1,2,1,0)
# A quad split across a tessellation diagonal must have no diagonal on paper.
a=project([cube])
assert len(a)==4 and all(segment[1]==2 for segment in a)
assert math.isclose(sum(math.hypot(x-u,y-v)for _,_,x,y,u,v in a),12)
# An intervening box clips both horizontal edges without moving the exposed ends.
a=project([cube,box(-.5,-2,.5,2,3)])
assert len(a)==10
for part,kind,x,y,u,v in a:
    if part==0 and abs(y-v)<1.e-8:
        assert math.isclose(abs(x-u),1.5,abs_tol=1.e-6)
# A second panel may coincide in projection and completely hide the first.
a=project([cube,box(-3,-2,3,2,3)])
assert len(a)==4 and all(k==1 for k,*_ in a)
# Material boundaries, sharp folds and cut faces are different line classes.
verts=[(-2,-1,0),(2,-1,0),(2,1,0),(-2,1,0)]
a=project([(verts,[(0,1,2,2),(2,3,0,3)])])
assert sorted(k for _,k,*_ in a)==[2,2,2,2,4]
a=project([(verts,[(0,1,2,99),(2,3,0,99)])])
assert [k for _,k,*_ in a]==[1]*4
verts[-1]=(-2,1,3)
a=project([(verts,[(0,1,2,2),(2,3,0,2)])])
assert sorted(k for _,k,*_ in a)==[2,2,2,2,3]
print('Passed six geometric checks')

