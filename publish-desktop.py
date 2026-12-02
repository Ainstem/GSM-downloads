"""Publish exact validated installers, corresponding media sources, then the channel."""
import base64,hashlib,json,os,re,subprocess,urllib.request,time
from pathlib import Path
from importlib.util import spec_from_file_location,module_from_spec
REPO='Ainstem/GSM-downloads'

def digest(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as source:
        for block in iter(lambda:source.read(1024*1024),b''):value.update(block)
    return value.hexdigest()

def require_artifacts(request,verified,folder):
    assert verified['version']==request['version'] and verified['source_commit']==request['source_commit']
    assert verified['source_sha256']==request['source_sha256']
    version=request['version'];expected={
        'linux':[f'GSM-Linux-x86_64-{version}.run',f'GSM-Linux-Media-Sources-{version}.tar.gz'],
        'windows':[f'GSM-Setup-{version}.exe']}
    for system in ['linux','windows']:
        provenance=json.loads((folder/f'desktop-{system}-provenance.json').read_text())
        candidate=verified['candidates'][system]
        for key in ['version','source_commit','source_sha256']:assert provenance[key]==request[key],key
        assert provenance['platform']==system
        assert provenance['build_run_id']==candidate['run_id']
        assert provenance['build_request_commit']==candidate['request_commit']
        assert set(provenance['artifact_files'])==set(expected[system])
        for name,record in provenance['artifact_files'].items():
            file=folder/name
            assert file.is_file() and file.stat().st_size==record['size'] and record['size']>100000
            assert digest(file)==record['sha256'],'Installer bytes differ from validated build: '+name
    return [folder/name for system in ['linux','windows'] for name in expected[system]]

def main():
    assert os.environ['GITHUB_REPOSITORY']==REPO
    spec=spec_from_file_location('candidate_policy','verify-desktop-candidates.py');policy=module_from_spec(spec);spec.loader.exec_module(policy)
    request=policy.validate_request(json.loads(Path('desktop-publish-request.json').read_text()))
    verified=json.loads(Path('verified-desktop-candidates.json').read_text())
    files=require_artifacts(request,verified,Path('installers'));version=request['version'];tag='v'+version
    notes=request['release_notes']+'\n\nFonte validada: '+request['source_commit']+'\n'
    Path('desktop-release-notes.md').write_text(notes)
    Path('release-info.json').write_text(json.dumps({'name':'GSM '+version.removesuffix('-alpha')+' alpha','body':notes}))
    subprocess.run(['python3','make-manifest.py',version,'installers','release-info.json'],check=True)
    for file,magic in [(files[0],b'#!'),(files[1],b'\x1f\x8b'),(files[2],b'MZ')]:
        with file.open('rb') as stream:assert stream.read(2)==magic
    def api(path):return json.loads(subprocess.check_output(['gh','api','repos/'+REPO+path],text=True))
    existing=subprocess.run(['gh','release','view',tag,'--repo',REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    assert existing.returncode!=0,'Refusing to replace an existing release'
    previous=api('/contents/update.json?ref=main');old=json.loads(base64.b64decode(previous['content']))
    parse=lambda text:tuple(map(int,text.split('-')[0].split('.')))
    assert parse(old['version'])<parse(version),'Refusing channel rollback or replacement'
    subprocess.run(['gh','release','create',tag,'--repo',REPO,'--draft','--prerelease','--target',os.environ['GITHUB_SHA'],
                    '--title','GSM '+version.removesuffix('-alpha')+' alpha','--notes-file','desktop-release-notes.md','--latest=false'],check=True)
    # Corresponding Linux media sources stay attached to the same release as both installers.
    subprocess.run(['gh','release','upload',tag,*map(str,files),'update.json','SHA256SUMS','verified-desktop-candidates.json','--repo',REPO],check=True)
    subprocess.run(['gh','release','edit',tag,'--repo',REPO,'--draft=false','--latest=false'],check=True)
    release=api('/releases/tags/'+tag);assert not release['draft']
    assets={asset['name']:asset for asset in release['assets']}
    for file in files:
        asset=assets[file.name]
        assert asset['state']=='uploaded' and asset['size']==file.stat().st_size
        assert asset['digest']=='sha256:'+digest(file)
    # Lease the current channel immediately before the write; reject a parallel newer publication.
    latest=api('/contents/update.json?ref=main');latest_old=json.loads(base64.b64decode(latest['content']))
    assert parse(latest_old['version'])<parse(version),'A newer desktop channel was already published'
    body={'message':'Publish verified desktop '+version+' update channel [skip ci]','sha':latest['sha'],'branch':'main',
          'content':base64.b64encode(Path('update.json').read_bytes()).decode()}
    output=Path(os.environ['RUNNER_TEMP'])/'gsm-desktop-channel.json';output.write_text(json.dumps(body))
    try:subprocess.run(['gh','api','--method','PUT',f'repos/{REPO}/contents/update.json','--input',str(output)],check=True,stdout=subprocess.DEVNULL)
    finally:output.unlink()
    print('Exact validated desktop installers, corresponding media sources, checksums, and update channel published')
if __name__=='__main__':main()
