"""Sign only the test APK. Never rebuild or replace the preserved production APK."""
import base64,json,os,subprocess,tempfile
from pathlib import Path
private=json.loads(Path('android-private-build.json').read_text())
sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
try:
    with tempfile.TemporaryDirectory() as tmp:
        key=Path(tmp)/'release.jks';key.write_bytes(base64.b64decode(private['keystore_base64'],validate=True));key.chmod(0o600)
        env=dict(os.environ,GSM_ANDROID_SIGN_PASSWORD=private['store_password'])
        subprocess.run([str(sdk/'apksigner'),'sign','--ks',str(key),'--ks-key-alias',private['alias'],'--ks-pass','env:GSM_ANDROID_SIGN_PASSWORD','--key-pass','env:GSM_ANDROID_SIGN_PASSWORD','--out','GSM-Android-instrumentation.apk','source/mobile/android/app/build/outputs/apk/androidTest/release/app-release-androidTest.apk'],check=True,env=env)
finally:Path('android-private-build.json').unlink()
print('Owned instrumentation signed; production APK unchanged.')
