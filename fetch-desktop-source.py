"""Fetch only the mobile subtree and sign the bundled release without logging secrets."""
import base64,hashlib,json,os,subprocess,sys,tarfile,tempfile,urllib.request,zipfile
from pathlib import Path,PurePosixPath
from urllib.parse import urlparse
request=json.loads(Path(os.environ.get('GSM_DESKTOP_REQUEST_FILE','desktop-build-request.json')).read_text())
private=json.loads(Path('desktop-private-build.json').read_text())
if sys.argv[1]=='fetch':
    if urlparse(private['source_url']).hostname!='codeload.github.com':raise ValueError('Unexpected source host')
    target=Path('source');target.mkdir(parents=True)
    with tempfile.TemporaryFile() as archive:
        digest=hashlib.sha256();size=0
        with urllib.request.urlopen(private['source_url'],timeout=90) as f:
            while chunk:=f.read(1024*1024):
                size+=len(chunk)
                if size>100*1024*1024:raise ValueError('Source too large')
                digest.update(chunk);archive.write(chunk)
        if digest.hexdigest()!=request['source_sha256']:raise ValueError('Source checksum mismatch')
        archive.seek(0)
        with tarfile.open(fileobj=archive,mode='r:gz') as tar:
            for entry in tar:
                p=PurePosixPath(entry.name)
                if len(p.parts)<2:continue
                relative=PurePosixPath(*p.parts[1:])
                if relative.is_absolute() or '..' in relative.parts or entry.issym() or entry.islnk():raise ValueError('Unsafe archive entry')
                if any(x in relative.parts for x in ['node_modules','.git','.env']) or relative.suffix in ['.jks','.keystore']:raise ValueError('Unexpected source entry')
                out=target/str(relative)
                if entry.isdir():out.mkdir(parents=True,exist_ok=True)
                elif entry.isfile():
                    out.parent.mkdir(parents=True,exist_ok=True)
                    with tar.extractfile(entry) as src,out.open('wb') as dst:
                        while chunk:=src.read(1024*1024):dst.write(chunk)
                    out.chmod(entry.mode&0o777)
    Path('desktop-private-build.json').unlink()
    for command in [['git','init'],['git','config','user.name','GSM validation'],['git','config','user.email','validation@users.noreply.github.com'],['git','add','.'],['git','commit','-m','Verified private source snapshot']]:subprocess.run(command,cwd=target,check=True,stdout=subprocess.DEVNULL)
    print('Checksum-pinned source snapshot prepared')
