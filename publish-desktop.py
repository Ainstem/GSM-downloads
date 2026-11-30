"""Publish checksummed installers only after independent platform validation."""
import base64,hashlib,json,os,subprocess,urllib.request,time
from pathlib import Path
request=json.loads(Path('desktop-publish-request.json').read_text());version=request['version'];repo='Ainstem/GSM-downloads';tag='v'+version
assert os.environ['GITHUB_REPOSITORY']==repo and version=='0.16.0-alpha'
notes='# GSM 0.16.0 alpha / Android 0.5.0 alpha\n\nCorrige a descoberta indevida de segmentos temporários de dois segundos no Windows: o buffer usa a pasta temporária do sistema e a biblioteca ignora buffers antigos sem apagar arquivos do usuário.\n\nNo modo de áudio separado do Windows, a primeira faixa contém sistema e microfone para players como o Discord. As duas faixas individuais são preservadas; o editor usa as individuais sem duplicar a mistura.\n\nOs presets usam o mesmo menu contextual das outras seções. Miniaturas arredondadas usam pintura nativa, sem máscaras/efeitos individuais. O painel mostra RAM total do GSM, incluindo captura e auxiliares; a decomposição não exclui memória do total.\n\nAndroid: replay de 15/30/60 segundos e 3/5/10 minutos em disco, gravação com validação das capacidades do encoder, buffers reutilizados, IO agrupado e integridade por streaming nativo. O arquivo capturado é movido, não duplicado; falhas de indexação restauram o original. Clipes salvos fora do app são recuperados na conta que iniciou a captura. Controle flutuante opcional, móvel/recolhível com ícone GSM, pausar/ativar replay, salvar e gravar tela; exige autorização do Android. Som após o salvamento. Textos, botões e navegação com medidas naturais e espaçamento corrigido.\n\nA captura comum de áudio Android abrange os usos MEDIA/GAME/UNKNOWN permitidos pela origem. Chamadas de voz e capturas privilegiadas de fabricantes não são equivalentes. Silenciamento de microfone pelo sistema é informado. Não há garantia de capturar chamadas Discord em todos os aparelhos.\n\nMemória: as otimizações não demonstram um teto universal de 100 MB com captura ativa. Medição local isolada Linux: RSS ~87 MiB parado, sem captura; biblioteca e vídeo ultrapassam esse valor. Não reduzimos resolução/FPS silenciosamente nem alteramos contadores para aparentar menor consumo.\n'+'\nFonte desktop validada: Linux '+request['candidates']['linux']['source_commit']+'; Windows '+request['candidates']['windows']['source_commit']+'\n'
Path('desktop-release-notes.md').write_text(notes)
Path('release-info.json').write_text(json.dumps({'name':'GSM 0.16.0 alpha','body':notes}))
subprocess.run(['python3','make-manifest.py',version,'installers','release-info.json'],check=True)
files=[Path('installers')/f'GSM-Linux-x86_64-{version}.run',Path('installers')/f'GSM-Setup-{version}.exe',Path('installers')/f'GSM-Linux-Media-Sources-{version}.tar.gz']
def prefix(file):
 with file.open('rb') as stream:return stream.read(2)
assert prefix(files[0])==b'#!' and prefix(files[1])==b'MZ' and prefix(files[2])==b'\x1f\x8b'
assert all(f.stat().st_size>100_000 for f in files)
existing=subprocess.run(['gh','release','view',tag,'--repo',repo],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
assert existing.returncode!=0,'Refusing to replace an existing release'
subprocess.run(['gh','release','create',tag,'--repo',repo,'--draft','--prerelease','--title','GSM 0.16.0 alpha','--notes-file','desktop-release-notes.md','--latest=false'],check=True)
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
