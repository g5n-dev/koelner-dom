"""Run after export.py to build all three detail levels. Requires a C++17 compiler."""
from pathlib import Path
import argparse,json,os,subprocess,sys
P=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument('directory',type=Path,help='Directory containing geo/ created by export.py')
cli.add_argument('--cc',default=os.environ.get('CXX','c++'))
o=cli.parse_args()
here=o.directory.resolve()
meta=json.loads((here/'geo'/'base.json').read_text(encoding='utf8'))
(here/'interact'/'bin').mkdir(exist_ok=True,parents=True)
program=here/('pack.exe'if os.name=='nt'else'pack')
def call(*args):subprocess.run(args,check=True,cwd=here)
call(o.cc,'-O3','-std=c++17',P/'pack.cpp','-o',program)
for level,cell in (('f','0'),('q','0.244'),('d','0.61')):
    call(program,level,cell,str(len(meta['meshes'])))
    call(sys.executable,P/'compress.py',level)
