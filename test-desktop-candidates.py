import base64,io,json,os,runpy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
SCRIPT=Path(__file__).with_name('verify-desktop-candidates.py')
SOURCE='2b881d86159c6d160818f7bdaec55ee5c3202e9c';SHA='09a1633dd01fce8066cba3f59a078acd7ded2e923ffddbd072dda68e95346f05';HEAD='a'*40
class CandidateGuards(unittest.TestCase):
 def execute(self,failed=False,wrong_head=False,expired=False,wrong_source=False):
  request={'version':'0.15.0-alpha','source_commit':SOURCE,'source_sha256':SHA,'candidates':{p:{'run_id':n,'request_commit':HEAD,'source_commit':'9fd5961c38d26b53f62aa4a5e2ea554600525ab1' if p=='linux' else SOURCE,'source_sha256':SHA,'request_file':'desktop-final-request.json' if p=='linux' else 'desktop-windows-final-request.json'} for p,n in [('linux',11),('windows',22)]}}
  def api(req,timeout):
   url=req.full_url
   if '/contents/' in url:response={'content':base64.b64encode(json.dumps({'source_commit':'b'*40 if wrong_source else ('9fd5961c38d26b53f62aa4a5e2ea554600525ab1' if '/desktop-final-request.json?' in url else SOURCE),'source_sha256':SHA}).encode()).decode()}
   elif url.endswith('/jobs'):response={'jobs':[{'name':'linux' if '/11/' in url else 'windows','conclusion':'failure' if failed else 'success'}]}
   elif url.endswith('/artifacts'):
    platform='linux' if '/11/' in url else 'windows';run=11 if platform=='linux' else 22
    response={'artifacts':[{'name':f'gsm-desktop-{platform}-{run}','expired':expired}]}
   else:
    run=11 if url.endswith('/11') else 22
    response={'head_sha':'c'*40 if wrong_head else HEAD,'status':'completed','jobs_url':f'https://owned.test/{run}/jobs','artifacts_url':f'https://owned.test/{run}/artifacts'}
   return io.BytesIO(json.dumps(response).encode())
  with tempfile.TemporaryDirectory() as d:
   previous=Path.cwd();os.chdir(d)
   try:
    Path('desktop-publish-request.json').write_text(json.dumps(request))
    with patch.dict(os.environ,{'GH_TOKEN':'fixture-not-a-token'}),patch('urllib.request.urlopen',api):runpy.run_path(str(SCRIPT),run_name='__main__')
   finally:os.chdir(previous)
 def test_accepts_only_successful_immutable_platform_candidates(self):self.execute()
 def test_failed_platform_never_reaches_publishing(self):
  with self.assertRaises(AssertionError):self.execute(failed=True)
 def test_replaced_run_revision_is_rejected(self):
  with self.assertRaises(AssertionError):self.execute(wrong_head=True)
 def test_expired_artifact_is_rejected(self):
  with self.assertRaises(AssertionError):self.execute(expired=True)
 def test_candidate_source_must_match_the_installer_source(self):
  with self.assertRaises(AssertionError):self.execute(wrong_source=True)
if __name__=='__main__':unittest.main()
