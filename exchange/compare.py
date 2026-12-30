"""Compare GLB node transforms against the live states of the source Blender file.

Open Koelner_Dom_Master.blend or the corresponding base file in background mode.
The 48 dates, 26 assembly markers, and intermediate transition states are distinct
from the film's shot boundaries. Use --transitions to check each visibility change.
"""
from pathlib import Path
import bpy
import argparse,json,sys,time
import numpy as np
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P))
from verify import Read,rows,rotmat

def compare(g,j,scene,registry,sweep):
    anim=g.g['animations'][j]
    assert anim['extras']['blenderScene']==scene.name
    bpy.context.window.scene=scene
    keys={int(m.frame)for m in scene.timeline_markers}
    frames=keys|{1,scene.frame_end}
    rec=[]
    for c in anim['channels']:
        assert c['target']['path']=='scale'
        node=g.nodes[c['target']['node']]
        parts=registry[node['extras']['id']-1]
        name=parts[(0,5)[j]]
        ob=scene.objects[name] if name else None
        fr,v,method=g.samples(anim,c)
        if sweep:frames.update(map(int,fr))
        sc=node['extras']['assembledScale']
        b=np.array([[1,0,0],[0,0,1],[0,-1,0]],dtype='f8')
        A=b.T@(rotmat(np.array([node['rotation']]))[0]*np.asarray(sc)[None,:])@b
        tr=b.T@np.asarray(node['translation'])
        M=np.column_stack([A,tr])
        rec.append((ob,fr,(v!=0).any(axis=1),M))
    assert len(rec)==1991
    sequence=sorted(frames)
    state=np.array([v[np.searchsorted(fr,sequence,side='right')-1]for ob,fr,v,mat in rec]).T
    checked=0;error=0.;done=set();visible=[]
    for i,t in enumerate(sequence):
        scene.frame_set(t)
        bpy.context.view_layer.update()
        count=0
        for k,(ob,fr,v,M) in enumerate(rec):
            live=ob is not None and not ob.hide_render
            if bool(state[i,k])!=live:
                raise ValueError(f'{scene.name} {t} {ob} unexpected state')
            if live:
                count+=1
                if k not in done or t in keys:
                    mat=np.array(ob.matrix_world)[:3]
                    gap=float(abs(mat-M).max())
                    if gap>.0001:raise ValueError(f'{ob.name} at {t}, {gap}')
                    error=max(error,gap);checked+=1;done.add(k)
        if t in keys:visible.append([t,count])
        if (i+1)%50==0:print('CHECK',j,i+1,len(sequence),flush=True)
    return dict(name=scene.name,dates=visible,checkedFrames=len(sequence),visibilityChecks=state.size,
                checks=checked,uniqueVisibleObjects=len(done),maxMatrixError=error)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('file',type=Path)
    ap.add_argument('--transitions',action='store_true')
    ap.add_argument('--out',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert __debug__ and bpy.app.background
    if a.out.suffix!='.json' or a.out.exists():raise FileExistsError(a.out)
    g=Read(a.file)
    registry=rows(g.meta['index'])
    sc=sorted(bpy.data.scenes,key=lambda s:s.name)
    reports=[compare(g,j,sc[j+1],registry,a.transitions) for j in range(2)]
    print([(r['name'],r['checkedFrames'],r['checks'],r['maxMatrixError'])for r in reports],flush=True)
    a.out.write_text(json.dumps(reports,indent=1,ensure_ascii=False)+'\n',encoding='utf8')
if __name__=='__main__':main()
