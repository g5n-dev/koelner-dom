"""Project the exposed 1880 edges with the vector atlas' hidden-line engine.
Axes and crop come from the very same camera used for the colour renders.
"""
from pathlib import Path
import argparse,struct,subprocess,math,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'drawings'))
from project import read,intervals

def trace(station,geo,exe,work):
    db=read(geo/'base.json')
    key=read(station)
    w,h=key['render'];s=key['ortho_scale'];matrix=key['camera']
    frame=key['years']['1880']
    cut=next(i for i,m in enumerate(db['materials'])if '剖切面'in m['name'])
    present=intervals();lines=[]
    basis=[[matrix[r][k]for r in range(3)] for k in range(3)]
    for m in db['scenes']['1']:
        if m['group'].split('/')[0] in ('00','01') or m['group']=='02/场地':continue
        if not any(lo<=frame<=hi for lo,hi in present[m['name']]):continue
        a=m['m']
        transform=[sum(b[r]*(a[4*r+d]-(matrix[r][3] if d==3 else 0.)) for r in range(3)) for b in basis for d in range(4)]
        lines.append(' '.join(map(str,[m['i'],len(lines),*transform])))
    work.mkdir(parents=True,exist_ok=True)
    density=3
    header=[w*density,h*density,w*density/s,-s*.5,-s*.5*h/w,.073,50,cut,len(lines)]
    view=work/'projection.view'
    view.write_text(' '.join(map(str,header))+'\n'+'\n'.join(lines)+'\n',encoding='ascii')
    edge=work/'projection.seg'
    subprocess.run([str(exe.resolve()),str(geo.resolve()),str(view),str(edge)],check=True)
    sizes=[0]*5
    # Store lines in units of 1/10 px, centred exactly on the optical axis.
    fmt=struct.Struct('<4H')
    with (work/'traces.bin').open('wb')as f:
        for _,t,x,y,u,v in struct.iter_unpack('<2I4d',edge.read_bytes()):
            if t not in (2,3) or math.hypot(u-x,v-y)<(.084 if t==2 else .215):continue
            p=tuple(round(a*10) for a in (w*.5+x*w/s,h*.5-y*w/s,w*.5+u*w/s,h*.5-v*w/s))
            if not all(0<=k<32768 for k in p):raise ValueError(p)
            f.write(fmt.pack(p[0]|(32768 if t==3 else 0),*p[1:]))
            sizes[t]+=1
    print('Projected contours and creases',sizes[2:4])

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('station','geo','bin','out'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    trace(a.station,a.geo,a.bin,a.out)

