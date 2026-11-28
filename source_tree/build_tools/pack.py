"""Stream an offline bundle into release-sized volumes, with per-file and volume SHA256."""
import hashlib,json,shutil,sys,tempfile
from pathlib import Path,PurePosixPath
BLOCK=1024*1024
LIMIT=1500*1024*1024

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(BLOCK),b''): h.update(b)
    return h.hexdigest()

def safe(root,name):
    p=PurePosixPath(name)
    if p.is_absolute() or not p.parts or any(x in ('..','.') or ':' in x or '\\' in x for x in p.parts): raise ValueError('Unsafe path: '+name)
    target=root.joinpath(*p.parts)
    if not target.resolve().is_relative_to(root.resolve()): raise ValueError('Unsafe path: '+name)
    return target

def pack(source,out,limit=LIMIT):
    out.mkdir(parents=True,exist_ok=True); files=[]; parts=[]; stream=None; position=0
    def close_part():
        nonlocal stream
        if stream:
            stream.close(); p=out/parts[-1]['name']; parts[-1].update(size=p.stat().st_size,sha256=digest(p)); stream=None
    try:
        for p in sorted(source.rglob('*')):
            if not p.is_file(): continue
            if p.is_symlink(): raise ValueError('Symlinks not supported')
            entry={'path':p.relative_to(source).as_posix(),'size':p.stat().st_size,'segments':[]}; h=hashlib.sha256()
            with p.open('rb') as f:
                left=entry['size']
                while left:
                    if stream is None or position==limit:
                        close_part(); name=f'Silabs-{len(parts)+1:03}.bin'; parts.append({'name':name}); stream=(out/name).open('wb'); position=0
                    size=min(left,limit-position); entry['segments'].append([len(parts)-1,position,size]); remaining=size
                    while remaining:
                        b=f.read(min(BLOCK,remaining))
                        if not b: raise IOError('Source changed')
                        stream.write(b); h.update(b); remaining-=len(b)
                    left-=size; position+=size
            entry['sha256']=h.hexdigest(); files.append(entry)
    finally: close_part()
    m={'format':1,'files':files,'parts':parts,'installed_bytes':sum(x['size'] for x in files)}
    (out/'manifest.json').write_text(json.dumps(m,indent=2),encoding='utf-8'); return m

def install(bundle,destination,progress=lambda x:None):
    m=json.loads((bundle/'manifest.json').read_text(encoding='utf-8'))
    if m['format']!=1: raise ValueError('Unsupported package')
    if destination.exists(): raise FileExistsError('Choose an unused installation folder.')
    destination.parent.mkdir(parents=True,exist_ok=True)
    if shutil.disk_usage(destination.parent).free < m['installed_bytes']+256*BLOCK: raise OSError('Not enough free disk space')
    for part in m['parts']:
        p=safe(bundle,part['name']); progress('Verifying '+p.name)
        if not p.is_file() or p.stat().st_size!=part['size'] or digest(p)!=part['sha256']: raise IOError('Missing or corrupted part: '+p.name)
    staging=Path(tempfile.mkdtemp(prefix='.silabs-',dir=destination.parent))
    try:
        for entry in m['files']:
            target=safe(staging,entry['path']); target.parent.mkdir(parents=True,exist_ok=True); h=hashlib.sha256(); progress('Installing '+entry['path'])
            with target.open('xb') as out:
                for idx,offset,length in entry['segments']:
                    part=m['parts'][idx]
                    if min(offset,length)<0 or offset+length>part['size']: raise ValueError('Invalid segment')
                    with safe(bundle,part['name']).open('rb') as f:
                        f.seek(offset)
                        while length:
                            b=f.read(min(BLOCK,length))
                            if not b: raise IOError('Unexpected package end')
                            out.write(b); h.update(b); length-=len(b)
            if target.stat().st_size!=entry['size'] or h.hexdigest()!=entry['sha256']: raise IOError('File verification failed: '+entry['path'])
        staging.rename(destination)
    except BaseException:
        shutil.rmtree(staging,ignore_errors=True); raise
    return destination

if __name__=='__main__': pack(Path(sys.argv[1]),Path(sys.argv[2]))

