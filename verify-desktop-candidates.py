"""Require successful immutable platform builds and retain their exact provenance."""
import base64,json,os,re,urllib.request
from pathlib import Path
REPO='Ainstem/GSM-downloads'

def validate_request(request):
    if not re.fullmatch(r'\d+\.\d+\.\d+-alpha',request.get('version','')):raise ValueError('Invalid version')
    for name,size in [('source_commit',40),('source_sha256',64)]:
        if not re.fullmatch('[a-f0-9]{'+str(size)+'}',request.get(name,'')):raise ValueError('Invalid '+name)
    if not isinstance(request.get('release_notes'),str) or len(request['release_notes'])<40:
        raise ValueError('Missing reviewed release notes')
    if set(request.get('candidates',{}))!={'linux','windows'}:raise ValueError('Both platform candidates required')
    for system in ['linux','windows']:
        candidate=request['candidates'][system]
        if type(candidate.get('run_id')) is not int or candidate['run_id']<1:raise ValueError('Invalid run ID')
        if not re.fullmatch('[a-f0-9]{40}',candidate.get('request_commit','')):raise ValueError('Invalid request commit')
        if candidate.get('request_file')!='desktop-final-request.json':raise ValueError('Unexpected candidate request file')
        for key in ['source_commit','source_sha256']:
            if candidate.get(key)!=request[key]:raise ValueError('Candidate is not from this release source')
    return request

def verify(request,api):
    validate_request(request);verified={}
    required={'linux':['Build desktop application','Run complete desktop test suite','Validate all delivery-service tests',
                       'Verify bundled media tools without system installations','Verify packaged Linux app opens',
                       'Verify packaged Linux TLS and public update channel','Record exact validated desktop artifacts'],
              'windows':['Build desktop application','Windows UI, playback, trim, profile, OAuth and update tests',
                         'Capture and decode the Windows desktop through the replay engine',
                         'Verify generated installer and installed app','Record exact validated desktop artifacts']}
    for system in ['linux','windows']:
        c=request['candidates'][system];run=api('/actions/runs/'+str(c['run_id']))
        assert run['id']==c['run_id'] and run['head_sha']==c['request_commit'] and run['status']=='completed'
        assert run['path']=='.github/workflows/desktop-final.yml' and run['event']=='push' and run['head_branch']=='main'
        jobs=api('/actions/runs/'+str(c['run_id'])+'/jobs?per_page=100')['jobs']
        jobs=[job for job in jobs if job['name']==system]
        assert len(jobs)==1 and jobs[0]['conclusion']=='success',system+' validation did not pass'
        steps={step['name']:step for step in jobs[0]['steps']}
        for name in required[system]:assert steps[name]['status']=='completed' and steps[name]['conclusion']=='success',name
        artifacts=api('/actions/runs/'+str(c['run_id'])+'/artifacts?per_page=100')['artifacts']
        artifacts=[a for a in artifacts if a['name']==f'gsm-desktop-{system}-{c["run_id"]}']
        assert len(artifacts)==1 and artifacts[0]['expired'] is False
        artifact=artifacts[0];assert re.fullmatch('sha256:[a-f0-9]{64}',artifact['digest'])
        assert artifact['workflow_run']['id']==c['run_id'] and artifact['workflow_run']['head_sha']==c['request_commit']
        manifest=api('/contents/'+c['request_file']+'?ref='+c['request_commit'])
        source=json.loads(base64.b64decode(manifest['content']))
        for key in ['source_commit','source_sha256','version']:assert source[key]==request[key],'Candidate source/version mismatch'
        verified[system]=dict(c,artifact_id=artifact['id'],artifact_name=artifact['name'],artifact_digest=artifact['digest'])
    return {'version':request['version'],'source_commit':request['source_commit'],'source_sha256':request['source_sha256'],'candidates':verified}

def main():
    assert os.environ['GITHUB_REPOSITORY']==REPO
    request=json.loads(Path('desktop-publish-request.json').read_text())
    headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'GSM-release-validation'}
    def api(path):
        with urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/'+REPO+path,headers=headers),timeout=60) as stream:return json.load(stream)
    result=verify(request,api);Path('verified-desktop-candidates.json').write_text(json.dumps(result,indent=2)+'\n')
    with Path(os.environ['GITHUB_ENV']).open('a') as target:
        for system,candidate in result['candidates'].items():
            target.write(f'GSM_DESKTOP_{system.upper()}_RUN_ID={candidate["run_id"]}\n')
            target.write(f'GSM_DESKTOP_{system.upper()}_ARTIFACT_NAME={candidate["artifact_name"]}\n')
    print('Verified successful owned platform jobs, immutable source/version, and exact artifact metadata')
if __name__=='__main__':main()
