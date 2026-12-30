"""Two independent STEP tracks over the same historical Blender meshes.

No mesh or time is approximated here. GLB has no core viewport switch. STEP
scale animation toggles the original scale and zero, including true gaps
between destruction, temporary infill and reconstruction. The base pose is
the present-day model. The two clips are alternatives, never cross-fade them.
"""
import numpy as np

def spans(text):
    pairs=[]
    for segment in text.split(' / '):
        a,b=map(int,segment.split('–'))
        assert 1<=a<=b<=4561 and (not pairs or pairs[-1][1]<a)
        pairs.append((a,b))
    return pairs

def intervals(meta,history):
    if history:return spans(meta['historyFrames'])
    f=meta.get('seatedFrame')
    return [(f,1849)] if f is not None else []

def keys(meta,history,limit):
    it=intervals(meta,history)
    curve={1:False}
    for start,end in it:
        curve[start]=True
        if end<limit:curve[end+1]=False
    curve[limit]=bool(it and it[-1][1]==limit)
    return tuple(sorted(curve.items()))

def clip(gl,sc,nodes,details,history):
    end=4561 if history else 1849
    fps=24
    assert sc.frame_end==end and sc.render.fps==fps
    title='01 · Baugeschichte' if history else '02 · Aufbau'
    dates=sorted((m.frame,m.name) for m in sc.timeline_markers)
    markers=[dict(name=n,frame=f,seconds=(f-1)/fps)for f,n in dates]
    assert len(markers)==(48 if history else 26)
    anim={'name':title,'channels':[],'samplers':[],
        'extras':dict(blenderScene=sc.name,markers=markers,frameStart=1,frameEnd=end,fps=fps)}
    cache={}
    times={}
    def sampler(kf,s):
        kk=(kf,s)
        if kk not in cache:
            frames=tuple(f for f,on in kf)
            if frames not in times:
                times[frames]=gl.access((np.asarray(frames,dtype='f')-1)/fps,bounds=True)
            scale=np.asarray([s if on else (0.,0.,0.) for f,on in kf],dtype='f')
            si=len(anim['samplers'])
            anim['samplers'].append(dict(input=times[frames],output=gl.access(scale),interpolation='STEP'))
            cache[kk]=si
        return cache[kk]
    hist=[]
    for obj,node in nodes.items():
        desc=details[obj]
        elem=gl.g['nodes'][node]
        base=tuple(elem['scale'])
        kk=keys(desc,history,end)
        if history:elem['extras']['assembledScale']=list(base)
        else:base=tuple(elem['extras']['assembledScale'])
        # The 2026 works scaffold is present at the end of 01, but not in
        # the presentation maquette or in the modelling exercise (00/02).
        if not history:
            if not kk[-1][1]:elem['scale']=[0.,0.,0.]
            if kk[-1][1]!=bool(desc.get('assemblyStep')):raise ValueError(desc)
        elif kk[-1][1]!=bool(desc.get('assemblyStep')) and desc['label']!='工坊 · 南横厅西侧工作架':
            raise ValueError(desc)
        anim['channels'].append(dict(sampler=sampler(kk,base),target=dict(node=node,path='scale')))
        hist.append(kk)
    for marker in markers:
        t=marker['frame']
        marker['objects']=sum(next(state for f,state in reversed(kf)if f<=t)for kf in hist)
    gl.push('animations',anim)
    gl.stats[title]=dict(markers=len(markers),duration=(end-1)/fps,channels=len(nodes),
                         samplers=len(cache),last=markers[-1]['objects'])
def add(gl,scenes,nodes,extras):
    assert len(nodes)==1991
    for history in (True,False):
        clip(gl,scenes[1 if history else 2],nodes,extras,history)
