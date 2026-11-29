"""Publish checksummed installers only after independent platform validation."""
import base64,hashlib,json,os,subprocess,urllib.request,time
from pathlib import Path
request=json.loads(Path('desktop-publish-request.json').read_text());version=request['version'];repo='Ainstem/GSM-downloads';tag='v'+version
assert os.environ['GITHUB_REPOSITORY']==repo and version=='0.15.2-alpha'
notes='''GSM 0.15.2 alpha

Sem chat integrado: o Discord serve somente para mostrar atividade. Compartilhe arquivos arrastando no PC ou pelo painel nativo no Android.
Perfil conectado com nome/foto preservados por conta. Contraste adaptativo para wallpapers claros e controles desativados. Aviso de atualização ao iniciar e ao retornar após longa ausência. Texto adaptativo também no editor e em toda a confirmação da atualização. Correção visual dos presets: prévias de ponta a ponta, cantos arredondados, contorno contínuo e faixa compacta com nome e cores. Cinco presets padrão e pessoais com o mesmo tamanho, conforme o visual aprovado. Restauração completa de cores/fundo. Presets pessoais preservados.
Captura proporcional em Nativo, 480p, 720p, 1080p, 1440p e 2160p, com qualidade e bitrate ajustados ao perfil. Replay Windows em disco por padrão, com migração da preferência antiga na atualização, e conversão de vídeo por software otimizada. Cópias da nuvem podem ser baixadas para a biblioteca do PC, verificadas por SHA-256, sem substituir originais locais.

Validação: testes de interface, captura real no Windows, vídeo decodificado, instalador/atualização, pacote Linux e bibliotecas incluídas. Os números de memória variam conforme sistema, captura e biblioteca; esta versão não promete um teto universal de 100 MB. Como referência, na medição Linux local da base 0.15.0, cerca de 87 MiB proporcionais antes de abrir vídeo e 132 MiB reproduzindo 1080p60; cerca de 103 MiB após ciclos de abrir/fechar. A captura externa é contabilizada separadamente.

Fonte desktop validada: '''+'Linux '+request['candidates']['linux']['source_commit']+'; Windows '+request['candidates']['windows']['source_commit']+'\n'
Path('desktop-release-notes.md').write_text(notes)
Path('release-info.json').write_text(json.dumps({'name':'GSM 0.15.2 alpha','body':notes}))
subprocess.run(['python3','make-manifest.py',version,'installers','release-info.json'],check=True)
files=[Path('installers')/f'GSM-Linux-x86_64-{version}.run',Path('installers')/f'GSM-Setup-{version}.exe',Path('installers')/f'GSM-Linux-Media-Sources-{version}.tar.gz']
def prefix(file):
 with file.open('rb') as stream:return stream.read(2)
assert prefix(files[0])==b'#!' and prefix(files[1])==b'MZ' and prefix(files[2])==b'\x1f\x8b'
assert all(f.stat().st_size>100_000 for f in files)
existing=subprocess.run(['gh','release','view',tag,'--repo',repo],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
assert existing.returncode!=0,'Refusing to replace an existing release'
subprocess.run(['gh','release','create',tag,'--repo',repo,'--draft','--prerelease','--title','GSM 0.15.2 alpha','--notes-file','desktop-release-notes.md','--latest=false'],check=True)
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
old=json.loads(base64.b64decode(previous['content']));assert tuple(map(int,old['version'].split('-')[0].split('.')))<(0,15,2),'Refusing channel downgrade or replacement'
body={'message':'Publish verified desktop 0.15 update channel','sha':previous['sha'],'branch':'main','content':base64.b64encode(Path('update.json').read_bytes()).decode()}
Path('/tmp/gsm-desktop-channel.json').write_text(json.dumps(body))
subprocess.run(['gh','api','--method','PUT',f'repos/{repo}/contents/update.json','--input','/tmp/gsm-desktop-channel.json'],check=True,stdout=subprocess.DEVNULL)
print('Public installers, corresponding media sources, checksums and update feed published')
