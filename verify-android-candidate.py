"""Validate immutable owned build provenance and both exact same-key APKs before retesting."""
import base64,hashlib,json,os,re,subprocess,urllib.request,zipfile
from pathlib import Path
r=json.loads(Path('android-validation-request.json').read_text());repo='Ainstem/GSM-downloads'
assert os.environ['GITHUB_REPOSITORY']==repo and r['version']=='0.5.0-alpha'
headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'GSM-candidate-validation'}
def api(path):
 with urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/'+repo+path,headers=headers),timeout=60) as f:return json.load(f)
run=api('/actions/runs/'+str(r['artifact_run_id']));assert run['head_sha']==r['artifact_request_commit'] and run['status']=='completed'
jobs=api('/actions/runs/'+str(r['artifact_run_id'])+'/jobs')['jobs']
assert any(j['name']=='android' and all(any(s['name']==name and s['conclusion']=='success' for s in j['steps']) for name in ['Build bundled release','Sign and validate release']) for j in jobs)
original=json.loads(base64.b64decode(api('/contents/android-build-request.json?ref='+r['artifact_request_commit'])['content']))
assert original['source_commit']==r['candidate_source_commit'] and original['certificate_sha256']==r['certificate_sha256']
assert any(a['name']=='gsm-android-validation-'+str(r['artifact_run_id']) and not a['expired'] for a in api('/actions/runs/'+str(r['artifact_run_id'])+'/artifacts')['artifacts'])
sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
for name,expected,code in [('GSM-Android-0.5.0-alpha.apk',r['candidate_sha256'],5),('GSM-Android-instrumentation.apk',r['instrumentation_sha256'],None)]:
 p=Path(name);h=hashlib.sha256()
 with p.open('rb') as f:
  while chunk:=f.read(262144):h.update(chunk)
 assert h.hexdigest()==expected,'Candidate checksum mismatch'
 cert=subprocess.check_output([str(sdk/'apksigner'),'verify','--verbose','--print-certs',name],text=True);assert r['certificate_sha256'] in cert
 manifest=subprocess.check_output([str(sdk/'aapt'),'dump','badging',name],text=True)
 if code:
  assert 'application-debuggable' not in manifest
  assert "name='app.gsm.mobile'" in manifest and "versionCode='5'" in manifest and "versionName='0.5.0'" in manifest
  with zipfile.ZipFile(p) as z:
   assert 'assets/index.android.bundle' in z.namelist()
   for abi in ['armeabi-v7a','arm64-v8a','x86_64']:assert any(n.startswith('lib/'+abi+'/') for n in z.namelist())
 else:
  assert "name='app.gsm.mobile.test'" in manifest
  xml=subprocess.check_output([str(sdk/'aapt'),'dump','xmltree',name,'AndroidManifest.xml'],text=True)
  assert re.search(r'android:targetPackage[^\\n]*="app[.]gsm[.]mobile"',xml),xml
  assert "androidx.test.runner.AndroidJUnitRunner" in xml
feed=json.loads(Path('android-update.json').read_text())
assert feed['versionCode']==5 and feed['sha256']==r['candidate_sha256'] and feed['size']==Path('GSM-Android-0.5.0-alpha.apk').stat().st_size
assert Path('SHA256SUMS-Android.txt').read_text().split()[0]==r['candidate_sha256']
print('PASS: immutable successful build/signing steps, exact preserved production APK and instrumentation, same permanent certificate, bundled release code and update metadata.')
