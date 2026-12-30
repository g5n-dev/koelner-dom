"""Validate the release GLBs against the project's two CSV timelines or crane matrices.

Requires NumPy. The optional --web-data argument is the directory unpacked by
web/crane/build.py. The structural glTF validator is a separate test.
"""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,struct,sys
import numpy as np
P=Path(__file__).resolve().parent
from binary import sha

def rows(name):
    with (P.parent/'index'/name).open(encoding='utf-8-sig',newline='')as f:return list(csv.reader(f))[1:]

class Read:
    def __init__(self,file):
        with file.open('rb')as f:
            sig,v,size,n,kind=struct.unpack('<4sIII4s',f.read(20))
            assert (sig,v,size,kind)==(b'glTF',2,file.stat().st_size,b'JSON')
            self.g=json.loads(f.read(n))
            nbin,tag=struct.unpack('<I4s',f.read(8))
            assert tag==b'BIN\x00'and size==28+n+nbin
            assert self.g['buffers']==[dict(byteLength=nbin)]
        self.b=np.memmap(file,dtype='u1',mode='r',offset=n+28)
        assert len(self.b)==nbin
        self.nodes={i:o for i,o in enumerate(self.g['nodes'])if 'mesh'in o}
        seen=set()
        def check(i):
            assert i not in seen
            seen.add(i)
            e=self.g['nodes'][i]
            if i not in self.nodes:
                assert not set(e).intersection({'translation','rotation','scale','matrix'})
            for c in e.get('children',[]):check(c)
        for i in self.g['scenes'][0]['nodes']:check(i)
        assert len(seen)==len(self.g['nodes'])
        assert len({e['extras']['id']for e in self.nodes.values()})==len(self.nodes)
        for item in self.g['images']:
            assert 'uri' not in item
        self.meta=self.g['scenes'][0]['extras']
    def read(self,index):
        a=self.g['accessors'][index]
        b=self.g['bufferViews'][a['bufferView']]
        dt={5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
        cols={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        first=b['byteOffset']
        arr=self.b[first:first+b['byteLength']].view(dt).reshape(a['count'],cols)
        assert np.isfinite(arr).all()
        return arr
    def samples(self,anim,c):
        sam=anim['samplers'][c['sampler']]
        ti=self.read(sam['input']).ravel().astype('f8')*24
        fr=ti.round().astype('i')+1
        assert np.max(abs(ti+1-fr))<.001 and (np.diff(fr)>0).all() and fr[0]==1
        v=self.read(sam['output'])
        assert len(v)==len(fr)
        return fr,v,sam['interpolation']
    def geometry(self):
        coords={};counts=[]
        for j,m in enumerate(self.g['meshes']):
            chunks=[];n=0
            for p in m['primitives']:
                at=p['attributes']
                pos=self.read(at['POSITION'])
                nn=self.read(at['NORMAL'])
                if 'TEXCOORD_0'in at:assert len(self.read(at['TEXCOORD_0']))==len(pos)
                assert np.abs(np.linalg.norm(nn,axis=1)-1).max()<2e-6
                ii=self.read(p['indices']).ravel().reshape(-1,3)
                assert ii.max()<len(pos) and ii.min()==0
                chunks.append(pos)
                n+=len(ii)
            coords[j]=np.concatenate(chunks,axis=0)
            counts.append(n)
        return coords,counts

def rotmat(q):
    x,y,z,w=q.T
    assert np.max(abs((q*q).sum(axis=1)-1))<3e-6
    return np.stack([1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),
                      2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),
                      2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)],axis=1).reshape(-1,3,3)

def crane(gl,web_data):
    anim,=gl.g['animations']
    index=rows('吊机构件.csv')
    subset=[r[0]for r in index if not gl.meta['crossSection'] or int(r[5])]
    assert sorted(n['extras']['id']for n in gl.nodes.values())==subset
    channels={}
    for ch in anim['channels']:
        i=ch['target']['node'];prop=ch['target']['path']
        frame,v,interp=gl.samples(anim,ch)
        assert interp=='LINEAR' and np.array_equal(frame,np.arange(1,1010))
        assert prop not in channels.setdefault(i,{})
        if prop=='rotation':assert ((v[1:]*v[:-1]).sum(axis=1)>=0).all()
        channels[i][prop]=v.astype('<f8')
    ref=None;matdiff=0.
    if web_data:
        meta=json.loads((web_data/'data.json').read_text('utf-8'))
        blob=gzip.decompress((web_data/'scene.bin').read_bytes())
        size=1009*104*48
        cube=np.frombuffer(blob[-size:],dtype='u1').reshape(-1,1009).T.copy()
        assert hashlib.sha256(cube.tobytes()).hexdigest()==meta['matrix_sha256']
        ref=cube.view('<f4').reshape(1009,104,3,4)
    xchg=np.array([[1,0,0],[0,0,1],[0,-1,0]],dtype='f8')
    for i,n in gl.nodes.items():
        def grid(key):
            v=np.broadcast_to(n[key],(1009,len(n[key])))
            a=channels.get(i,{}).get(key,v)
            assert abs(a[0]-v[0]).max()<2e-6
            return a
        k=int(n['extras']['id'][1:])
        xyz=grid('translation')
        A=rotmat(grid('rotation'))*grid('scale')[:,None,:]
        if ref is not None:
            mat=np.concatenate([xchg.T@A@xchg,(xyz@xchg)[:,:,None]],axis=2)
            matdiff=max(matdiff,float(abs(mat-ref[:,k-1]).max()))
        if k==40:
            info=np.array([r[6:8]+r[14:16]for r in rows('吊机动作逐帧.csv')],dtype='f8')
            pos=xyz-1.145*A[:,:,1]
            hook=float(abs(xyz[:,:2]-info[:,:2]).max())
            stone=float(abs(pos[:,:2]-info[:,2:]).max())
    assert len(channels)==82 and max(hook,stone)<4e-6 and matdiff<2e-5
    return dict(objects=len(gl.nodes),animated=len(channels),samples=1009,
        hookMaxErrorMetres=hook,stoneMaxErrorMetres=stone,
        matricesChecked=1009*len(gl.nodes)if web_data else 0,maxMatrixError=matdiff if web_data else None)

def architecture(gl):
    reg=rows(gl.meta['index'])
    for n in gl.nodes.values():
        r=reg[n['extras']['id']-1]
        assert r[0]==n['extras']['label'] and r[1]==n['extras']['group']
        assert gl.g['meshes'][n['mesh']]['name']==r[10]
        x,z,my=n['translation']
        if abs(np.array([x,-my,z])-np.array(r[14:17],dtype='f8')).max()>.00015:
            raise ValueError('Unexpected origin: '+r[0])
    out={}
    if 'animations'in gl.g:
        assert len(gl.g['animations'])==2 and len(gl.nodes)==1991
        for j,anim in enumerate(gl.g['animations']):
            last=[4561,1849][j]
            marks=anim['extras']['markers']
            assert len(marks)==[48,26][j]
            seen=set()
            counts=np.zeros(last,'i')
            for c in anim['channels']:
                node=c['target']['node']
                assert c['target']['path']=='scale'and node not in seen
                seen.add(node)
                desc=gl.nodes[node]['extras']
                r=reg[desc['id']-1]
                ref=np.zeros(last,bool)
                if j==0:
                    for pair in r[3].split(' / '):
                        a,b=map(int,pair.split('–'));ref[a-1:b]=True
                elif r[8]:ref[int(r[8])-1:]=True
                fr,v,interp=gl.samples(anim,c)
                assert interp=='STEP' and fr[-1]==last
                shown=(v!=0).any(axis=1)
                assert np.allclose(v,np.outer(shown,desc['assembledScale']),atol=2e-6,rtol=0)
                test=np.repeat(shown,np.diff(np.append(fr,last+1)))
                assert np.array_equal(ref,test),desc['id']
                counts+=test
                if j:assert np.allclose(v[-1],gl.nodes[node]['scale'])
            assert len(seen)==len(gl.nodes)
            for m in marks:assert m['objects']==counts[m['frame']-1]
            if j==0:
                states=rows('营建史年表.csv')
                assert [int(r[4])for r in states]==[m['frame']for m in marks]
                assert [int(r[2])for r in states]==[int(m['name'].split()[0])for m in marks]
            else:
                expected=rows('装配与代码.csv')
                assert [m['frame']for m in marks]==[int(r[7])for r in expected]
            out[anim['name']]=dict(channels=len(seen),frames=last,markers=len(marks),
                testedStates=last*len(seen),final=int(counts[-1]))
    coord,tri=gl.geometry()
    total=0;maxerr=0.;measured=[];errlist=[]
    all_bounds=[]
    for n in gl.nodes.values():
        r=reg[n['extras']['id']-1]
        s=n['extras'].get('assembledScale',n['scale'])
        A=rotmat(np.array([n['rotation']]))[0]*np.array(s)[None,:]
        t=np.asarray(n['translation'])
        include=n['extras'].get('assemblyStep') and not r[1].startswith('00/')
        # Unproject extrema from actual vertices, not transformed local boxes.
        vec=coord[n['mesh']]
        xyz=(vec@A.T+t)[:,[0,2,1]]
        xyz[:,1]*=-1.
        box=np.r_[xyz.min(0),xyz.max(0)]
        if include:
            total+=tri[n['mesh']]
            all_bounds.append(box)
        err=abs(box-np.array(r[17:23],dtype='f8')).max()
        maxerr=max(maxerr,float(err))
        errlist.append(float(err))
        measured.append(n['extras']['id'])
    if measured:
        if gl.meta.get('study'):
            assert maxerr<.038, maxerr
            out.update(level='study',medianBoundDifferenceMetres=float(np.median(errlist)),
                       percentile95BoundDifferenceMetres=float(np.percentile(errlist,95)))
        elif maxerr>.00025:raise ValueError(f'Coordinate discrepancy {maxerr}')
        out.update(boundsChecks=len(measured),maxCsvErrorMetres=maxerr)
        if all_bounds:
            boxes=np.array(all_bounds)
            out.update(bounds=[boxes[:,:3].min(0).tolist(),boxes[:,3:].max(0).tolist()],trianglesWithinModel=total)
    out.update(objects=len(gl.nodes),meshes=len(coord),triangles=sum(tri))
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--web-data',type=Path)
    ap.add_argument('--report',type=Path)
    opt=ap.parse_args()
    if not __debug__:raise RuntimeError('Do not disable assertions')
    gl=Read(opt.file)
    is_crane='crossSection'in gl.meta
    if is_crane:
        out=crane(gl,opt.web_data)
        _,n=gl.geometry();out.update(triangles=sum(n))
    else:out=architecture(gl)
    out.update(sha256=sha(opt.file),name=opt.file.name)
    text=json.dumps(out,indent=1,ensure_ascii=False)+'\n'
    if opt.report:
        if opt.report.suffix!='.json':raise ValueError(opt.report)
        opt.report.write_text(text,'utf8')
    print(text)
if __name__=='__main__':main()
