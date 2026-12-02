#!/usr/bin/env bash
set -euo pipefail
python3 - <<'NATIVE_PRECHECK'
import re,subprocess,time
from pathlib import Path

def run(*args,check=True):
    return subprocess.run(args,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=check)
assert run('adb','shell','getprop','ro.kernel.qemu').stdout.strip()=='1','Owned emulator required'
for attempt in range(5):
    run('adb','root',check=False);run('adb','wait-for-device')
    if run('adb','shell','id','-u',check=False).stdout.strip()=='0':break
    time.sleep(1)
assert run('adb','shell','id','-u').stdout.strip()=='0'
run('adb','install','-r','GSM-Android-0.7.0-alpha.apk')
run('adb','install','-r','-t','GSM-Android-instrumentation.apk')
result=run('adb','shell','am','instrument','-w','-r','-e','class','app.gsm.mobile.CaptureOrientationDeviceTest','app.gsm.mobile.test/androidx.test.runner.AndroidJUnitRunner',check=False)
Path('android-native-rotation-instrumentation.txt').write_text(result.stdout)
print(result.stdout,flush=True)
# Preserve the precise encoded reproduction even if an assertion rejects it.
files=run('adb','shell','find','/data/user/0/app.gsm.mobile/cache','-maxdepth','1','-type','f',check=False).stdout.splitlines()
for name in files:
    if re.fullmatch(r'/data/user/0/app\.gsm\.mobile/cache/android-rotation-[A-Za-z0-9.-]+\.(mp4|json)',name):
        run('adb','pull',name,Path(name).name,check=False)
Path('android-native-logcat.txt').write_text(run('adb','logcat','-d','-s','GSM_CAPTURE_EXPORT:I','GSM_CAPTURE_ORIENTATION:I','AndroidRuntime:E',check=False).stdout)
NATIVE_PRECHECK
python3 verify-instrumentation-result.py android-native-rotation-instrumentation.txt
adb shell pm clear app.gsm.mobile
python source/mobile/tests/android_smoke.py GSM-Android-0.7.0-alpha.apk
adb install -r -t GSM-Android-instrumentation.apk
adb shell appops set app.gsm.mobile REQUEST_INSTALL_PACKAGES allow
adb shell am instrument -w -r app.gsm.mobile.test/androidx.test.runner.AndroidJUnitRunner | tee android-update-instrumentation.txt

python3 verify-instrumentation-result.py android-update-instrumentation.txt
adb pull /data/user/0/app.gsm.mobile/cache/android-rotation-fixture.json android-rotation-fixture.json
python source/mobile/tests/android_update_smoke.py
python3 - <<'PYCODE'
import json,subprocess
from pathlib import Path
assert subprocess.check_output(['adb','shell','getprop','ro.kernel.qemu'],text=True).strip()=='1'
proof=json.loads(Path('android-rotation-fixture.json').read_text())
for role in ['mixed','uniform','preroll']:
    name=proof[role+'_file']
    assert name==Path(name).name and name.startswith('android-rotation-') and name.endswith('.mp4')
    subprocess.run(['adb','pull','/data/user/0/app.gsm.mobile/cache/'+name,name],check=True)
PYCODE
python3 source/mobile/tests/check_android_rotation.py
