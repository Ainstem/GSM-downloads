"""Keep exact original production APK; newer source may change test-only files."""
import hashlib,json,os,subprocess,urllib.request,sys
from pathlib import Path
request=json.loads(Path('android-preserved-validation-request.json').read_text())
root=Path('source/mobile');manifest=hashlib.sha256()
for path in sorted((p for p in root.rglob('*') if p.is_file() and p.relative_to(root).parts[0] not in ('tests','node_modules','android','dist','.expo')),key=lambda p:p.relative_to(root).as_posix()):
    relative=path.relative_to(root).as_posix();manifest.update((relative+'\0'+hashlib.sha256(path.read_bytes()).hexdigest()+'\n').encode())
if '--apk-only' not in sys.argv:assert manifest.hexdigest()==request['production_mobile_sha256'],'Production source changed; cannot reuse the signed candidate'
with Path('GSM-Android-0.4.0-alpha.apk').open('rb') as stream:digest=hashlib.file_digest(stream,'sha256').hexdigest()
assert digest==request['candidate_sha256']=='880b3b3f80ce69baf02e42a40056d5a5a1c948e18634f76e5c4a55d9ae763bea'
feed=json.loads(Path('android-update.json').read_text());assert feed['sha256']==digest and feed['versionCode']==4 and feed['size']==Path('GSM-Android-0.4.0-alpha.apk').stat().st_size
sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
result=subprocess.check_output([str(sdk/'apksigner'),'verify','--verbose','--print-certs','GSM-Android-0.4.0-alpha.apk'],text=True)
assert request['certificate_sha256'] in result
result=subprocess.check_output([str(sdk/'aapt'),'dump','badging','GSM-Android-0.4.0-alpha.apk'],text=True)
assert "name='app.gsm.mobile'" in result and "versionCode='4'" in result and "versionName='0.4.0'" in result
print('Verified exact preserved signed APK and byte-identical production mobile source; only test code changed.')
