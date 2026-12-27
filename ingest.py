"""Stage selected GitHub source blobs and camera packets in the disposable runner."""
import base64, hashlib, json, os, re, shutil, sys, tarfile, time, urllib.request, zipfile
from pathlib import Path
from urllib.parse import urlsplit

def fetch(uri, name):
    url=urlsplit(uri)
    if url.scheme!='https' or not (url.hostname in ('codeload.github.com','release-assets.githubusercontent.com')
            or url.hostname.endswith('.blob.core.windows.net') or url.hostname.endswith('.actions.githubusercontent.com')):
        raise ValueError('source host')
    for attempt in range(3):
        try:
            with urllib.request.urlopen(uri,timeout=75) as src,open(name,'wb') as dst:
                shutil.copyfileobj(src,dst,length=1<<20)
            return
        except OSError:
            if attempt==2: raise
            time.sleep(2**attempt)

def main():
    spec=json.loads(base64.b64decode(os.environ.pop('EDIT_SPEC')))
    this=spec['slots'][os.environ['SLOT']]
    if not re.fullmatch('[a-zA-Z0-9_-]+',spec['project']): raise ValueError()
    root=Path(os.environ['RUNNER_TEMP'])/'sequence'
    root.mkdir(mode=0o700)
    os.chdir(root)
    src=Path('source.tar.gz')
    print('Reading selected assets',flush=True)
    fetch(spec['source'],src)
    wanted=spec['files']
    with tarfile.open(src,mode='r|gz') as tar:
        for f in tar:
            key=f.name.partition('/')[2]
            if not f.isfile() or key not in wanted: continue
            path=Path(key)
            if path.is_absolute() or '..' in path.parts:raise ValueError()
            data=tar.extractfile(f).read()
            # Git object identity of each approved file from the selected revision.
            if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=wanted.pop(key):
                raise ValueError('revision')
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(data)
    src.unlink()
    if wanted: raise ValueError('missing assets')
    print('Reading camera packets',flush=True)
    Path('takes').mkdir()
    for packet in this['packets']:
        fetch(packet['url'],'packet.zip')
        archive=Path('packet.zip')
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=packet['sha']:raise ValueError('package')
        with zipfile.ZipFile(archive) as z:
            for item in z.infolist():
                if item.filename in ['edl.json','dry.wav','shots.json','curves.npy']:
                    dest=Path(item.filename)
                elif re.fullmatch(r'\d+-\d+-\d+\.jpg',item.filename):
                    dest=Path('takes')/item.filename
                else: raise ValueError('format')
                with dest.open('xb') as out,z.open(item) as raw:shutil.copyfileobj(raw,out)
        archive.unlink()
    Path('.job').write_text(json.dumps([spec['recipient'],spec['project'],int(this['index'])]))
    print('All required inputs verified',flush=True)

if __name__=='__main__':
    try: main()
    except Exception as exc:
        # Do not put signed requests, customer names, or private paths in job logs.
        print('Ingest failed:',type(exc).__name__,getattr(exc,'code',''), flush=True)
        sys.exit(1)
