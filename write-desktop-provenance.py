"""Record validated installer bytes from the source-bound platform build."""
import argparse, hashlib, json, os, platform, re
from pathlib import Path

def digest(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):value.update(block)
    return value.hexdigest()

def expected_files(version,system):
    if not re.fullmatch(r'\d+\.\d+\.\d+-alpha',version):raise ValueError('Invalid desktop version')
    return ([f'dist/GSM-Linux-x86_64-{version}.run',f'dist/GSM-Linux-Media-Sources-{version}.tar.gz']
            if system=='linux' else [f'dist-installer/GSM-Setup-{version}.exe'])

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--platform',choices=['linux','windows'],required=True)
    parser.add_argument('--request',required=True);parser.add_argument('--root',default='.')
    parser.add_argument('--out',required=True);args=parser.parse_args()
    request=json.loads(Path(args.request).read_text());root=Path(args.root)
    assert platform.system()=={'linux':'Linux','windows':'Windows'}[args.platform]
    cmake=(root/'CMakeLists.txt').read_text()
    compiled=re.search(r'project\(GSM\s+VERSION\s+(\d+\.\d+\.\d+)',cmake)
    assert compiled and compiled[1]+'-alpha'==request['version'],'Source version/request mismatch'
    records={}
    for relative in expected_files(request['version'],args.platform):
        path=root/relative;assert path.is_file() and path.stat().st_size>100_000
        records[path.name]={'sha256':digest(path),'size':path.stat().st_size}
    result={'platform':args.platform,'version':request['version'],'source_commit':request['source_commit'],
            'source_sha256':request['source_sha256'],'build_run_id':int(os.environ['GITHUB_RUN_ID']),
            'build_request_commit':os.environ['GITHUB_SHA'],'artifact_files':records}
    Path(args.out).write_text(json.dumps(result,indent=2)+'\n')
    print('Recorded source-bound validated desktop artifacts:',args.platform,', '.join(records))
if __name__=='__main__':main()
