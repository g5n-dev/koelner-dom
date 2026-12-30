"""Helpers shared by the Atelier. All design functions use millimetres. Objects
are born at 1:1 scale in metres, also when linked into the crane scene."""
import sys,gzip,json,math,random
from pathlib import Path
from functools import lru_cache
import bpy,numpy as np
from mathutils import Vector, Matrix
from palette import *
D=Path(__file__).resolve().parent
PI=math.pi
TAU=2*PI
V=np.asarray
def lin(lo,hi,t):return np.clip((t-lo)/(hi-lo),0,1)
def s(lo,hi,t):
    t=lin(lo,hi,t)
    return t*t*(3-2*t)
def bell(t):return np.exp(-np.minimum(np.asarray(t)**2,42))
def norm(t):return np.linalg.norm(t,axis=-1)
def unit(t):return t/np.maximum(norm(t)[...,None],1e-9)
def part(col,tag,shape,parent=None):
    o=bpy.data.objects.new(tag,shape)
    col.objects.link(o)
    if parent is not None:o.parent=parent
    return o
def tint(a,b,k):
    return np.asarray(a)+(np.asarray(b)-np.asarray(a))*np.asarray(k)[...,None]
def bind(data,key,val,color=True,domain='POINT'):
    if color:
        layer=data.color_attributes.new(key,'FLOAT_COLOR',domain)
        layer.data.foreach_set('color',np.c_[val,np.ones(len(val))].astype('f').ravel())
    else:
        layer=data.attributes.new(key,'FLOAT',domain)
        layer.data.foreach_set('value',V(val,dtype='f').ravel())
def geo(tag,v,f,mat,smooth=True,uv=None,check=False):
    mesh=bpy.data.meshes.new(tag)
    if not isinstance(f,np.ndarray):
        try:f=V(f,dtype='i')
        except ValueError:pass
    if isinstance(f,np.ndarray) and f.ndim==2 and 3<=f.shape[1]<=4:
        if not np.all(np.isfinite(v)):raise ValueError(tag+' invalid coordinates')
        mesh.vertices.add(len(v));mesh.vertices.foreach_set('co',np.array(v,dtype='f').ravel()*.001)
        mesh.loops.add(f.size);mesh.loops.foreach_set('vertex_index',f.astype('i').ravel())
        mesh.polygons.add(len(f));mesh.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1],dtype='i'))
        mesh.update(calc_edges=True)
    else:
        mesh.from_pydata((np.asarray(v)*.001).tolist(),[],list(f));mesh.update()
    if uv is not None:
        u=mesh.uv_layers.new(name='UVMap')
        u.data.foreach_set('uv',V(uv,dtype='f').ravel())
    if mat:mesh.materials.append(mat)
    if smooth:mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),dtype=bool))
    if check and mesh.validate(verbose=False):raise ValueError('Check '+tag)
    mesh.update()
    return mesh
def meshpart(col,tag,v,f,mat,parent=None,**kwargs):
    return part(col,tag,geo(tag,v,f,mat,**kwargs),parent)
def loft(n,m,circular=True,flip=False):
    a=np.arange(n*m,dtype='i').reshape(n,m)
    b=np.roll(a,-1,axis=1)
    if not circular:a=a[:,:-1];b=b[:,:-1]
    q=np.stack((a[:-1],b[:-1],b[1:],a[1:]),axis=-1).reshape(-1,4)
    return q if not flip else q[:,::-1].copy()
def tube(P,R,n=8,up=(0.,0.,1.)):
    P=V(P);d=unit(np.gradient(P,axis=-2))
    i=unit(np.cross(d,V(up)))
    j=unit(np.cross(d,i))
    theta=np.arange(n)*TAU/n
    radii=np.broadcast_to(R,P.shape[:-1])
    pts=P[...,None,:]+radii[...,None,None]*(i[...,None,:]*np.cos(theta[:,None])+j[...,None,:]*np.sin(theta[:,None]))
    k=P.shape[-2];count=P.size//(3*k)
    f=loft(k,n)
    fs=f[None,...]+(np.arange(count)*k*n)[:,None,None]
    return pts.reshape(-1,3),fs.reshape(-1,4)
def strands(col,tag,lines,radii,mat,parent=None):
    v=V(lines,dtype='f')
    if not np.all(np.isfinite(v)):raise ValueError('Hair '+tag)
    m,n,_=v.shape
    h=bpy.data.hair_curves.new(tag)
    h.add_curves([n]*m)
    h.attributes['position'].data.foreach_set('vector',(v.ravel()*.001))
    r=np.broadcast_to(radii,(m,n))
    h.attributes.new('radius','FLOAT','POINT').data.foreach_set('value',(r.astype('f')*.001).ravel())
    h.materials.append(mat)
    h.update_tag()
    return part(col,tag,h,parent)
@lru_cache(None)
def read(key):
    d=json.load(gzip.open(D/'bases'/(key+'.json.gz')))
    assert d['license']=='CC0'
    return V(d['points'])*.001,d['polygons'],V(d['group']),V(d['uv'])*.000001,V(d['centre'])*.001
def smooth_copy(o,n=1):
    if n:
        a=o.modifiers.new('Catmull-Clark · '+str(n),'SUBSURF')
        a.levels=n;a.render_levels=n
        ob=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m=bpy.data.meshes.new_from_object(ob,preserve_all_data_layers=True,depsgraph=bpy.context.evaluated_depsgraph_get())
        old=o.data;o.modifiers.clear();o.data=m
        if not old.users:bpy.data.meshes.remove(old)
    v=np.zeros(len(o.data.vertices)*3,dtype='f')
    o.data.vertices.foreach_get('co',v)
    return v.reshape(-1,3).astype(float)*1000.
def put(o,v):
    o.data.vertices.foreach_set('co',np.asarray(v,dtype='f').ravel()*.001)
    o.data.update()
def normals(o):
    v=np.zeros(len(o.data.vertices)*3,dtype='f')
    o.data.vertices.foreach_get('normal',v)
    return v.reshape(-1,3).astype(float)
def source(o,key):
    o['Origin']='Blender Studio · Dan Ulrich / Human Base Meshes v1.4.1 · CC0'
    o['Source mesh']=key
    return o

