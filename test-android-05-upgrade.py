"""Exercise the real public feed, streaming download, consent and same-key upgrade on owned emulator."""
import re,subprocess,time,xml.etree.ElementTree as ET
from pathlib import Path

def call(*args,check=True):return subprocess.run(args,check=check,text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=180).stdout

def dump():
    call('adb','shell','uiautomator','dump','--compressed','/sdcard/gsm-update-ui.xml',check=False)
    raw=call('adb','shell','cat','/sdcard/gsm-update-ui.xml',check=False)
    return ET.fromstring(raw[raw.index('<?xml'):])

def tap(pattern,timeout=30):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        try:
            for n in dump().iter('node'):
                value=n.get('content-desc') or n.get('text') or ''
                if n.get('enabled')=='true' and re.fullmatch(pattern,value,re.I):
                    x1,y1,x2,y2=map(int,re.findall(r'\d+',n.get('bounds','')))
                    call('adb','shell','input','tap',str((x1+x2)//2),str((y1+y2)//2));print('Tap:',value,flush=True);return True
        except (ValueError,ET.ParseError,subprocess.SubprocessError):pass
        time.sleep(1)
    return False

def scroll_tap(pattern):
    for _ in range(5):
        if tap(pattern,3):return True
        call('adb','shell','input','swipe','270','790','270','270','350')
    return False

assert call('adb','shell','getprop','ro.kernel.qemu').strip()=='1','Owned emulator only'
call('adb','root',check=False);call('adb','wait-for-device')
assert call('adb','shell','id','-u').strip()=='0'
call('adb','shell','wm','size','540x960');call('adb','shell','wm','density','220')
call('adb','install','-r','GSM-Android-0.4.0-alpha.apk')
try:
    call('adb','shell','am','start','-n','app.gsm.mobile/.MainActivity')
    assert tap('Usar sem login',90)
    # Seed only this emulator app's private file: installation must not erase it.
    Path('update-preserve-test.txt').write_text('owned-emulator-data-preserved')
    call('adb','push','update-preserve-test.txt','/data/local/tmp/update-preserve-test.txt')
    call('adb','shell','cp','/data/local/tmp/update-preserve-test.txt','/data/data/app.gsm.mobile/files/update-preserve-test.txt')
    assert tap('Baixar atualização',60),'Public feed did not offer higher signed release'
    assert tap('Instalar atualização',150),'Real streaming APK download/verification did not finish'
    assert tap('Allow from this source',30),'Android per-app unknown-source permission did not open'
    call('adb','shell','input','keyevent','4')
    assert tap('Instalar atualização',30)
    assert tap('Update',30),'Android did not offer signed package upgrade'
    until=time.monotonic()+90
    while time.monotonic()<until:
        if re.search(r'versionCode=5\b',call('adb','shell','dumpsys','package','app.gsm.mobile')):break
        time.sleep(2)
    else:raise AssertionError('Android did not install the official versionCode5')
    assert call('adb','shell','cat','/data/data/app.gsm.mobile/files/update-preserve-test.txt').strip()=='owned-emulator-data-preserved'
    assert tap('Open',45),'Android did not finish installation and expose Open'
    assert tap('Ajustes',45),'Upgraded app did not retain guest setup and open normally'
    assert scroll_tap('Sobre e atualizações') and scroll_tap('Buscar atualizações')
    until=time.monotonic()+40
    while time.monotonic()<until:
        if 'Seu GSM está atualizado.' in ET.tostring(dump(),encoding='unicode'):break
        time.sleep(1)
    else:raise AssertionError('Upgraded app did not recognize itself as current')
    call('adb','shell','am','force-stop','app.gsm.mobile')
    call('adb','shell','am','start','-n','app.gsm.mobile/.MainActivity')
    assert tap('Ajustes',45),'Guest setup was not retained across a normal restart'
    call('adb','shell','screencap','-p','/sdcard/update-complete.png')
    call('adb','pull','/sdcard/update-complete.png','android-update-complete.png')
    print('PASS: automatic startup notice -> official feed -> actual APK streamed -> size/SHA/signature/version verification -> per-app source permission -> Android confirmation -> version5 installed -> private app data and guest setup preserved -> subsequent check current.',flush=True)
except Exception:
    call('adb','shell','screencap','-p','/sdcard/update-failed.png',check=False)
    call('adb','pull','/sdcard/update-failed.png','android-update-failed.png',check=False)
    try:Path('android-update-failed-ui.xml').write_text(ET.tostring(dump(),encoding='unicode'))
    except Exception:pass
    print(call('adb','logcat','-d','-s','AndroidRuntime:E',check=False),flush=True)
    raise
