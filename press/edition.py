"""Shared paths for the two Chinese print editions. Generated images live in the build directory."""
from pathlib import Path
import csv,json
HOME=Path(__file__).resolve().parent
ROOT=HOME.parent
DATA=HOME/'data'
BLENDER=ROOT/'blender'/'Koelner_Dom.py'
REGISTRY=ROOT/'index'/'构件索引.csv'
SHOTS=ROOT/'film'/'shots.json'
def meta(name):
    return json.loads((DATA/(name+'.json')).read_text(encoding='utf8'))
def assemble():
    with REGISTRY.open(encoding='utf-8-sig',newline='')as f:
        rows=csv.reader(f)
        next(rows)
        for r in rows:
            if r[6]:yield dict(phase=int(r[6]),step=r[7],present=int(r[8]),faces=int(r[13]))
def font_file(name):
    if name=='mono':return ROOT/'drawings'/'mono.ttf'
    file=name+'.ttf'
    path=HOME/'fonts'/file
    return path if path.is_file()else ROOT/'film'/'artwork'/'fonts'/file
