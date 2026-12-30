#!/usr/bin/env python3
"""Recreate the four portable models, optionally with independent checks.

Python 3.10+, NumPy, Blender 5.2, Node 22, FFmpeg, jpegtran. Run npm ci in exchange/
before building. No network access is used by this script. The input .blend
files are never saved. Use a new output folder for each run.
"""
from pathlib import Path
import argparse,os,shlex,subprocess,sys,time,shutil

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import NAMES,find

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--models',type=Path,default=Path('build/models'))
    ap.add_argument('--out',type=Path,default=Path('build/exchange'))
    ap.add_argument('--blender',default=os.getenv('BLENDER'))
    ap.add_argument('--threads',type=int,default=4)
    ap.add_argument('--registration',type=Path,help='picking.json folder. Also builds both CSV indexes')
    ap.add_argument('--crane-data',type=Path,help='Check crane transforms against scene.bin and data.json')
    ap.add_argument('--master-tiles',type=Path,help='Reuse a previous directory of master swatches with tiles.json')
    ap.add_argument('--crane-tiles',type=Path,help='Reuse a previous directory of crane swatches with tiles.json')
    ap.add_argument('--validate',action='store_true',help='Khronos validator and additional Blender evaluation')
    a=ap.parse_args()
    if a.threads<=0:ap.error('--threads must be positive')
    exe=find(a.blender)
    nodes=('node','ffmpeg','jpegtran')
    for cmd in nodes:
        if not shutil.which(cmd):raise FileNotFoundError(cmd+' is required on PATH')
    for module in (['meshoptimizer','gltf-validator']if a.validate else['meshoptimizer']):
        if not (HERE/'node_modules'/module).is_dir():ap.error('Run npm ci --ignore-scripts in exchange/')
    import numpy
    src=a.models.resolve()
    dst=a.out.resolve()
    for p in [src/NAMES['master'],src/NAMES['crane']]+([a.registration/'picking.json']if a.registration else[])+(
        [a.crane_data/s for s in ['scene.bin','data.json']] if a.crane_data else[]):
        if not p.is_file():raise FileNotFoundError(p)
    reports=dst/'reports'
    glb=dst/'models'
    dst.mkdir(parents=True,exist_ok=False)
    glb.mkdir()
    reports.mkdir()
    start=time.monotonic()
    def run(*args):
        cmd=list(map(str,args))
        print(f'{time.monotonic()-start:7.1f}s',shlex.join(cmd),flush=True)
        subprocess.run(cmd,check=True)
    def blender(project,program,*args):
        run(exe,'-b','--factory-startup','--disable-autoexec',src/NAMES[project],'-t',a.threads,
            '--python-exit-code','1','-P',HERE/program,'--',*args)
    def node(script,*args):
        run('node','--max-old-space-size=8192',HERE/script,*args)
    def verify(name):
        inputs=['--web-data',a.crane_data]if a.crane_data and name.startswith('Kran')else[]
        run(sys.executable,HERE/'verify.py',glb/(name+'.glb'),'--report',reports/(name+'.checks.json'),*inputs)
        if a.validate:
            node('validate.cjs',glb/(name+'.glb'),reports/(name+'.validator.json'))
    for target,items in [('crane',[('Kran',['--crane']),('Kran_Open',['--crane','--cutaway'])]),('master',[('Dom',['--clips'])])]:
        cached=a.crane_tiles if target=='crane'else a.master_tiles
        if cached:
            tiles=cached.resolve()
            if not (tiles/'tiles.json').is_file():raise FileNotFoundError(tiles/'tiles.json')
        else:
            tiles=dst/('tiles-'+target)
            blender(target,'surfaces.py','--out',tiles,'--threads',a.threads)
        for name,options in items:
            blender(target,'export.py','--out',glb/(name+'.glb'),'--report',reports/(name+'.json'),
                '--tiles',tiles,*options)
            verify(name)
    node('lite.cjs',glb/'Dom.glb',glb/'Dom_Study.glb')
    verify('Dom_Study')
    if a.registration:run(sys.executable,HERE/'index.py',glb,a.registration.resolve())
    shutil.copyfile(HERE/'README.txt',glb/'README.txt')
    if a.validate:
        blender('master','compare.py',glb/'Dom.glb','--transitions','--out',reports/'Dom.blender.json')
    print(f'{time.monotonic()-start:7.1f}s',glb,'complete',flush=True)
if __name__=='__main__':main()
