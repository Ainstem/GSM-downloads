"""Publish checksummed installers only after independent platform validation."""
import base64,hashlib,json,os,subprocess,urllib.request,time
from pathlib import Path
request=json.loads(Path('desktop-publish-request.json').read_text());version=request['version'];repo='Ainstem/GSM-downloads';tag='v'+version
assert os.environ['GITHUB_REPOSITORY']==repo and version=='0.16.1-alpha'
notes="# GSM 0.16.1 alpha\n\nEvita sondar codificadores de hardware não utilizados pelo Qt Multimedia, que podiam carregar contextos e bibliotecas gráficas desnecessários mesmo na interface econômica. A captura GSR/libobs mantém seus codificadores e a qualidade selecionada.\n\nNo Windows, desativar a captura encerra também o motor libobs e libera seus buffers globais de vídeo e áudio; reativar recria o motor. No Linux, a devolução de páginas livres é repetida após a liberação assíncrona dos decodificadores e a troca de wallpaper, sem polling permanente. Corrige ainda a largura do menu antes de sua janela estar disponível.\n\nPreserva as correções de segmentos internos de dois segundos, áudio misturado compatível mais faixas separadas, temas e sincronização privada de clipes. Sem chat integrado.\n\nO painel continua somando a memória real de todos os processos. O limite total de 100 MB ainda não foi comprovado; biblioteca, reprodução, drivers e captura alteram o consumo. Não há redução silenciosa de qualidade nem mudança dos contadores para aparentar menor RAM.\n"+'\nFonte validada: Linux '+request['candidates']['linux']['source_commit']+'; Windows '+request['candidates']['windows']['source_commit']+'\n'
Path('desktop-release-notes.md').write_text(notes)
Path('release-info.json').write_text(json.dumps({'name':'GSM 0.16.1 alpha','body':notes}))
subprocess.run(['python3','make-manifest.py',version,'installers','release-info.json'],check=True)
files=[Path('installers')/f'GSM-Linux-x86_64-{version}.run',Path('installers')/f'GSM-Setup-{version}.exe',Path('installers')/f'GSM-Linux-Media-Sources-{version}.tar.gz']
def prefix(file):
 with file.open('rb') as stream:return stream.read(2)
assert prefix(files[0])==b'#!' and prefix(files[1])==b'MZ' and prefix(files[2])==b'\x1f\x8b'
assert all(f.stat().st_size>100_000 for f in files)
existing=subprocess.run(['gh','release','view',tag,'--repo',repo],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
assert existing.returncode!=0,'Refusing to replace an existing release'
subprocess.run(['gh','release','create',tag,'--repo',repo,'--draft','--prerelease','--title','GSM 0.16.1 alpha','--notes-file','desktop-release-notes.md','--latest=false'],check=True)
subprocess.run(['gh','release','upload',tag,*map(str,files),'update.json','SHA256SUMS','--repo',repo],check=True)
subprocess.run(['gh','release','edit',tag,'--repo',repo,'--draft=false','--latest=false'],check=True)
for file in files:
 address=f'https://github.com/{repo}/releases/download/{tag}/'+file.name
 for attempt in range(5):
  try:
   with urllib.request.urlopen(urllib.request.Request(address,method='HEAD'),timeout=30):pass
   break
  except Exception:
   if attempt==4:raise
   time.sleep(3)
previous=json.loads(subprocess.check_output(['gh','api',f'repos/{repo}/contents/update.json']))
old=json.loads(base64.b64decode(previous['content']));assert tuple(map(int,old['version'].split('-')[0].split('.')))<tuple(map(int,version.split('-')[0].split('.'))),'Refusing channel downgrade or replacement'
body={'message':'Publish verified desktop 0.16 update channel','sha':previous['sha'],'branch':'main','content':base64.b64encode(Path('update.json').read_bytes()).decode()}
Path('/tmp/gsm-desktop-channel.json').write_text(json.dumps(body))
subprocess.run(['gh','api','--method','PUT',f'repos/{repo}/contents/update.json','--input','/tmp/gsm-desktop-channel.json'],check=True,stdout=subprocess.DEVNULL)
print('Public installers, corresponding media sources, checksums and update feed published')
