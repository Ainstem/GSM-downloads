"""Advance only the Android channel after the signed release was published."""
import base64,hashlib,json,os,subprocess
from pathlib import Path
repo=os.environ['GITHUB_REPOSITORY']
def api(*args):return json.loads(subprocess.check_output(['gh','api',*args],text=True))
feed=json.loads(Path('android-update.json').read_text())
release=api(f'repos/{repo}/releases/tags/android-v{feed["versionName"]}-alpha')
assert not release['draft']
asset=next(a for a in release['assets'] if a['browser_download_url']==feed['url'])
assert asset['size']==feed['size'] and asset['digest']=='sha256:'+feed['sha256']
current=api(f'repos/{repo}/contents/android-update.json?ref=main')
old=json.loads(base64.b64decode(current['content']))
assert old['versionCode']<feed['versionCode'], 'Refusing Android channel rollback/replacement'
request={'message':'Publish verified Android '+feed['versionName']+' update channel [skip ci]','branch':'main','sha':current['sha'],'content':base64.b64encode(Path('android-update.json').read_bytes()).decode()}
Path('android-feed-write.json').write_text(json.dumps(request))
try:subprocess.run(['gh','api','--method','PUT',f'repos/{repo}/contents/android-update.json','--input','android-feed-write.json'],check=True,stdout=subprocess.DEVNULL)
finally:Path('android-feed-write.json').unlink()
print('Verified Android update feed published; desktop update.json unchanged.')
