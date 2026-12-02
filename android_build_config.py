"""Public, secret-free Android build request and artifact validation."""
import hashlib, json, re
from pathlib import Path, PurePosixPath
PERMANENT_CERTIFICATE_SHA256 = 'ea397bc62e6186b95dd8ae1aeff51915300c08317d9caf426ab07bb6ebc4bfef'
PC_SAVE_SOUND_SHA256 = '415f95a1d907ca740280b1e6a35a707d0802ca5962bcf2ddf8b2e2fa26e71beb'

def validate_request(request, previous=None):
    for key, pattern in [('source_commit',r'[a-f0-9]{40}'),('source_sha256',r'[a-f0-9]{64}')]:
        if not isinstance(request.get(key),str) or not re.fullmatch(pattern,request[key]):
            raise ValueError('Invalid '+key)
    version=request.get('version','')
    if not isinstance(version,str) or not re.fullmatch(r'\d+\.\d+\.\d+-alpha',version):
        raise ValueError('Invalid Android release version')
    code=request.get('versionCode')
    if type(code) is not int or code<1:raise ValueError('Invalid Android versionCode')
    if request.get('certificate_sha256')!=PERMANENT_CERTIFICATE_SHA256:
        raise ValueError('Android signing certificate must preserve installed-client continuity')
    for key,minimum,maximum in [('update_notes',10,3000),('release_notes',40,20000)]:
        if not isinstance(request.get(key),str) or not minimum<=len(request[key])<=maximum:
            raise ValueError('Missing reviewed '+key)
    if previous is not None:
        if type(previous.get('versionCode')) is not int or code<=previous['versionCode']:
            raise ValueError('Refusing Android channel rollback or replacement')
    return dict(version=version,version_name=version.removesuffix('-alpha'),version_code=code,
                release_tag='android-v'+version,apk_name='GSM-Android-'+version+'.apk',
                certificate_sha256=PERMANENT_CERTIFICATE_SHA256,
                sound_sha256=PC_SAVE_SOUND_SHA256)

def validate_mobile_source(root,config):
    root=Path(root);expo=json.loads((root/'app.json').read_text())['expo']
    if expo['version']!=config['version_name'] or expo['android']['versionCode']!=config['version_code']:
        raise ValueError('Pinned mobile source version/code does not match Android build request')
    if expo['android']['package']!='app.gsm.mobile':raise ValueError('Unexpected Android package')
    if json.loads((root/'package.json').read_text())['version']!=config['version_name']:
        raise ValueError('Pinned mobile package version does not match Android build request')
    sound=root/'modules/gsm-capture/android/src/main/res/raw/gsm_clip_saved.wav'
    if hashlib.sha256(sound.read_bytes()).hexdigest()!=config['sound_sha256']:
        raise ValueError('Android save sound differs from original PC resource')

def validate_packaged_sound(archive,config,resource_dump):
    # AAPT2 may shorten res/raw/gsm_clip_saved.wav to a name such as res/5L.wav.
    # Resolve the symbol used by R.raw, then verify those bytes; finding an
    # unrelated copy of the WAV elsewhere in the ZIP would not prove playback.
    package=None;blocks=[];current=None
    for line in resource_dump.splitlines():
        match=re.fullmatch(r'Package name=([^\s]+) id=[0-9a-fA-F]+',line)
        if match:
            package=match[1];current=None;continue
        match=re.match(r'^\s*resource\s+0x[0-9a-fA-F]{8}\s+(\S+)(?:\s.*)?$',line)
        if match:
            current=None
            if package=='app.gsm.mobile' and match[1]=='raw/gsm_clip_saved':
                current=[];blocks.append(current)
            continue
        if re.match(r'^\s*type\s+',line):current=None
        if current is not None and re.match(r'^\s*\(',line):current.append(line.strip())
    if len(blocks)!=1 or len(blocks[0])!=1:
        raise ValueError('Missing or ambiguous Android raw/gsm_clip_saved resource binding')
    match=re.fullmatch(r'\(\) \(file\) (res/\S+?)(?: type=[A-Z0-9_]+)?',blocks[0][0])
    if not match:
        raise ValueError('Save sound must be a default packaged file resource')
    name=match[1];path=PurePosixPath(name)
    if len(name)>256 or path.is_absolute() or '..' in path.parts or path.parts[0]!='res' or len(path.parts)<2:
        raise ValueError('Unsafe save sound resource path')
    if archive.namelist().count(name)!=1:
        raise ValueError('Missing or ambiguous save sound ZIP entry')
    info=archive.getinfo(name)
    if info.is_dir() or not 0<info.file_size<=8*1024*1024 or hashlib.sha256(archive.read(name)).hexdigest()!=config['sound_sha256']:
        raise ValueError('Missing or changed original PC save sound in release APK')
    return name

def write_source_provenance(root,request,config,environment):
    entries=[];root=Path(root)
    for path in sorted(root.rglob('*')):
        relative=path.relative_to(root)
        if relative.parts[0]=='tests' or '__pycache__' in relative.parts:continue
        if path.is_symlink():raise ValueError('Unexpected symlink in original mobile source')
        if not path.is_file():continue
        content=path.read_bytes();blob=hashlib.sha1(b'blob '+str(len(content)).encode()+b'\0'+content).hexdigest()
        entries.append({'mode':'100755' if path.stat().st_mode&0o111 else '100644',
                        'path':'mobile/'+relative.as_posix(),'sha':blob})
    entries.sort(key=lambda entry:entry['path'])
    return {'source_commit':request['source_commit'],'source_sha256':request['source_sha256'],
            'production_tree_sha256':hashlib.sha256(json.dumps(entries,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            'production_files':len(entries),'version':config['version_name'],'versionCode':config['version_code'],
            'certificate_sha256':config['certificate_sha256'],'save_sound_sha256':config['sound_sha256'],
            'build_run_id':int(environment['GITHUB_RUN_ID']),'build_request_commit':environment['GITHUB_SHA']}
