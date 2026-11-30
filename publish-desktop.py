"""Publish checksummed installers only after independent platform validation."""
import base64,hashlib,json,os,subprocess,urllib.request,time
from pathlib import Path
request=json.loads(Path('desktop-publish-request.json').read_text());version=request['version'];repo='Ainstem/GSM-downloads';tag='v'+version
assert os.environ['GITHUB_REPOSITORY']==repo and version=='0.16.2-alpha'
notes="# GSM 0.16.2 alpha\n\nA seção Conta usa o perfil da conta conectada, incluindo nome, foto e alterações salvas por conta. Remove o painel de atividade: a presença fica ativa para a conta Discord conectada e pode ser ocultada nas configurações do próprio Discord.\n\nNotificações WAV usam saída nativa leve (Windows/PulseAudio), mantendo amostragem, canais e volume. Qt Multimedia continua como alternativa quando a saída nativa não está disponível. Evita carregar o backend de vídeo apenas para tocar o som de salvamento. Teste isolado Linux com saída PulseAudio: RSS de 36.656 para 20.364 KiB; isso não representa a memória total do aplicativo.\n\nGalerias ocultas deixam de manter os cartões. A prévia de prints decodifica para o tamanho exibido e libera a imagem ao fechar, sem alterar o arquivo original. No Windows, os módulos de encoder NVIDIA/Intel só são sondados quando há uma GPU correspondente; computadores híbridos e falhas de enumeração preservam a compatibilidade. O mixer de áudio Linux utiliza um único worker por grafo, sem alterar amostras, timestamps ou encoder.\n\nResolução, FPS, bitrate e buffers de captura permanecem configurados pelo usuário. O painel mantém a soma RSS de todos os processos. A meta total de 100–150 MB com replay ativo ainda não foi demonstrada no hardware do usuário; a captura anterior sozinha consumia cerca de 190 MiB, dos quais aproximadamente 107 MiB eram Mesa/LLVM. Não há garantia de teto universal.\n"+'\nFonte validada: Linux '+request['candidates']['linux']['source_commit']+'; Windows '+request['candidates']['windows']['source_commit']+'\n'
Path('desktop-release-notes.md').write_text(notes)
Path('release-info.json').write_text(json.dumps({'name':'GSM 0.16.2 alpha','body':notes}))
subprocess.run(['python3','make-manifest.py',version,'installers','release-info.json'],check=True)
files=[Path('installers')/f'GSM-Linux-x86_64-{version}.run',Path('installers')/f'GSM-Setup-{version}.exe',Path('installers')/f'GSM-Linux-Media-Sources-{version}.tar.gz']
def prefix(file):
 with file.open('rb') as stream:return stream.read(2)
assert prefix(files[0])==b'#!' and prefix(files[1])==b'MZ' and prefix(files[2])==b'\x1f\x8b'
assert all(f.stat().st_size>100_000 for f in files)
existing=subprocess.run(['gh','release','view',tag,'--repo',repo],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
assert existing.returncode!=0,'Refusing to replace an existing release'
subprocess.run(['gh','release','create',tag,'--repo',repo,'--draft','--prerelease','--title','GSM 0.16.2 alpha','--notes-file','desktop-release-notes.md','--latest=false'],check=True)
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
