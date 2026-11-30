"""Use two genuine released APKs: no modified fixture, source transfer or signing key."""
import hashlib,json,os,subprocess,urllib.request
from pathlib import Path
r=json.loads(Path('android-05-upgrade-validation-request.json').read_text())
repo='Ainstem/GSM-downloads'
assert r['target_code']==5 and r['baseline_sha256']=='880b3b3f80ce69baf02e42a40056d5a5a1c948e18634f76e5c4a55d9ae763bea'
feed=json.load(urllib.request.urlopen('https://raw.githubusercontent.com/'+repo+'/main/android-update.json'))
assert feed['versionCode']==5 and feed['sha256']==r['target_sha256']
release=json.load(urllib.request.urlopen('https://api.github.com/repos/'+repo+'/releases/tags/android-v0.5.0-alpha'));assert not release['draft']
asset=next(a for a in release['assets'] if a['browser_download_url']==feed['url']);assert asset['digest']=='sha256:'+r['target_sha256']
for version,digest,code in [('0.4.0',r['baseline_sha256'],4),('0.5.0',r['target_sha256'],5)]:
 name='GSM-Android-'+version+'-alpha.apk';url='https://github.com/'+repo+'/releases/download/android-v'+version+'-alpha/'+name
 h=hashlib.sha256()
 with urllib.request.urlopen(url,timeout=90) as src,Path(name).open('wb') as dest:
  while chunk:=src.read(262144):h.update(chunk);dest.write(chunk)
 assert h.hexdigest()==digest
 tools=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
 cert=subprocess.check_output([str(tools/'apksigner'),'verify','--print-certs',name],text=True);assert r['certificate_sha256'] in cert
 manifest=subprocess.check_output([str(tools/'aapt'),'dump','badging',name],text=True)
 assert "name='app.gsm.mobile'" in manifest and "versionCode='"+str(code)+"'" in manifest
print('Two genuine released APKs verified by SHA, package/version and the same signing certificate.')
