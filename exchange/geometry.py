"""Project Blender loops to native glTF primitives, preserving shared meshes."""
from pathlib import Path
import json
import numpy as np

def get(seq,attr,n,kind='f'):
    xyz=np.empty(len(seq)*n,dtype=kind)
    seq.foreach_get(attr,xyz)
    return xyz if n==1 else xyz.reshape(-1,n)

def yup(a):
    b=a[:,(0,2,1)].copy()
    b[:,2]*=-1
    return b

def pixel(n):
    if n.type=='BSDF_PRINCIPLED':return n

class Geometry:
    def __init__(self,doc,textures):
        self.doc=doc
        self.folder=textures
        self.tiles={} if textures is None else json.loads((textures/'tiles.json').read_text('utf-8'))
        self.materials={}
        self.meshes={}
        self.counters={'nullNormals':0,'droppedTriangles':0,'flatTriangles':0,'sourcePolygons':0}
    def material(self,m):
        if m in self.materials:return self.materials[m]
        tile=self.tiles.get(m.name)
        col=list(m.diffuse_color)[:3]
        col=[float(np.clip(a,0,1))for a in col]+[1.]
        bs=next((n for n in m.node_tree.nodes if pixel(n)),None)if m.node_tree else None
        surface=dict(metallicFactor=float(m.metallic),roughnessFactor=max(.06,float(m.roughness)))
        rec=dict(name=m.name,doubleSided=True,pbrMetallicRoughness=surface)
        if tile is not None:
            basename=tile['file']
            if Path(basename).name!=basename:raise ValueError(basename)
            slot=dict(index=self.doc.image(self.folder/basename))
            surface['baseColorTexture']=slot
            if tile['kind']=='glass':
                surface.update(baseColorFactor=[.38,.42,.5,1.],roughnessFactor=.21)
                rec.update(emissiveTexture=slot,emissiveFactor=[.38,.38,.38])
        else:
            surface.update(baseColorFactor=col)
            if bs and not bs.inputs['Emission Strength'].is_linked and bs.inputs['Emission Strength'].default_value>.01:
                rec.update(emissiveFactor=col[:3])
        mat=self.doc.push('materials',rec)
        self.materials[m]=mat
        return mat
    def getmesh(self,me):
        if me in self.meshes:return self.meshes[me]
        extra=dict(blenderMesh=me.name,sourceVertices=len(me.vertices),sourcePolygons=len(me.polygons))
        self.counters['sourcePolygons']+=len(me.polygons)
        mesh=self.doc.geometry(me.name,self.sections(me),extra)
        self.meshes[me]=mesh
        return mesh
    def sections(self,me):
        me.calc_loop_triangles()
        pos=get(me.vertices,'co',3)
        vi=get(me.loops,'vertex_index',1,'i')
        nr=get(me.corner_normals,'vector',3)
        assert len(nr)==len(vi)
        length=np.linalg.norm(nr,axis=1)
        zero=length<1e-9
        if zero.any():
            nr[zero]=(0.,0.,1.)
            length[zero]=1.
            self.counters['nullNormals']+=int(zero.sum())
        nr/=length[:,None]
        origuv=get(me.uv_layers.active.uv,'vector',2)if me.uv_layers else None
        tri=get(me.loop_triangles,'loops',3,'i')
        mid=get(me.loop_triangles,'material_index',1,'i')
        assert len(tri)==(len(me.loops)-2*len(me.polygons))
        corner_face=None
        box_planes=None
        for mat_id in np.unique(mid):
            m=me.materials[int(mat_id)]
            index=self.material(m)
            tile=self.tiles.get(m.name)
            tid=tri[mid==mat_id]
            # A few pole caps have coincident corners. Preserve the Blender
            # mesh, but omit exactly zero-area triangles from this derivative.
            flat=np.zeros(len(tid),dtype=bool)
            for start in range(0,len(tid),131072):
                ix=tid[start:start+131072]
                x,y,z=pos[vi[ix]].astype('<f8').transpose(1,0,2)
                flat[start:start+len(ix)]=(np.cross(y-x,z-x)==0.).all(axis=1)
            if flat.any():
                self.counters['flatTriangles']+=int(flat.sum())
                self.counters['droppedTriangles']+=int(flat.sum())
                tid=tid[~flat]
                if not len(tid):continue
            # Split exactly when vertex, corner normal or UV differs. Preserve
            # distinct source vertices that happen to occupy the same location.
            corners,rev=np.unique(tid,return_inverse=True)
            points=vi[corners]
            nn=nr[corners]
            pp=pos[points]
            uv=None
            if tile:
                w,h=tile['width'],tile['height']
                how=tile['kind']
                if how in ('uv','glass','timber'):
                    if origuv is None:raise ValueError('Missing UV for '+me.name+' / '+m.name)
                    uv=origuv[corners].copy()
                elif how=='vertical':
                    # Match the Blender brick coordinates. This also keeps the
                    # height of each masonry course consistent through corners.
                    uv=np.column_stack((pp[:,0]+pp[:,1],pp[:,2]))
                elif how=='floor':uv=pp[:,:2].copy()
                elif how in ('object','box'):
                    if corner_face is None:
                        face=get(me.polygons,'normal',3)
                        corner_face=np.repeat(np.argmax(abs(face),axis=1),get(me.polygons,'loop_total',1,'i'))
                        box_planes=np.array([[1,2],[0,2],[0,1]],dtype='i')
                    uv=np.take_along_axis(pp,box_planes[corner_face[corners]],axis=1)
                else:raise ValueError(how)
                uv/=np.array([w,h],dtype='f')
                uv[:,1]=1.-uv[:,1]
                if not np.isfinite(uv).all():raise ValueError(me.name)
            a=np.empty((len(points),4 if uv is None else 6),dtype='<i4')
            a[:,0]=points
            a[:,1:4]=np.rint(nn*1e6).astype('i')
            if uv is not None:a[:,4:]=uv.view('i4')
            key=a.view('V'+str(a.strides[0])).ravel()
            _,unique,remap=np.unique(key,return_index=True,return_inverse=True)
            inds=remap.ravel()[rev.ravel()].reshape(-1,3)
            dupe=(inds[:,0]==inds[:,1])|(inds[:,1]==inds[:,2])|(inds[:,0]==inds[:,2])
            if dupe.any():
                self.counters['droppedTriangles']+=int(dupe.sum())
                inds=inds[~dupe]
                if not len(inds):continue
                keep,remap=np.unique(inds,return_inverse=True)
                unique=unique[keep]
                inds=remap.reshape(-1,3)
            # Layout vertices in source order for spatial locality.
            order=np.argsort(unique)
            indexmap=np.empty(len(order),dtype='<u4')
            indexmap[order]=np.arange(len(order),dtype='<u4')
            inds=indexmap[inds]
            unique=unique[order]
            p=yup(pp[unique])
            n=yup(nn[unique])
            tex=None if uv is None else uv[unique]
            if not dupe.any():
                assert np.array_equal(pp[unique[inds]],pos[vi[tid]])
                assert np.max(np.abs(nn[unique[inds]]-nr[tid]))<2e-6
                if tex is not None:assert np.array_equal(tex[inds],uv[rev.ravel()].reshape(-1,3,2))
            yield index,p,n,tex,inds
