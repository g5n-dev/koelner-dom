"""glTF 2.0 binary writer. No runtime extension or decoder required."""
import numpy as np
from pathlib import Path
import hashlib,json,struct,shutil,tempfile,subprocess

def sha(file):
    h=hashlib.sha256()
    with file.open('rb') as f:
        while part:=f.read(4<<20):h.update(part)
    return h.hexdigest()

class Document:
    def __init__(self,name,extras):
        self.scene={'name':name,'nodes':[],'extras':extras}
        self.g={'asset':{'version':'2.0','generator':'Koelner Dom / exchange'},
                'scene':0,'scenes':[self.scene],'nodes':[],'meshes':[],
                'bufferViews':[],'accessors':[],'materials':[]}
        self.bin=tempfile.TemporaryFile()
        self.stats={'triangles':0,'vertices':0,'primitives':0,'instances':0,'drawnTriangles':0}
        self.tri=[]
        self.files={}
    def push(self,table,obj):
        arr=self.g.setdefault(table,[])
        arr.append(obj)
        return len(arr)-1
    def view(self,data,target=None):
        offset=self.bin.tell()
        assert offset%4==0
        length=self.bin.write(data)
        assert length>0
        if length%4:self.bin.write(bytes(-length%4))
        obj={'buffer':0,'byteOffset':offset,'byteLength':length}
        if target:obj['target']=target
        return self.push('bufferViews',obj)
    def image(self,file):
        if file in self.files:return self.files[file]
        dat=file.read_bytes()
        mime='image/jpeg' if dat.startswith(b'\xff\xd8') else 'image/png'
        if mime=='image/png':
            assert dat.startswith(b'\x89PNG')
        else:
            # Strip Blender's JPEG COM markers, including the path to the
            # local project and render wall times. The DCT data is lossless.
            dat=subprocess.check_output(['jpegtran','-copy','none','-optimize',str(file)])
            if not dat.startswith(b'\xff\xd8') or b'Blender:File:' in dat:
                raise ValueError('Unexpected JPEG metadata')
        im=self.push('images',dict(mimeType=mime,bufferView=self.view(dat)))
        texture=self.push('textures',{'source':im})
        self.files[file]=texture
        return texture
    def access(self,data,target=None,bounds=False):
        # target is omitted for animation samplers
        rows=len(data)
        if not rows:raise ValueError('Empty accessor')
        arity=data.size//rows
        ty={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4'}[arity]
        if data.dtype.kind=='f':
            c=5126
            data=np.ascontiguousarray(data,dtype='<f4').reshape(rows,arity)
            if not np.isfinite(data).all():raise ValueError('Invalid float')
        else:
            assert arity==1 and target==34963 and 0<=data.min() and data.max()<2**32-1
            c=5123 if data.max()<65535 else 5125
            data=np.ascontiguousarray(data,dtype='<u2'if c==5123 else'<u4')
        acc=dict(bufferView=self.view(data,target),componentType=c,count=rows,type=ty)
        if bounds:acc.update(min=data.min(0).tolist(),max=data.max(0).tolist())
        return self.push('accessors',acc)
    def geometry(self,name,sections,extra):
        prim=[]
        count=0
        for mat,p,n,uv,ii in sections:
            assert p.shape==n.shape and p.shape[1]==3 and ii.shape[1]==3 and ii.max()<len(p)
            attrs={'POSITION':self.access(p,34962,True),'NORMAL':self.access(n,34962)}
            if uv is not None:
                assert uv.shape==(len(p),2)
                attrs['TEXCOORD_0']=self.access(uv,34962)
            prim.append(dict(attributes=attrs,material=mat,indices=self.access(ii.ravel(),34963)))
            self.stats['vertices']+=len(p)
            self.stats['primitives']+=1
            count+=len(ii)
        if not count: raise ValueError('Empty mesh '+name)
        self.stats['triangles']+=count
        self.tri.append(count)
        return self.push('meshes',dict(name=name,primitives=prim,extras=extra))
    def node(self,name,mesh=None,parent=None,**kwargs):
        elem=dict(name=name,**kwargs)
        if mesh is not None:
            elem['mesh']=mesh
            self.stats['instances']+=1
            self.stats['drawnTriangles']+=self.tri[mesh]
        index=self.push('nodes',elem)
        target=self.g['nodes'][parent] if parent is not None else self.scene
        target.setdefault('children'if parent is not None else'nodes',[]).append(index)
        return index
    def motion(self,tracks,fps,title):
        animation={'name':title,'channels':[],'samplers':[]}
        times={}
        for idx,properties in tracks.items():
            for prop,data in properties.items():
                if np.array_equal(data.min(0),data.max(0)):continue
                if len(data) not in times:
                    times[len(data)]=self.access(np.arange(len(data),dtype='<f4')/fps,bounds=True)
                si=len(animation['samplers'])
                animation['samplers'].append(dict(input=times[len(data)],output=self.access(data),interpolation='LINEAR'))
                animation['channels'].append(dict(sampler=si,target=dict(node=idx,path=prop)))
        self.stats['channels']=len(animation['channels'])
        self.push('animations',animation)
    def save(self,path):
        n=self.bin.tell()
        self.g['buffers']=[dict(byteLength=n)]
        self.stats.update(meshes=len(self.tri),materials=len(self.g['materials']),images=len(self.files))
        j=json.dumps(self.g,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode('utf8')
        j+=b' '*(-len(j)%4)
        size=n+28+len(j)
        if size>=2**31:raise ValueError('File too large for this profile')
        temp=path.with_suffix('.building')
        with temp.open('wb') as f:
            f.write(struct.pack('<4sIII4s',b'glTF',2,size,len(j),b'JSON'))
            f.write(j)
            f.write(struct.pack('<I4s',n,b'BIN\x00'))
            self.bin.seek(0)
            shutil.copyfileobj(self.bin,f,length=4<<20)
            assert f.tell()==size
        self.bin.close()
        temp.replace(path)
        self.stats.update(bytes=size,sha256=sha(path))
        return self.stats
