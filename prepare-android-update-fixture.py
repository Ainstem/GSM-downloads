"""Owned test only: lower the manifest version of our exact signed APK, then re-sign.
The fixture never leaves the ephemeral runner. Production APK bytes stay untouched.
"""
import base64,hashlib,json,os,struct,subprocess,tempfile,urllib.request,zipfile
from pathlib import Path
feed=json.load(urllib.request.urlopen('https://raw.githubusercontent.com/Ainstem/GSM-downloads/main/android-update.json'))
assert feed['versionCode']==4 and feed['versionName']=='0.4.0'
assert feed['url']=='https://github.com/Ainstem/GSM-downloads/releases/download/android-v0.4.0-alpha/GSM-Android-0.4.0-alpha.apk'
path=Path('GSM-official.apk');digest=hashlib.sha256();size=0
with urllib.request.urlopen(feed['url'],timeout=90) as response,path.open('wb') as out:
    while data:=response.read(262144):
        size+=len(data);assert size<=feed['size'];digest.update(data);out.write(data)
assert size==feed['size'] and digest.hexdigest()==feed['sha256']
sdk=Path(os.environ['ANDROID_HOME'])/'build-tools/36.0.0'
verified=subprocess.check_output([str(sdk/'apksigner'),'verify','--print-certs',str(path)],text=True)
assert 'ea397bc62e6186b95dd8ae1aeff51915300c08317d9caf426ab07bb6ebc4bfef' in verified

def lower_manifest(data, expected=4):
    data=bytearray(data);offset=8;strings=[];changed=0
    while offset<len(data):
        kind,header,length=struct.unpack_from('<HHI',data,offset)
        assert length>=header>=8 and offset+length<=len(data)
        if kind==1:
            count,style_count,flags,start=struct.unpack_from('<IIII',data,offset+8)
            def number(cursor,wide):
                if wide:
                    n=struct.unpack_from('<H',data,cursor)[0];cursor+=2
                    if n&0x8000:n=((n&0x7fff)<<16)|struct.unpack_from('<H',data,cursor)[0];cursor+=2
                else:
                    n=data[cursor];cursor+=1
                    if n&0x80:n=((n&0x7f)<<8)|data[cursor];cursor+=1
                return n,cursor
            for i in range(count):
                pos=offset+start+struct.unpack_from('<I',data,offset+header+4*i)[0]
                if flags&0x100:
                    _,pos=number(pos,False);n,pos=number(pos,False);strings.append(bytes(data[pos:pos+n]).decode('utf-8'))
                else:
                    n,pos=number(pos,True);strings.append(bytes(data[pos:pos+2*n]).decode('utf-16le'))
        if kind==0x102:
            name=struct.unpack_from('<I',data,offset+20)[0]
            attr_start,attr_size,count=struct.unpack_from('<HHH',data,offset+24)
            if strings[name]=='manifest':
                for i in range(count):
                    pos=offset+16+attr_start+i*attr_size
                    key=struct.unpack_from('<I',data,pos+4)[0]
                    if strings[key]=='versionCode':
                        assert data[pos+15]==0x10 and struct.unpack_from('<I',data,pos+16)[0]==expected
                        struct.pack_into('<I',data,pos+8,0xffffffff)
                        struct.pack_into('<I',data,pos+16,2);changed+=1
        offset+=length
    assert changed==1
    return data
with zipfile.ZipFile(path) as src,zipfile.ZipFile('baseline-unaligned.apk','w') as dst:
    for info in src.infolist():
        if info.filename.startswith('META-INF/'):continue
        data=src.read(info.filename)
        dst.writestr(info,lower_manifest(data) if info.filename=='AndroidManifest.xml' else data)
subprocess.run([str(sdk/'zipalign'),'-P','16','-f','4','baseline-unaligned.apk','baseline-aligned.apk'],check=True)
private=json.loads(Path('android-private-build.json').read_text())
try:
    with tempfile.TemporaryDirectory() as tmp:
        key=Path(tmp)/'release.jks';key.write_bytes(base64.b64decode(private['keystore_base64'],validate=True));key.chmod(0o600)
        env=dict(os.environ,GSM_ANDROID_SIGN_PASSWORD=private['store_password'])
        subprocess.run([str(sdk/'apksigner'),'sign','--ks',str(key),'--ks-key-alias',private['alias'],'--ks-pass','env:GSM_ANDROID_SIGN_PASSWORD','--key-pass','env:GSM_ANDROID_SIGN_PASSWORD','--out','GSM-baseline-test-only.apk','baseline-aligned.apk'],check=True,env=env)
finally:Path('android-private-build.json').unlink()
result=subprocess.check_output([str(sdk/'aapt'),'dump','badging','GSM-baseline-test-only.apk'],text=True)
assert "name='app.gsm.mobile'" in result and "versionCode='2'" in result
verified=subprocess.check_output([str(sdk/'apksigner'),'verify','--print-certs','GSM-baseline-test-only.apk'],text=True)
assert 'ea397bc62e6186b95dd8ae1aeff51915300c08317d9caf426ab07bb6ebc4bfef' in verified
print('Verified original release and ephemeral older-version fixture with original certificate; production bytes unchanged.')
