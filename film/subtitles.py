#!/usr/bin/env python3
"""Compile the translated dialogue-free reading tracks for both films. No external packages."""
import csv
import re
import sys
import json
import argparse
from pathlib import Path
from frame import Reels, FPS, key
P=Path(__file__).resolve().parent
def translated():
    with (P/'translations.psv').open('r',encoding='utf-8',newline='')as f:
        arr=list(csv.DictReader(f,delimiter='|'))
    assert len(arr)==83
    assert [a['id']for a in arr]==[key(r,i+1)for r,n in [('H',55),('A',28)]for i in range(n)]
    assert all(s and '-->'not in s for a in arr for s in a.values())
    return {a['id']:{l:[a[l+'_'+v]for v in ('time','title','text')]for l in ('en','de')}for a in arr}
def linebreak(s,locale):
    """Balance two lines, preferring a sentence or clause break."""
    limit=46 if locale=='de'else 43
    if len(s)<=limit:return s
    def rank(x):
        a,b=s[:x],s[x+1:]
        cost=max(len(a),len(b))-len(s)/2
        cost+=max(0,max(len(a),len(b))-limit)*3
        if a.endswith(('.',',','?','!')):cost-=5
        if re.search(r'\b(a|of|the|with|on|from|to|in|at|die|den|das|dem|der|des|am|im|vom|zum|mit|von|für|und|an|auf|zu|eine|ein|einem|einer)$',a.lower()):cost+=8
        if re.search(r'[0-9]$',a) and re.match(r'^(m|Metern?|metres|m|Stunden|Jahre|tonnes|Prozent)\b',b):cost+=14
        if re.search(r'[0-9]+\.$',a) and re.match(r'^(Jahrhundert|Dezember|Juli)',b):cost+=12
        return cost
    pos=min([i for i,x in enumerate(s)if x==' '],key=rank)
    return s[:pos]+'\n'+s[pos+1:]
def stamp(n,sep):
    ms=(n*1000+FPS//2)//FPS
    return '%02d:%02d:%02d%s%03d'%(ms//3600000,ms//60000%60,ms//1000%60,sep,ms%1000)
def export(folder,ext=('vtt','srt'),force=False):
    T=translated()
    D=Reels()
    folder.mkdir(parents=True,exist_ok=True)
    for r,qs in D.shots.items():
        fname='History' if r=='H' else 'Assembly'
        for lang in ['en','de']:
            for fmt in ext:
                target=folder/f'{fname}.{lang}.{fmt}'
                if target.exists() and not force:raise FileExistsError(target)
                lines=['WEBVTT',''] if fmt=='vtt' else []
                prev=0
                sep='.'if fmt=='vtt'else','
                for q in qs:
                    k=key(r,q['n'])
                    dt,title,body=T[k][lang]
                    assert prev==q['start']
                    start=stamp(q['start'],sep)
                    end=stamp(q['end'],sep)
                    wording=linebreak(body,lang)
                    assert wording.replace('\n',' ')==body
                    lines.extend([str(q['n']),start+' --> '+end,wording,''])
                    prev=q['end']
                text='\n'.join(lines)+'\n'
                assert text.count(' --> ')==len(qs)
                target.write_text(text,encoding='utf-8-sig'if fmt=='srt'else'utf-8')
                print(target.name,len(qs),'cues',prev,'frames')
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--out',required=True,type=Path)
    cli.add_argument('--srt-only',action='store_true')
    cli.add_argument('--force',action='store_true')
    a=cli.parse_args()
    export(a.out,('srt',)if a.srt_only else ('vtt','srt'),a.force)

