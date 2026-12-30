#!/usr/bin/env python3
"""Install selected parts of the Cologne Cathedral study. Python 3.10+, standard library.

    python3 tools/download.py --list
    python3 tools/download.py master index
    python3 tools/download.py timeline crane       # illustrated chronology and crane
    python3 tools/download.py all --out my-dom
    python3 tools/download.py all --from-dir my-zips --out my-dom
    python3 tools/download.py all --check --out my-dom

Run from a checkout, or keep the versioned manifest next to this script.
The script never starts Blender, a browser, nor any of the downloaded code.
"""
import argparse, hashlib, json, re, sys, tempfile, time, unicodedata, zipfile
import http.client
from urllib.request import Request, urlopen
from urllib.error import URLError, HTTPError
from pathlib import Path, PurePosixPath, PureWindowsPath

REPO = 'g5n-dev/koelner-dom'
RELEASE = 'v0.8.0'
BASE = f'https://github.com/{REPO}/releases/download/{RELEASE}/'
HERE = Path(__file__).resolve().parent
NAVIGATOR = 'Koelner_Dom_Navigator.zip'  # Blender installs the unopened ZIP
MIB = 1 << 20
BUFSIZE = 4*MIB
def info(*args):
    print(*args, flush=True)

def sha(file):
    h = hashlib.sha256()
    with file.open('rb') as f:
        while part := f.read(BUFSIZE):
            h.update(part)
    return h.hexdigest()

def nfc(s):
    return unicodedata.normalize('NFC', s)

def unique_path(root, name):
    name = nfc(name)
    path = PurePosixPath(name)
    if (not name or name != str(path) or path.is_absolute() or not path.parts
        or PureWindowsPath(name).drive or any(ch in name for ch in '\\:*?"<>|\0')
        or any(part in ('.','..') or part[-1] in '. ' or PureWindowsPath(part).is_reserved()
               for part in path.parts)):
        raise ValueError('Invalid relative path '+repr(name))
    p = root
    for bit in path.parts:
        p = p/bit
        if p.is_symlink() or (hasattr(p,'is_junction') and p.is_junction()):
            raise ValueError(f'Unexpected link: {p}')
    if not p.resolve().is_relative_to(root.resolve()):
        raise ValueError('Outside destination: '+str(p))
    return p

def load(path):
    if not path.is_file():
        raise FileNotFoundError('Place release.json next to download.py, or pass --manifest FILE')
    raw = json.loads(path.read_text('utf-8'))
    if raw['version'] != RELEASE or raw['repo'] != REPO or raw['format'] != 1:
        raise ValueError('This catalog is for another release')
    ids, names, files = set(), set(), set()
    for k,item in raw['items'].items():
        if not re.fullmatch(r'[A-Za-z0-9_-]+',k) or k.lower() in ids or k.lower()=='all':
            raise ValueError(k)
        ids.add(k.lower())
        name = item['asset']
        if not re.fullmatch(r'Koelner_Dom[-.A-Za-z0-9_]+', name) or name.casefold() in names:
            raise ValueError(name)
        names.add(name.casefold())
        if item['bytes']<=0 or not re.fullmatch(r'[a-f0-9]{64}',item['sha256']):
            raise ValueError(name)
        arr = item['files']
        if name==NAVIGATOR and (len(arr)!=1 or arr[0][0]!=NAVIGATOR):
            raise ValueError('Invalid extension package metadata')
        if not arr or ((not name.endswith('.zip') or name==NAVIGATOR) and
                       (len(arr)!=1 or arr[0][1:] != [item['bytes'],item['sha256']])):
            raise ValueError('Invalid asset metadata '+name)
        for p,size,digest in arr:
            normal=nfc(p).casefold()
            if normal in files or size < 0 or not re.fullmatch(r'[a-f0-9]{64}',digest):
                raise ValueError(p)
            files.add(normal)
        for x in item.get('requires',[]):
            if x not in raw['items']:
                raise ValueError(x)
    return raw['items']

def select(items, ask):
    ids = {k.casefold():k for k in items}
    todo = list(items) if 'all' in ask else list(ask)
    seen = set()
    while todo:
        value = todo.pop(0)
        k = ids.get(value.casefold())
        if not k:
            raise ValueError('Unknown package '+value+' (see --list)')
        if k not in seen:
            todo.extend(items[k].get('requires', []))
            seen.add(k)
    return [k for k in items if k in seen]

def ok(p, size, digest):
    return p.is_file() and p.stat().st_size == size and sha(p)==digest

def retrieve(item, cache, readonly=False):
    name, count, wanted = item['asset'], item['bytes'], item['sha256']
    out = unique_path(cache, name)
    if out.is_file():
        if not ok(out,count,wanted): raise ValueError(f'Incorrect size or SHA-256: {out}')
        return out
    if readonly:
        raise FileNotFoundError(out)
    cache.mkdir(exist_ok=True,parents=True)
    tmp = unique_path(cache, name+'.part')
    for run in range(6):
        used = tmp.stat().st_size if tmp.exists() else 0
        if used > count: raise ValueError('Unexpected partial file '+str(tmp))
        try:
            if used < count:
                headers = {'User-Agent':'KoelnerDom-installer/'+RELEASE, 'Accept-Encoding':'identity'}
                if used: headers['Range']='bytes=%d-'%used
                req = Request(BASE+name, headers=headers)
                with urlopen(req,timeout=90) as stream:
                    if stream.status==200:
                        used = 0
                    elif stream.status==206:
                        cr = stream.headers.get('Content-Range','')
                        if not cr.startswith(f'bytes {used}-') or not cr.endswith('/'+str(count)):
                            raise OSError('Unexpected Content-Range')
                    else: raise OSError('Expected a file response')
                    start = used
                    with tmp.open('ab' if used else 'wb') as f:
                        while buf := stream.read(BUFSIZE):
                            used += len(buf)
                            if used > count: raise ValueError(f'Unexpected size for {name}')
                            f.write(buf)
                            if used-start >= 64*MIB:
                                info(f'  {name}   {used*100/count:.1f}%')
                                start=used
            if used != count: raise OSError(f'{used}/{count} bytes')
            if sha(tmp) != wanted:
                raise ValueError(f'SHA-256 mismatch. Inspect or remove {tmp} and retry.')
            if out.exists(): raise FileExistsError(out)
            tmp.replace(out)
            return out
        except (OSError,URLError,http.client.HTTPException) as exc:
            if isinstance(exc,HTTPError) and exc.code in (401,403,404,410): raise
            if run==5: raise
            info('  Retry',run+1,str(exc))
            time.sleep(min(20,2**run))
    raise OSError(name)

def put(stream, path, size, expected):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.dom-',delete=False) as f:
        stage = Path(f.name)
        try:
            h=hashlib.sha256()
            total=0
            while buf:=stream.read(BUFSIZE):
                total += len(buf)
                if total>size: raise ValueError(f'Oversized: {path}')
                h.update(buf)
                f.write(buf)
            f.close()
            if total!=size or h.hexdigest()!=expected:
                raise ValueError(f'Cannot verify {path}')
            if path.exists() or path.is_symlink(): raise FileExistsError(path)
            stage.replace(path)
        finally:
            f.close()
            stage.unlink(missing_ok=True)

def install(src, item, paths):
    if item['asset'].endswith('.zip') and item['asset']!=NAVIGATOR:
        with zipfile.ZipFile(src) as z:
            entries = {nfc(i.filename):i for i in z.infolist()}
            if len(entries)!=len(z.infolist()) or set(entries)!={p for p,s,h in item['files']}:
                raise ValueError('Unexpected ZIP contents')
            for name,path,size,digest in paths:
                ent=entries[name]
                if ent.file_size!=size or ent.is_dir() or (ent.external_attr>>28)==10:
                    raise ValueError('Unexpected ZIP entry '+name)
                with z.open(ent) as stream:
                    put(stream,path,size,digest)
    else:
        if len(paths)!=1: raise ValueError(src)
        with src.open('rb') as stream:
            put(stream,*paths[0][1:])

def run(args):
    items=load(args.manifest)
    listing=args.list or not args.packages
    keys=select(items,args.packages or ['all'])
    if listing:
        info('Kölner Dom',RELEASE,'· compressed sizes / 下载体积')
        for k in keys:
            r=items[k]
            extra = '  + '+','.join(r['requires']) if r.get('requires') else ''
            info(f"{k:11} {r['bytes']/MIB:8.1f} MiB  {r['title']}{extra}")
        info('Select one or more IDs, or use all.  选择一个或多个代号，或用 all 下载全套。')
    size=sum(items[k]['bytes'] for k in keys)
    files=sum(len(items[k]['files']) for k in keys)
    space=sum(s for k in keys for p,s,h in items[k]['files'])
    info(f'{len(keys)} packages  ·  {size/MIB:.1f} MiB compressed  ·  {files} files  ·  {space/MIB:.1f} MiB installed')
    if listing: return
    root=args.out.expanduser().resolve()
    cache=(args.from_dir or root/'.packages').expanduser().resolve()
    keep=args.keep or bool(args.from_dir)
    errors=[]
    for k in keys:
        item=items[k]
        info('·',k,item['title'])
        missing=[]
        for name,count,digest in item['files']:
            target=unique_path(root,name)
            if not target.exists():
                if args.check: errors.append('Missing '+str(target))
                else: missing.append((name,target,count,digest))
            elif not ok(target,count,digest):
                if args.check: errors.append('Changed '+str(target))
                else: raise FileExistsError(f'Keep your edits safe. Choose a fresh folder with --out. Different file: {target}')
        if args.check: continue
        if missing:
            pre=(cache/item['asset']).exists()
            file=retrieve(item,cache,readonly=bool(args.from_dir))
            install(file,item,missing)
            if not keep and not pre: file.unlink()
        info('  OK',len(item['files']))
    if errors:
        for line in errors[:15]: info(line)
        raise ValueError(f'{len(errors)} missing or changed files')
    info('Verified / 已核验',files,'·',root)
    if 'archive' in keys: info('Start / 入口',root/'打开这里.html')

def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('packages',nargs='*',help='ID(s) or all')
    a.add_argument('--list',action='store_true',help='Show sizes without downloading')
    a.add_argument('--out',type=Path,default=Path('downloads'),help='Target directory')
    a.add_argument('--manifest',type=Path,default=HERE/'release.json')
    a.add_argument('--from-dir',type=Path,help='Install from already downloaded release assets')
    a.add_argument('--keep',action='store_true',help='Keep fetched packages in OUT/.packages')
    a.add_argument('--check',action='store_true',help='Verify local files only. No downloads.')
    try:
        run(a.parse_args())
    except (OSError,ValueError,KeyError,http.client.HTTPException,zipfile.BadZipFile) as exc:
        a.exit(1,str(exc)+'\n')

if __name__=='__main__': main()
