#!/usr/bin/env python3
"""Build the models from the source tree. Only Python 3.10+ and Blender are needed.

    python3 build.py
    python3 build.py --model base --out build/my-study
    python3 build.py --model master --base downloads/Koelner_Dom.blend
    python3 build.py --model crane --threads 6
    python3 build.py --verify-only --out downloads
    python3 build.py --blender /path/to/blender --out build/models

Default: build all three original scenes and run their integrity checks. This
does not render the movies. Use a new destination for each build. Commands are
printed before execution so any step can also be run independently.
"""
import argparse,os,shlex,shutil,subprocess,sys,time,tempfile
from pathlib import Path

HERE=Path(__file__).resolve().parent
NAMES={'base':'Koelner_Dom.blend','master':'Koelner_Dom_Master.blend','crane':'Koelner_Dom_Kran.blend'}
def find(exe):
    if exe:
        path=Path(exe).expanduser()
        if path.is_file():return str(path.resolve())
        if found:=shutil.which(exe):return found
        raise FileNotFoundError(exe)
    if found:=shutil.which('blender'):return found
    mac=Path('/Applications/Blender.app/Contents/MacOS/Blender')
    if mac.is_file():return str(mac)
    windows=Path(os.getenv('PROGRAMFILES','C:/Program Files'))/'Blender Foundation'
    paths=sorted(windows.glob('Blender 5.2*/blender.exe'))
    if paths:return str(paths[-1])
    raise FileNotFoundError('Set BLENDER or pass --blender with an executable path')
def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--blender',default=os.getenv('BLENDER'))
    ap.add_argument('--out',type=Path,default=Path('build/models'))
    ap.add_argument('--report',type=Path,help='New folder for generated JSON reports')
    ap.add_argument('--threads',type=int,default=0,help='0 uses Blender defaults')
    ap.add_argument('--model',choices=(*NAMES,'all'),default='all')
    ap.add_argument('--base',type=Path,help='Reuse a base model with --model master')
    ap.add_argument('--verify-only',action='store_true',help='Read existing models without writing a .blend')
    ap.add_argument('--no-check',action='store_true',help='Skip the release-specific checks, e.g. on an edited project')
    opt=ap.parse_args()
    if opt.verify_only and opt.no_check:ap.error('Choose a build or a check')
    if opt.threads<0:ap.error('--threads must be non-negative')
    if opt.base and (opt.model!='master'or opt.verify_only):ap.error('Use --base with --model master when building')
    exe=find(opt.blender)
    out=opt.out.expanduser().resolve()
    keys=list(NAMES)if opt.model=='all'else[opt.model]
    if opt.model=='master'and not opt.base and not opt.verify_only:keys.insert(0,'base')
    outputs={k:out/NAMES[k]for k in keys}
    base=opt.base.expanduser().resolve()if opt.base else out/NAMES['base']
    if opt.base and (not base.is_file() or base.suffix!='.blend'):raise FileNotFoundError(base)
    if not opt.verify_only:out.mkdir(parents=True,exist_ok=True)
    for dest in outputs.values():
        if opt.verify_only:
            if not dest.is_file():raise FileNotFoundError(dest)
        elif dest.exists():raise FileExistsError(f'{dest} already exists, use a new --out folder')
    reports=opt.report.expanduser().resolve()if opt.report else None
    if reports:reports.mkdir(parents=True,exist_ok=False)
    start=time.monotonic()
    def log(*v):print(f'{time.monotonic()-start:7.1f}s',*v,flush=True)
    def run(script,*args,project=None):
        cmd=[exe,'-b','--factory-startup','--disable-autoexec']
        if project:cmd.append(str(project))
        if opt.threads:cmd.extend(['-t',str(opt.threads)])
        cmd.extend(['--python-exit-code','1','-P',str(HERE/script)])
        if args:cmd.extend(['--',*map(str,args)])
        log(shlex.join(cmd))
        subprocess.run(cmd,check=True)
    for key,dest in outputs.items():
        log(key.upper(),dest.name)
        with tempfile.TemporaryDirectory(dir=out if not opt.verify_only else None,prefix='dom-')as wd:
            work=Path(wd)
            logs=reports or work
            if not opt.verify_only:
                raw=work/'original.blend'
                stats=['--out',raw,'--stats',logs/(key+'-data.json')]
                if key=='base':run('blender/Koelner_Dom.py',*stats)
                if key=='master':run('blender/Chorfiguren.py','--base',base,*stats)
                if key=='crane':run('crane/build.py',*stats)
                project=work/dest.name
                run('blender/release_copy.py',project,project=raw)
            else:project=dest
            if not opt.no_check:
                report=logs/(key+'-check.json')
                if key=='crane':
                    run('crane/verify.py','--out',report,'--stride',1,project=project)
                else:
                    run('blender/verify_project.py','--report',report,project=project)
            if not opt.verify_only:
                if dest.exists():raise FileExistsError(dest)
                project.replace(dest)
            log('OK',dest.name,dest.stat().st_size,'bytes')
    log('Complete',len(outputs),'files')
if __name__=='__main__':
    try:main()
    except (OSError,subprocess.CalledProcessError)as e:raise SystemExit(str(e)) from e
