#!/usr/bin/env python3
"""Re-typeset the handbook and A2 plate atlas. This is independent of Blender.

    python3 press/make.py --library downloads --out build/press
    python3 press/make.py --library downloads --out build/plates --book atlas
    python3 press/make.py --library downloads --out build/layout --extract
    python3 press/make.py --out build/layout --reuse

Uses the release PDFs only as containers of the original photographic assets.
Body text, vector elements, navigation, scales, page grids, notes, references
and typographic decisions all come from the files in this directory.
"""
import argparse,hashlib,re,sys,subprocess
from pathlib import Path
from edition import HOME,meta
import pymupdf as pdf

books={'atlas':('科隆大教堂_建筑图集_A2.pdf','Koelner_Dom_Atlas.pdf','atbuild.py','plateQA.py','plates.pdf'),
       'handbook':('科隆大教堂_营建史与建模手册.pdf','Koelner_Dom_Handbook.pdf','bookbuild.py','bookqa.py','dombook.pdf')}
def locate(lib,what):
    for option in books[what][:2]:
        p=lib/option
        if p.is_file():return p
    raise FileNotFoundError('Missing '+books[what][1]+' in '+str(lib))
def extract(file,names,dest):
    seen=set()
    with pdf.open(file)as doc:
        ids=sorted({r[0]for p in doc for r in p.get_images()})
        for ref in ids:
            img=doc.extract_image(ref)
            if not img or img['ext']!='jpeg':continue
            raw=img['image']
            key=hashlib.sha256(raw).hexdigest()
            if not key in names:continue
            for name in names[key]:
                if name in seen:continue
                if not re.fullmatch(r'(pdfimg|bookimg|buildpic|platepic)/[a-zA-Z0-9._-]+\.jpg',name):
                    raise ValueError(name)
                target=dest/name
                if target.is_symlink() or target.parent.is_symlink():raise ValueError(name)
                target.parent.mkdir(parents=True,exist_ok=True)
                if target.is_file():
                    if target.read_bytes()!=raw:raise FileExistsError('Choose a new folder or --reuse to keep edits: '+name)
                else:
                    with target.open('xb')as f:f.write(raw)
                seen.add(name)
    wanted={name for paths in names.values()for name in paths}
    if seen!=wanted:
        raise ValueError(f'{file.name} is missing {len(wanted-seen)} original image assets')
    print('Extracted',len(seen),'image files from',file.name,flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--library',type=Path,default=Path('downloads'))
    p.add_argument('--out',type=Path,default=Path('build/press'))
    p.add_argument('--book',choices=['both',*books],default='both')
    m=p.add_mutually_exclusive_group()
    m.add_argument('--extract',action='store_true',help='Only recover image assets')
    m.add_argument('--reuse',action='store_true',help='Reuse the extracted image folders, including edits')
    p.add_argument('--check-master',action='store_true',help='Compare the result to the released PDF')
    p.add_argument('--skip-qa',action='store_true',help='Do not run pagination checks on a changed layout')
    a=p.parse_args()
    if not __debug__:raise RuntimeError('Enable Python assertions')
    lib=a.library.expanduser().resolve()
    out=a.out.expanduser().resolve()
    if out==lib or out==HOME:raise ValueError('Choose a separate --out folder')
    (out/'temp').mkdir(parents=True,exist_ok=True)
    db=meta('photos')
    selected=list(books)if a.book=='both'else[a.book]
    def run(script,*params):
        subprocess.run([sys.executable,'-X','utf8',str(HOME/script),*params],cwd=out,check=True)
    for k in selected:
        title,_,compose,qa,dest=books[k]
        if not a.reuse:extract(locate(lib,k),db[title],out)
        if a.extract:continue
        run(compose)
        old=out/'temp'/dest
        if not a.skip_qa:run(qa,str(old))
        if a.check_master:run('compare.py',str(locate(lib,k)),str(old),'--out',str(out/'temp'/(k+'-diff.json')))
        new=out/title
        old.replace(new)
        companion=old.with_suffix('.pdf.json')
        if companion.exists():companion.replace(out/(title+'.json'))
        print('Composed',title,new.stat().st_size,'bytes',flush=True)
if __name__=='__main__':main()
