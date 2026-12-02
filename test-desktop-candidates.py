import base64,copy,hashlib,importlib.util,json,tempfile,unittest
from pathlib import Path

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(file));module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
policy=load('candidate_policy','verify-desktop-candidates.py');publish=load('desktop_publish','publish-desktop.py')

def request():
    source={'source_commit':'a'*40,'source_sha256':'b'*64}
    return dict(source,version='0.16.3-alpha',release_notes='Reviewed desktop release notes with explicit capture and performance validation limits.',
                candidates={system:dict(source,run_id=index,request_commit=head*40,request_file='desktop-final-request.json')
                            for index,(system,head) in enumerate([('linux','c'),('windows','d')],1)})

def fixture():
    req=request();data={}
    common=['Build desktop application','Record exact validated desktop artifacts']
    steps={'linux':common+['Run complete desktop test suite','Validate all delivery-service tests','Verify bundled media tools without system installations','Verify packaged Linux app opens','Verify packaged Linux TLS and public update channel'],
           'windows':common+['Windows UI, playback, trim, profile, OAuth and update tests','Capture and decode the Windows desktop through the replay engine','Verify generated installer and installed app']}
    for system,c in req['candidates'].items():
        run={'id':c['run_id'],'head_sha':c['request_commit'],'status':'completed','path':'.github/workflows/desktop-final.yml','event':'push','head_branch':'main'}
        data['/actions/runs/'+str(c['run_id'])]=run
        data['/actions/runs/'+str(c['run_id'])+'/jobs?per_page=100']={'jobs':[{'name':system,'conclusion':'success','steps':[{'name':n,'status':'completed','conclusion':'success'} for n in steps[system]]}]}
        data['/actions/runs/'+str(c['run_id'])+'/artifacts?per_page=100']={'artifacts':[{'id':c['run_id']+10,'name':f'gsm-desktop-{system}-{c["run_id"]}','expired':False,'digest':'sha256:'+'e'*64,'workflow_run':{'id':c['run_id'],'head_sha':c['request_commit']}}]}
        manifest={key:req[key] for key in ['source_commit','source_sha256','version']}
        data['/contents/desktop-final-request.json?ref='+c['request_commit']]={'content':base64.b64encode(json.dumps(manifest).encode()).decode()}
    return req,data

class DesktopCandidateTests(unittest.TestCase):
    def test_both_exact_successful_builds_are_recorded(self):
        req,data=fixture();result=policy.verify(req,data.__getitem__)
        self.assertEqual(result['candidates']['windows']['artifact_id'],12)
        self.assertEqual(result['source_commit'],req['source_commit'])
    def test_different_source_cannot_be_reused_for_one_platform(self):
        req,data=fixture();req['candidates']['linux']['source_commit']='f'*40
        with self.assertRaises(ValueError):policy.verify(req,data.__getitem__)
    def test_unrelated_workflow_or_wrong_request_commit_is_rejected(self):
        for key,value in [('path','.github/workflows/unrelated.yml'),('head_sha','f'*40)]:
            req,data=fixture();data['/actions/runs/1'][key]=value
            with self.assertRaises(AssertionError):policy.verify(req,data.__getitem__)
    def test_successful_job_must_include_backend_and_real_capture_checks(self):
        for system,removed in [('linux','Validate all delivery-service tests'),('windows','Capture and decode the Windows desktop through the replay engine')]:
            req,data=fixture();run=req['candidates'][system]['run_id'];job=data[f'/actions/runs/{run}/jobs?per_page=100']['jobs'][0]
            job['steps']=[step for step in job['steps'] if step['name']!=removed]
            with self.assertRaises((AssertionError,KeyError)):policy.verify(req,data.__getitem__)
    def test_failed_job_or_expired_artifact_cannot_publish(self):
        req,data=fixture();data['/actions/runs/1/jobs?per_page=100']['jobs'][0]['conclusion']='failure'
        with self.assertRaises(AssertionError):policy.verify(req,data.__getitem__)
        req,data=fixture();data['/actions/runs/1/artifacts?per_page=100']['artifacts'][0]['expired']=True
        with self.assertRaises(AssertionError):policy.verify(req,data.__getitem__)
    def test_ambiguous_artifact_name_is_rejected(self):
        req,data=fixture();items=data['/actions/runs/1/artifacts?per_page=100']['artifacts'];items.append(copy.deepcopy(items[0]))
        with self.assertRaises(AssertionError):policy.verify(req,data.__getitem__)
    def test_version_in_immutable_build_request_must_match_release(self):
        req,data=fixture();path='/contents/desktop-final-request.json?ref='+req['candidates']['linux']['request_commit']
        source=json.loads(base64.b64decode(data[path]['content']));source['version']='0.16.2-alpha';data[path]['content']=base64.b64encode(json.dumps(source).encode()).decode()
        with self.assertRaises(AssertionError):policy.verify(req,data.__getitem__)
    def artifacts(self,folder,req,verified):
        version=req['version'];names={'linux':[f'GSM-Linux-x86_64-{version}.run',f'GSM-Linux-Media-Sources-{version}.tar.gz'],'windows':[f'GSM-Setup-{version}.exe']}
        for system in names:
            records={}
            for name in names[system]:
                data=(name.encode()+b'-')*6000;(folder/name).write_bytes(data);records[name]={'sha256':hashlib.sha256(data).hexdigest(),'size':len(data)}
            c=verified['candidates'][system];provenance={key:req[key] for key in ['version','source_commit','source_sha256']}
            provenance.update(platform=system,build_run_id=c['run_id'],build_request_commit=c['request_commit'],artifact_files=records)
            (folder/f'desktop-{system}-provenance.json').write_text(json.dumps(provenance))
        return names
    def test_downloaded_installers_must_equal_bytes_from_tested_producer(self):
        req,data=fixture();verified=policy.verify(req,data.__getitem__)
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory);names=self.artifacts(folder,req,verified);self.assertEqual(len(publish.require_artifacts(req,verified,folder)),3)
            path=folder/names['windows'][0];content=bytearray(path.read_bytes());content[0]^=1;path.write_bytes(content)
            with self.assertRaises(AssertionError):publish.require_artifacts(req,verified,folder)
    def test_corresponding_linux_media_source_archive_is_required(self):
        req,data=fixture();verified=policy.verify(req,data.__getitem__)
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory);names=self.artifacts(folder,req,verified)
            p=folder/'desktop-linux-provenance.json';value=json.loads(p.read_text());value['artifact_files'].pop(names['linux'][1]);p.write_text(json.dumps(value))
            with self.assertRaises(AssertionError):publish.require_artifacts(req,verified,folder)
if __name__=='__main__':unittest.main(verbosity=2)
