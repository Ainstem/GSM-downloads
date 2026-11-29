"""Reuse the unchanged, checksum-pinned GPL runtime with corresponding sources."""
import hashlib,shutil,tarfile,tempfile,urllib.request
from pathlib import Path
base='https://github.com/Ainstem/GSM-downloads/releases/download/v0.14.0-alpha/'
assets={'GSM-Linux-x86_64-0.14.0-alpha.run':'79bb5107cd65d7afceffb0b94569cfab643096e7a87a91b67067a0839eaaf4cb','GSM-Linux-Media-Sources-0.14.0-alpha.tar.gz':'e1364952f21cf5d1ebc1c17d19a2d4b040511cada9a4c5b3aab8fa4b4714d49d'}
runtime=Path('source/vendor/linux-runtime');runtime.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as d:
 for name,expected in assets.items():
  path=Path(d)/name;digest=hashlib.sha256()
  with urllib.request.urlopen(base+name,timeout=90) as response,path.open('wb') as output:
   while chunk:=response.read(1024*1024):digest.update(chunk);output.write(chunk)
  assert digest.hexdigest()==expected,'Untrusted runtime archive'
  if name.endswith('.run'):
   with path.open('rb') as source,tempfile.TemporaryFile() as payload:
    for _ in range(100):
     line=source.readline()
     if line==b'__GSM_PAYLOAD__\n':break
    else:raise ValueError('Missing archive marker')
    shutil.copyfileobj(source,payload);payload.seek(0)
    with tarfile.open(fileobj=payload,mode='r:gz') as archive:
     for entry in archive:
      prefix='GSM-Linux-x86_64-alpha/capture/'
      if not entry.name.startswith(prefix) or entry.name==prefix:continue
      entry.name=entry.name[len(prefix):]
      # Host ABI links are intentionally regenerated for the new machine.
      if entry.issym() and entry.linkname.startswith('/'):
       assert entry.name.startswith('lib/'),'Unexpected absolute link outside ABI library bindings'
       continue
      if entry.name=='.platform-libs-ready':continue
      archive.extract(entry,runtime,filter='data')
  else:
   with tarfile.open(path,mode='r:gz') as archive:
    for entry in archive:
     assert entry.name=='sources' or entry.name.startswith('sources/'),'Unexpected source path'
     archive.extract(entry,runtime,filter='data')
import subprocess
subprocess.run(['bash',str(runtime/'bind-platform-libs.sh')],check=True)
assert (runtime/'GSR-REVISION').read_text().strip()=='6da8168b693186a54e5ee7d0ecbd3a92a1127882'
assert (runtime/'GSM-NIRI-NATIVE').read_text().strip()=='1'
assert (runtime/'sources').is_dir() and (runtime/'bin/gpu-screen-recorder').is_file()
print('Unchanged capture runtime and its corresponding sources restored from verified published assets')
