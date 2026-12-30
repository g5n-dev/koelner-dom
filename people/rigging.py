"""Skinning for the articulated workshop figures. The animation tracks remain
editable in the dope sheet. No handlers, embedded drivers or simulation cache.
Each bone follows a dedicated control with world-space Copy Transforms.
"""
from workshop import *
from visage import FACE
from math import pi
def ctl(which,i):
    s=63+14*i
    return {k:s+j for j,k in enumerate(['coat','head']+[name+side for side in ['-1','1']for name in ['boot','leg','calf','arm','sleeve','palm']])}[which]
def take(i,scene):
    c=part(scene.collection,FACE[i]+' · 角色',None)
    c.empty_display_size=.022
    controls={}
    for key in rest():
        id=ctl(key,i)
        old=next(o for o in scene.objects if o.name.startswith('K%03d '%id))
        coll=old.users_collection[0]
        name=old.name
        old.name='TEMP '+str(id)
        ob=part(coll,name,None)
        ob.empty_display_size=.022
        ob.rotation_mode='QUATERNION'
        ob.location=old.location;ob.rotation_quaternion=old.rotation_quaternion
        ob.scale=old.scale
        for k in old.keys():ob[k]=old[k]
        ob['通道']=key
        ob['说明']='动作控制 · 此位置与吊机教学版共用'
        if old.animation_data:
            an=ob.animation_data_create();an.action=old.animation_data.action
            an.action_slot=old.animation_data.action_slot
        source=old.data
        bpy.data.objects.remove(old,do_unlink=True)
        if source.users==0:bpy.data.meshes.remove(source)
        controls[key]=ob
    bpy.data.objects.remove(c,do_unlink=True)
    if i<2:swing(i,controls)
    return controls
def rest():
    # Joint positions of the undressed bind skeleton in metres.
    out={'coat':(0.,0.,0.),'head':(.004,0.,.573)}
    for j in (-1,1):
        side=str(j)
        for k,y,t in [('leg',.094,0.),('calf',.094,-.438),('boot',.094,-.866),
                      ('arm',.189,.488),('sleeve',.189,.187),('palm',.189,-.07)]:
            out[k+side]=(0.,j*y,t)
    return out
def bindspace(k):
    M=Matrix.Translation(rest()[k])
    if not k.startswith(('coat','head','boot')):M=M@Matrix.Rotation(pi,4,'Y')
    return M
class Tailor:
    def __init__(self,i,col,tracks,grips=()):
        self.id=i
        self.coll=col;self.tracks=tracks
        self.bases={k:bindspace(k)for k in rest()}
        for k in grips:
            self.bases[k]=Matrix.Translation(rest()[k])@Matrix.Rotation(pi/2,4,'Y')@Matrix.Translation((.061,0,-.052))
        name=FACE[i]+' · 骨架'
        self.rig=rig=part(col,name,bpy.data.armatures.new(name))
        self.rig.data.display_type='OCTAHEDRAL'
        self.rig.show_in_front=False
        rig.display_type='WIRE'
        rig['说明']='骨骼跟随动作控制，衣料由双四元数蒙皮变形。'
        layer=bpy.context.view_layer
        layer.objects.active=rig;rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        root=rig.data.edit_bones
        for k in rest():
            b=root.new(k)
            b.head=rest()[k]
            length=next(v for word,v in [('coat',.57),('head',.205),('leg',.438),('calf',.428),('boot',.135),
                                       ('arm',.301),('sleeve',.257),('palm',.131)]if k.startswith(word))
            # Map the design axis Z to Blender's conventional bone axis Y.
            m=self.bases[k]@Matrix.Rotation(pi/2,4,'X')
            b.tail=b.head+m.to_3x3()@Vector((0,length,0))
            b.matrix=m
            b.length=length
            if k!='coat':
                key='coat'
                for a,p in [('sleeve','arm'),('palm','sleeve'),('calf','leg'),('boot','calf')]:
                    if k.startswith(a):key=k.replace(a,p)
                b.parent=root[key]
        bpy.ops.object.mode_set(mode='OBJECT')
        for key in rest():
            b=rig.pose.bones[key]
            base=self.bases[key].inverted()@b.bone.matrix_local
            anchor=part(col,FACE[i]+' · 骨轴 '+key,None,tracks[key])
            anchor.matrix_basis=base;anchor.empty_display_size=.008
            co=b.constraints.new('COPY_TRANSFORMS')
            co.name='随动 · '+key;co.target=anchor;co.target_space='WORLD';co.owner_space='WORLD'
        rig.select_set(False)
        layer.update()
    def fabric(self,ob,key,weights):
        assert ob.type=='MESH' and ob.parent is None
        vertices=smooth_copy(ob,0)
        me=ob.data
        # The texture is evaluated on the cloth's material coordinates, even
        # while the two sleeves are moving in opposite directions.
        a=me.attributes.new('Pattern','FLOAT_VECTOR','POINT')
        a.data.foreach_set('vector',(vertices*.001).astype('f').ravel())
        for slot in ob.material_slots:slot.material=skin_texture(slot.material)
        me.transform(self.bases[key])
        total=np.sum(list(weights.values()),axis=0)
        assert np.max(abs(1.-total))<1e-5
        for k,w in weights.items():
            group=ob.vertex_groups.new(name=k)
            values=(np.clip(w,0,1)*1024).round().astype(int)
            for t in np.unique(values):
                if t>0:group.add(np.where(values==t)[0].tolist(),int(t)/1024,'REPLACE')
        mod=ob.modifiers.new('衣料 · 双四元数','ARMATURE')
        mod.object=self.rig;mod.use_deform_preserve_volume=True
        return ob
@lru_cache(None)
def skin_texture(mat):
    new=mat.copy()
    new.name=mat.name+' · 随形'
    g=new.node_tree
    for a in list(g.nodes):
        if a.type!='TEX_COORD':continue
        b=g.nodes.new('ShaderNodeAttribute');b.attribute_name='Pattern';b.location=a.location
        for link in list(a.outputs['Object'].links):g.links.new(b.outputs[1],link.to_socket)
        g.nodes.remove(a)
    return new


def bake(ob,matrices,label='Movement'):
    """One transform sample per frame, quaternion signs continuous."""
    ob.animation_data_clear()
    values=[];last=None
    for q in matrices:
        loc,rot,sc=Matrix(q).decompose()
        if last and rot.dot(last)<0:rot.negate()
        values.append([*loc,*rot]);last=rot
    values=np.array(values,dtype='f')
    ob.rotation_mode='QUATERNION'
    for a,b,c in [('location',0,3),('rotation_quaternion',3,7)]:
        setattr(ob,a,values[0,b:c])
        for k in range(b,c):
            if np.ptp(values[:,k])>1e-7:ob.keyframe_insert(data_path=a,index=k-b,frame=1,group=label)
    if not ob.animation_data:return
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    y=values[:,fc.array_index+(0 if fc.data_path=='location' else 3)]
                    mask=np.r_[True,(y[1:-1]!=y[:-2])|(y[1:-1]!=y[2:]),True]
                    pts=fc.keyframe_points
                    pts.add(int(mask.sum())-1)
                    pts.foreach_set('co',np.column_stack((np.nonzero(mask)[0]+1,y[mask])).astype('f').ravel())
                    for pt in pts:pt.interpolation='LINEAR'
                    fc.update()
def swing(i,controls):
    # More space for a full-width belted tunic. The joints, body lean,
    # step timing, arm lengths and tread contact points remain tied to Kran.
    import sys
    sys.path.insert(0,str(D.parent/'crane'))
    import workers as arm
    import motion as m
    for side in [-1,1]:
        k=str(side)
        out={part+k:[]for part in ['arm','sleeve','palm']}
        for f in range(1,m.N+1):
            old=arm.posed(i,f)
            top=old['arm'+k][:3,3]
            hum=old['arm'+k][:3,2]
            ulna=old['sleeve'+k][:3,2]
            eps=s(-.025,.34,ulna[0])*.118
            joint=top+arm.unit(hum+arm.Y*(eps*side*.66))*arm.LARM[0]
            wrist=joint+arm.unit(ulna+arm.Y*(eps*side*1.08))*arm.LARM[1]
            out['arm'+k].append(arm.shaft(top,joint))
            out['sleeve'+k].append(arm.shaft(joint,wrist))
            frame=arm.shaft(joint,wrist)
            frame[:3,3]=wrist
            out['palm'+k].append(frame@arm.turn(.055*side))
        for key,mats in out.items():bake(controls[key],mats,'Arm swing')

