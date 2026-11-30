"""Validate the immutable signed product; no signing credentials are received."""
import hashlib,json,os,subprocess
from pathlib import Path
r=json.loads(Path("android-06-validation-request.json").read_text());feed=json.loads(Path("android-update.json").read_text())
p=Path("GSM-Android-0.6.0-alpha.apk")
assert hashlib.sha256(p.read_bytes()).hexdigest()==r["apk_sha256"]==feed["sha256"]
assert p.stat().st_size==feed["size"] and feed["versionCode"]==6 and feed["versionName"]=="0.6.0"
sdk=Path(os.environ["ANDROID_HOME"])/"build-tools/36.0.0"
for path in [p,Path("GSM-Android-instrumentation.apk")]:
 result=subprocess.check_output([str(sdk/"apksigner"),"verify","--verbose","--print-certs",str(path)],text=True)
 assert r["certificate_sha256"] in result
manifest=subprocess.check_output([str(sdk/"aapt"),"dump","badging",str(p)],text=True)
assert all(s in manifest for s in ["name='app.gsm.mobile'","versionName='0.6.0'","versionCode='6'"])
Path("android-private-build.json").unlink()
print("PASS: exact signed Android 0.6 candidate",feed["sha256"])
