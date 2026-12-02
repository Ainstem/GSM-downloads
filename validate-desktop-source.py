"""Portable pre-build version binding (works in Bash and Windows PowerShell)."""
import json,os,re
from pathlib import Path
request=json.loads(Path(os.environ['GSM_DESKTOP_REQUEST_FILE']).read_text())
assert re.fullmatch('[a-f0-9]{40}',request['source_commit'])
assert re.fullmatch('[a-f0-9]{64}',request['source_sha256'])
cmake=Path('source/CMakeLists.txt').read_text()
version=re.search(r'project\(GSM\s+VERSION\s+(\d+\.\d+\.\d+)',cmake)
assert version and version[1]+'-alpha'==request['version'],'Pinned desktop source version/request mismatch'
print('Verified pinned desktop source version:',request['version'])
