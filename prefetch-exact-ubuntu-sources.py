"""Repair missing public Ubuntu source archives using their exact DSC SHA-256."""
import hashlib,re,sys,urllib.request,urllib.error
from pathlib import Path
root=Path(sys.argv[1])/'sources'
def matches(p,digest,size):
 if not p.is_file() or p.stat().st_size!=size:return False
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()==digest
for dsc in root.glob('*.dsc'):
 text=dsc.read_text();package=re.search(r'(?m)^Source: ([a-z0-9][a-z0-9+.-]*)$',text)
 checksums=re.search(r'(?m)^Checksums-Sha256:\n((?: [^\n]+\n)+)',text)
 if not package or not checksums:raise SystemExit('Missing source identity/checksums: '+dsc.name)
 package=package[1];prefix=package[:4] if package.startswith('lib') else package[:1]
 for line in checksums[1].splitlines():
  digest,size,name=line.split();size=int(size)
  if '/' in name or name.startswith('.') or not re.fullmatch('[a-f0-9]{64}',digest):raise SystemExit('Invalid DSC source filename/hash')
  if ".orig.tar" not in name:continue
  target=root/name
  if matches(target,digest,size):continue
  part=target.with_name(target.name+'.part')
  for component in ['main','universe','restricted','multiverse']:
   url='https://archive.ubuntu.com/ubuntu/pool/'+component+'/'+prefix+'/'+package+'/'+name
   try:
    h=hashlib.sha256();count=0
    with urllib.request.urlopen(url,timeout=40) as src,part.open('wb') as dest:
     while chunk:=src.read(262144):
      count+=len(chunk)
      if count>size:raise ValueError('Source archive exceeds DSC size')
      h.update(chunk);dest.write(chunk)
    if count!=size or h.hexdigest()!=digest:raise ValueError('Source archive differs from exact DSC checksum')
    part.replace(target);print('Restored exact public source:',name,flush=True);break
   except (urllib.error.HTTPError,urllib.error.URLError,TimeoutError):part.unlink(missing_ok=True)
  else:raise SystemExit('Exact source unavailable from official mirrors: '+name)
