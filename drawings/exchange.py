"""Write a DXF in metres and index it by Blender object.
No scene files are needed after project.py and stitch.py have run.
"""
from pathlib import Path
import argparse,csv,math,json,time,os
import ezdxf
from ezdxf import units
from ezdxf.lldxf.const import DXF2010
from stitch import unpack,CLASSES,FAMILY
from project import VIEWS,read
ezdxf.options.write_fixed_meta_data_for_testing=True
# Styles follow line class and architecture layer. No embedded raster geometry.
PENS=[(7,0),(30,30),(7,13),(8,9),(9,5)]
def ident(meta,i):
    return f"{meta['key']}_P{i+1:04}"
def layer(g,style):
    return f'KD_{g:02}_{CLASSES[style]}'
def rows(meta):
    scale=meta['units']
    for item in meta['parts']:
        ix,g,name,group,mesh,order,source,types=item
        x1=y1=math.inf;x2=y2=-math.inf;paths=0;num=0
        for cls,plist in types:
            for p in plist:
                paths+=1
                num+=len(p)//2-1
                xx=p[::2];yy=p[1::2]
                x1=min(x1,min(xx));x2=max(x2,max(xx))
                y1=min(y1,min(yy));y2=max(y2,max(yy))
        yield [meta['key'],ident(meta,ix),name,group,FAMILY[g],f"{meta['scene']:02}",source,mesh,
                 paths,num,x1/scale,y1/scale,x2/scale,y2/scale]

def geometry(meta,dest,parts):
    doc=ezdxf.new(DXF2010,units=units.M)
    doc.units=units.M
    doc.header['$LUNITS']=2
    doc.header['$LUPREC']=4
    doc.header['$MEASUREMENT']=1
    doc.header['$LWDISPLAY']=0
    doc.header['$PROJECTNAME']='Koelner Dom | '+meta['key']+' | Blender study'
    doc.appids.add('KD_STUDY')
    model=doc.modelspace()
    x0,y0,x1,y1=meta['bounds']
    model.dxf.extmin=(x0,y0,0)
    model.dxf.extmax=(x1,y1,0)
    doc.header['$LIMMIN']=(x0,y0)
    doc.header['$LIMMAX']=(x1,y1)
    doc.set_modelspace_vport(height=max(y1-y0,(x1-x0)*.78)*1.07,center=((x0+x1)/2,(y0+y1)/2))
    written=set()
    scale=meta['units']
    for item,stats in zip(meta['parts'],parts):
        ix,g,name,group,mesh,order,source,types=item
        code=ident(meta,ix)
        assert code==stats[1]and name==stats[2]
        centre=(round((stats[-4]+stats[-2])/2,4),round((stats[-3]+stats[-1])/2,4),0)
        block=doc.blocks.new(name=code,base_point=centre)
        block.block.dxf.description=name
        ref=model.add_blockref(code,centre)
        ref.set_xdata('KD_STUDY',[(1000,name),(1000,group),(1000,f"Scene {meta['scene']:02}"),(1071,order),(1071,mesh)])
        for cls,plist in types:
            lid=layer(g,cls)
            if lid not in written:
                color,lw=PENS[cls]
                doc.layers.add(lid,color=color,lineweight=lw)
                written.add(lid)
            attribs={'layer':lid}
            for vals in plist:
                if len(vals)==4:
                    block.add_line((vals[0]/scale,vals[1]/scale),(vals[2]/scale,vals[3]/scale),dxfattribs=attribs)
                else:
                    closed=vals[:2]==vals[-2:] and len(vals)>=8
                    last=len(vals)-(2 if closed else 0)
                    block.add_lwpolyline([(vals[j]/scale,vals[j+1]/scale) for j in range(0,last,2)],
                                        format='xy',close=closed,dxfattribs=attribs)
    tmp=dest.with_suffix('.tmp')
    doc.saveas(tmp,fmt='asc')
    tmp.replace(dest)
    return len(written)
def validate(meta,dest):
    doc=ezdxf.readfile(dest)
    audit=doc.audit()
    if audit.has_errors or audit.has_fixes:
        for issue in [*audit.errors,*audit.fixes][:4]:print(issue.message,flush=True)
        raise ValueError('DXF audit '+dest.name)
    if doc.units!=units.M:raise ValueError('Wrong unit')
    refs=list(doc.modelspace())
    assert len(refs)==len(meta['parts'])
    count=[0]*len(CLASSES)
    verified=0
    for ref,item in zip(refs,meta['parts']):
        i,g,name,group,mesh,order,source,types=item
        assert ref.dxftype()=='INSERT' and ref.dxf.name==ident(meta,i)
        values=[d.value for d in ref.get_xdata('KD_STUDY')]
        assert values==[name,group,f"Scene {meta['scene']:02}",order,mesh]
        block=doc.blocks[ref.dxf.name]
        assert tuple(ref.dxf.insert)==tuple(block.block.dxf.base_point)
        entities=iter(block)
        for cls,plist in types:
            for shape in plist:
                entity=next(entities)
                assert entity.dxf.layer==layer(g,cls)
                if entity.dxftype()=='LINE':
                    pts=[entity.dxf.start,entity.dxf.end]
                else:
                    assert entity.dxftype()=='LWPOLYLINE'
                    pts=entity.get_points('xy')
                    if entity.closed:pts.append(pts[0])
                count[cls]+=len(pts)-1
                assert [round(x*meta['units'])for p in pts for x in (p[0],p[1])]==shape,(name,cls)
                verified+=1
        assert next(entities,None)is None
    assert count==meta['counts']and verified==meta['paths']
    print('Audited',meta['key'],len(refs),'blocks',verified,'paths',sum(count),'segments',flush=True)
def run(args,k):
    start=time.monotonic()
    src=args.input/(k+'.bin')
    if args.available and not src.is_file():return
    meta=unpack(src)
    dest=args.out/(k+'.dxf')
    if args.check:
        validate(meta,dest);return
    if not args.force and dest.is_file() and dest.stat().st_mtime>=max(src.stat().st_mtime,Path(__file__).stat().st_mtime):return
    parts=list(rows(meta))
    count=geometry(meta,dest,parts)
    print('DXF',k,len(parts),'blocks',count,'layers',dest.stat().st_size,'bytes',round(time.monotonic()-start,2),'seconds',flush=True)

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--input',type=Path,required=True)
    cli.add_argument('--out',type=Path,required=True)
    cli.add_argument('--available',action='store_true')
    cli.add_argument('--force',action='store_true')
    cli.add_argument('--check',action='store_true',help='Read back and audit every saved coordinate')
    cli.add_argument('--catalogue',type=Path,help='Only write the full 24-sheet cross-reference CSV')
    cli.add_argument('keys',nargs='*')
    args=cli.parse_args()
    if not __debug__:raise RuntimeError('Keep assertions on')
    args.out.mkdir(parents=True,exist_ok=True)
    if args.catalogue:
        with args.catalogue.open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f)
            w.writerow(['图号','DXF块名','Blender物体','工程图层','构造分组','场景','原型名称（如有）','网格序列号','折线与单线数','总线段数','投影左界m','投影下界m','投影右界m','投影上界m'])
            for k in VIEWS:w.writerows(rows(unpack(args.input/(k+'.bin'))))
        return
    for k in args.keys or VIEWS:run(args,k)
if __name__=='__main__':main()
