"""Accept only successful immutable platform jobs with their exact source provenance."""
import base64,json,os,re,urllib.request
from pathlib import Path
r=json.loads(Path('desktop-publish-request.json').read_text())
SOURCES={'linux':'9fd5961c38d26b53f62aa4a5e2ea554600525ab1','windows':'2b881d86159c6d160818f7bdaec55ee5c3202e9c'}
assert r['version']=='0.15.0-alpha' and r['source_commit']==SOURCES['windows']
headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Accept':'application/vnd.github+json','User-Agent':'GSM-release-validation'}
for platform in ['linux','windows']:
 c=r['candidates'][platform];assert isinstance(c['run_id'],int) and re.fullmatch('[a-f0-9]{40}',c['request_commit'])
 assert c['source_commit']==SOURCES[platform] and re.fullmatch('[a-f0-9]{64}',c['source_sha256'])
 assert c['request_file']==('desktop-final-request.json' if platform=='linux' else 'desktop-windows-final-request.json')
 with urllib.request.urlopen(urllib.request.Request(f'https://api.github.com/repos/Ainstem/GSM-downloads/actions/runs/{c["run_id"]}',headers=headers),timeout=60) as f:run=json.load(f)
 assert run['head_sha']==c['request_commit'] and run['status']=='completed'
 with urllib.request.urlopen(urllib.request.Request(run['jobs_url'],headers=headers),timeout=60) as f:jobs=json.load(f)['jobs']
 assert any(j['name']==platform and j['conclusion']=='success' for j in jobs),platform+' validation did not pass'
 with urllib.request.urlopen(urllib.request.Request(run['artifacts_url'],headers=headers),timeout=60) as f:artifacts=json.load(f)['artifacts']
 assert any(a['name']==f'gsm-desktop-{platform}-{c["run_id"]}' and not a['expired'] for a in artifacts),'Missing validated candidate'
 with urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/Ainstem/GSM-downloads/contents/'+c['request_file']+'?ref='+c['request_commit'],headers=headers),timeout=60) as f:manifest=json.load(f)
 source=json.loads(base64.b64decode(manifest['content']))
 assert source['source_commit']==c['source_commit'] and source['source_sha256']==c['source_sha256'],'Candidate source mismatch'
print('Successful owned platform jobs, immutable request commits and each platform source verified')
