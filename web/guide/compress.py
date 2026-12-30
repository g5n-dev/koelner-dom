from pathlib import Path as P
import json,struct,gzip,sys,time
g=json.load(open('geo/base.json'))
for q in sys.argv[1:]:
    if q not in ('d','q','f'):raise ValueError(q)
    stat={};out=[]
    for i in range(len(g['meshes'])):
        f=P('interact/bin/'+q+('%04d'%i)+'.dat')
        if not f.is_file():raise FileNotFoundError(f)
        data=f.read_bytes()
        idx,nv,nt,lanes,bs=struct.unpack_from('<5I',data,0)
        assert idx==i and 20+lanes*nv*2+bs==len(data)
        out.append(data);stat[i]=(nv,nt)
    raw=b''.join(out)
    j=0
    for i in [1,0,3,4,6,12,13]:
        obs=g['scenes'][str(i)]
        nt=sum(stat.get(o['i'],[0,0])[1] for o in obs)
        print(q,i,len(obs),nt,round(nt/sum(g['meshes'][o['i']]['nt'] for o in obs)*100,2),flush=True)
    buf=gzip.compress(raw,compresslevel=6,mtime=0)
    P(f'interact/{q}.gz').write_bytes(buf);P(f'interact/{q}.json').write_text(json.dumps(stat))
    print('Total bytes / packed / empty meshes',len(raw),len(buf),sum(v[1]==0 for v in stat.values()),flush=True)
