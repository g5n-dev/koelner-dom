"""Read back a drawing library. Compare every SVG subpath and optional DXF entity with the viewer.

Requires ezdxf. Inputs are the trusted drawing files distributed with this project.
The wrapper scripts for the browser are read as base64. Nothing is executed.
"""
from pathlib import Path
import argparse,base64,csv,json,math,re,zlib
import xml.etree.ElementTree as ET
from exchange import rows,ident,validate
from project import VIEWS

SVG='{http://www.w3.org/2000/svg}'
def unpack_view(path,key):
    data=(path/'线稿数据'/(key+'.js')).read_bytes()
    start=f'window.KDLines("{key}","'.encode('ascii')
    if not data.startswith(start) or not data.endswith(b'");\n'):raise ValueError(key)
    raw=base64.b64decode(data[len(start):-4],validate=True)
    model=json.loads(zlib.decompress(raw))
    assert model['key']==key and model['units']==10000
    return model

def decode(group):
    for element in group.findall(SVG+'path'):
        kind=element.attrib['class']
        string=element.attrib['d']
        assert string.startswith('M')
        for item in string.split('M')[1:]:
            closed=item.endswith('Z')
            coords=list(map(int,item.rstrip('Z').split()))
            if closed:coords.extend(coords[:2])
            assert len(coords)>=4 and not len(coords)%2
            yield kind,coords

def check(path,m):
    key=m['key']
    root=ET.parse(path/'SVG'/(key+'.svg')).getroot()
    assert sorted([root.attrib['width'],root.attrib['height']])==['594mm','841mm']
    assert not root.findall('.//'+SVG+'image')
    model,=root.findall(f'{SVG}g[@id="projection"]')
    scale=re.search(r'scale\((.+?) (.+?)\)',model.attrib['transform'])
    x,y=map(float,scale.groups())
    assert math.isclose(x,1000/m['denom']/m['units'])and x==-y
    paths=0;counts=[0]*5
    for item,group in zip(m['parts'],model.findall(SVG+'g'),strict=True):
        ix,g,name,_,mesh,order,_,types=item
        label=ident(m,ix)
        assert label==group.attrib['id'] and group.attrib['class']==f'part g{g:02}'
        assert str(mesh)==group.attrib['data-mesh'] and str(order)==group.attrib['data-order']
        assert name in group.find(SVG+'title').text
        it=decode(group)
        for kind,sources in types:
            for src in sources:
                tag,coords=next(it)
                assert tag==m['classes'][kind]and src==coords,(label,kind)
                paths+=1
                counts[kind]+=len(src)//2-1
        assert next(it,None)is None
    assert paths==m['paths']and counts==m['counts']
    return dict(id=key,scale=m['denom'],blocks=len(m['parts']),paths=paths,segments=sum(counts),
                byClass=dict(zip(m['classes'][1:],counts[1:])))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--library',type=Path,default=Path('downloads'))
    p.add_argument('--dxf',action='store_true')
    p.add_argument('--out',type=Path)
    p.add_argument('keys',nargs='*')
    a=p.parse_args()
    if not __debug__:raise RuntimeError('Keep assertions enabled')
    root=a.library/'矢量图纸'
    with (root/'图纸与构件.csv').open(encoding='utf-8-sig',newline='')as f:table=list(csv.reader(f))[1:]
    result=[]
    for k in a.keys or VIEWS:
        m=unpack_view(root,k)
        sheet=check(root,m)
        data=[row for row in table if row[0]==k]
        assert data==[list(map(str,row))for row in rows(m)],k
        if a.dxf:validate(m,root/'DXF'/(k+'.dxf'))
        result.append(sheet)
        print(k,'OK',sheet['blocks'],'blocks',sheet['paths'],'paths',sheet['segments'],'segments',flush=True)
        del m
    totals={key:sum(r[key]for r in result)for key in ('blocks','paths','segments')}
    if not a.keys:assert totals['blocks']==len(table)
    print(totals)
    if a.out:
        with a.out.open('x',encoding='utf8')as f:
            json.dump(dict(svg=True,csv=True,viewer=True,dxf=a.dxf,totals=totals,sheets=result),f,indent=1)
            f.write('\n')
if __name__=='__main__':main()
