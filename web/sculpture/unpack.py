#!/usr/bin/env python3
"""Recover the 140 WebP files and 15 renderer packets from a stand-alone choir reader.
Does not execute any of the HTML or Javascript.
"""
import argparse
import base64
import json
from pathlib import Path
import re

def extract(source,dest):
    html=source.read_text(encoding='utf-8')
    records=html.split('<script id="records" type="application/json">',1)[1].split('</script>',1)[0]
    meta=json.loads(records)
    if meta.get('web'):
        raise ValueError('Use the self-contained HTML from Koelner_Dom_Choir.zip')
    geo=meta['geom']
    known={'damask'}|{f'f{i:02}' for i in range(14)}
    art={d[k] for d in meta['items'] for k in ('thumb','detail')}
    art.update(row['code'] for d in meta['items'] for k in ('gallery','in_place') for row in d[k])
    art.update(item['code'] for item in meta['workshop'])
    if set(geo)!=known or len(art)!=140 or not art.isdisjoint(known):
        raise ValueError('Expected 14 figures, a textile mask, 112 views and 28 thumbnails')
    anchor='<script type="application/octet-stream" id="asset-'
    pieces=html.split(anchor)[1:]
    if len(pieces)!=155:raise ValueError('Missing packets')
    if dest.exists() and any(dest.iterdir()):raise FileExistsError('Use a fresh output directory')
    for d in ('geo','art'):(dest/d).mkdir(parents=True,exist_ok=True)
    seen=set()
    for piece in pieces:
        name,tail=piece.split('">',1)
        if not re.fullmatch(r'[a-z0-9_]{2,16}',name) or name in seen or name not in art|known:
            raise ValueError('Unexpected or duplicate asset name')
        seen.add(name)
        encoded=tail.split('</script>',1)[0]
        raw=base64.b64decode(encoded,validate=True)
        if name in geo:
            code=json.dumps([name,geo[name],encoded],ensure_ascii=False,separators=(',',':'),allow_nan=False)[1:-1]
            (dest/'geo'/(name+'.js')).write_bytes(('window.ChorDaten('+code+');\n').encode())
        else:
            if raw[:4]!=b'RIFF' or raw[8:12]!=b'WEBP' or int.from_bytes(raw[4:8],'little')+8!=len(raw):
                raise ValueError('Invalid WebP '+name)
            (dest/'art'/(name+'.webp')).write_bytes(raw)
    print('Recovered',len(art),'WebPs and',len(geo),'packets.')

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('html',type=Path)
    cli.add_argument('--out',type=Path,required=True)
    a=cli.parse_args()
    extract(a.html,a.out)

