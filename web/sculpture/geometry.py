"""高唱诗班雕塑的离线 WebGL2 导出器，保留 Blender 角点法线、三角面、全部分组和织纹。
Blender 5.2 后台运行。从精雕版或独立的 14 / 15 场景文件读取。用 --out 指定新的空目录。
"""
from pathlib import Path
import bpy,os,sys,time,zlib,argparse,base64,json,numpy as np
assert bpy.app.background and sys.byteorder=='little'
cli=argparse.ArgumentParser()
cli.add_argument('--out',type=Path,required=True)
cli.add_argument('--pieces',type=str,default='all')
cli.add_argument('--force',action='store_true')
args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
root=args.out.resolve()
if root.is_dir() and list(root.glob('*.js')) and not args.force:raise FileExistsError(root)
root.mkdir(parents=True,exist_ok=True)
sc=next(s for s in bpy.data.scenes if s.name.startswith('14 '))
pieces={o['柱位编号']:o for o in sc.objects if '主像'in o}
assert len(pieces)==14
def flat(x,k,n=1,d='i'):
    a=np.empty(len(x)*n,dtype=d)
    x.foreach_get(k,a)
    return a.reshape(-1,n) if n>1 else a
def pack(a):
    if isinstance(a,np.ndarray):a=a.tobytes()
    return base64.b64encode(zlib.compress(a,8)).decode()
def send(tag,meta,z):
    v=json.dumps(meta,ensure_ascii=False,separators=(',',':'))
    f=root/(tag+'.js')
    tmp=f.with_suffix('.part')
    tmp.write_text('window.ChorDaten("'+tag+'",'+v+',"'+z+'");\n',encoding='utf8')
    tmp.replace(f)
    return len(z)
img=sorted([i for i in bpy.data.images if i.name.startswith('自绘纹样')],key=lambda t:t.name)
assert len(img)==3
stack=[]
for im in img:
    assert tuple(im.size)==(640,640)
    a=np.empty(640*640*4,'f')
    im.pixels.foreach_get(a)
    stack.append(np.clip(np.rint(a.reshape(640,640,4)*255),0,255).astype('uint8'))
send('damask',dict(height=640,width=640,layers=[n.name for n in img]),pack(np.stack(stack)))
def octa(v):
    # 将球面法线展开为八面体的两个小数坐标。
    n=(v/np.maximum(1e-9,np.abs(v).sum(axis=1)[:,None])).astype('f')
    a=n[:,:2].copy()
    back=n[:,2]<0
    a[back]=(1.-np.abs(a[back,::-1]))*np.where(a[back]>=0,1.,-1.)
    return np.clip(np.rint(a*127.),-127,127).astype(np.int8).view(np.uint8)
def mater(m):
    c=m.diffuse_color
    b=next((n.image for n in m.node_tree.nodes if n.type=='TEX_IMAGE'),None)
    name=m.name.split('  ·  ',1)[-1]
    k=1 if name in ('金箔亮边','磨光贴金','失光金箔','金色底漆')else 2 if name in ('赭石面色','象牙面色','肤色底层')else 0
    return [name,*[round(x,6)for x in c[:3]],round(m.metallic,4),round(m.roughness,4),img.index(b) if b in img else -1,k]
def write(j):
    t=time.monotonic()
    o=pieces[j];me=o.data;me.calc_loop_triangles()
    pos=flat(me.vertices,'co',3,'f')
    nd=flat(me.corner_normals,'vector',3,'f')
    uv=flat(me.uv_layers.active.uv,'vector',2,'f')
    glaze=flat(me.attributes['色晕'].data,'value',1,'f')
    assert np.isfinite(pos).all() and np.isfinite(nd).all() and np.isfinite(uv).all()
    gl=(glaze*255.).round().clip(0,255).astype('u1')
    tri=flat(me.loop_triangles,'loops',3,'i')
    li=flat(me.loops,'vertex_index')
    mi=flat(me.polygons,'material_index').astype('u1')
    mat=np.repeat(mi,flat(me.polygons,'loop_total'))
    assert len(mat)==len(li)
    part=np.fromiter((v.groups[0].group for v in me.vertices),dtype='u1',count=len(me.vertices))
    tcomp=part[li[tri[:,0]]]
    assert (part[li[tri]]==tcomp[:,None]).all()
    # 保留硬边和材质边界。程序网格的 UV 断缝已有成对顶点。
    ot=octa(nd)
    assert len(pos)<1<<30
    group=(li.astype(np.uint64)<<24)|(mat.astype(np.uint64)<<16)|(ot[:,0].astype(np.uint64)<<8)|ot[:,1].astype(np.uint64)
    key,first,rev=np.unique(group,return_index=True,return_inverse=True)
    rev=rev.reshape(-1)
    assert np.array_equal(uv[first][rev],uv)
    nv=len(key)
    vv=li[first]
    lo=pos.min(axis=0);hi=pos.max(axis=0)
    uv0=uv.min(axis=0);uv1=uv.max(axis=0)
    raw=np.zeros((nv,16),np.uint8)
    raw.view('<u2')[:,:3]=np.rint((pos[vv]-lo)/(hi-lo)*65535.).clip(0,65535).astype(np.uint16)
    raw[:,6:8]=ot[first]
    raw.view('<u2')[:,4:6]=np.rint((uv[first]-uv0)/(uv1-uv0)*65535.).clip(0,65535).astype(np.uint16)
    raw[:,12]=mat[first];raw[:,13]=part[vv];raw[:,14]=gl[vv];raw[:,15]=255
    # 每块一个连续索引区间。对差值按字节分平面并无损压缩。
    idx=[];parts=[];total=0
    for k,g in enumerate(o.vertex_groups):
        r=rev[tri[tcomp==k]].reshape(-1)
        xyz=pos[part==k]
        idx.append(r)
        parts.append(dict(group=g.name[4:],id=k,start=total,count=len(r),vs=len(xyz),
            lo=xyz.min(0).round(5).tolist(),hi=xyz.max(0).round(5).tolist()))
        total+=len(r)
    idx=np.concatenate(idx).astype(np.int32)
    assert total==3*len(tri) and idx.min()==0 and idx.max()==nv-1
    delta=np.diff(idx,prepend=np.int32(0))
    zig=((delta<<1)^(delta>>31)).astype('<u4').view('u1').reshape(-1,4)
    dv=np.diff(raw,axis=0,prepend=np.zeros((1,16),dtype='u1'))
    assert (np.cumsum(dv,axis=0,dtype=np.uint8)==raw).all()
    assert (np.cumsum(delta,dtype=np.int32)==idx).all()
    info=dict(j=j,name=o['主像'],nv=nv,vertices=len(pos),nf=len(mi),nt=len(tri),lo=lo.tolist(),hi=hi.tolist(),
              uv0=uv0.tolist(),uv1=uv1.tolist(),parts=parts,mats=[mater(m)for m in me.materials])
    size=send('f%02d'%j,info,pack(dv.T.tobytes()+zig.T.tobytes()))
    print('FIG',j,o['主像'],'v',nv,'t',len(tri),'uv',uv0.round(3),uv1.round(3),'MiB',round(size/1048576,3),'s',round(time.monotonic()-t,1),flush=True)
for j in range(14) if args.pieces=='all'else map(int,args.pieces.split(',')):write(j)
print('Export complete',flush=True)

