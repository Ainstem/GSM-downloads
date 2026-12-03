# GSM — downloads e atualizações

O GSM é um aplicativo de replay e clipes para Linux, Windows, Android e iPhone. Este repositório contém os canais públicos de distribuição. Os pacotes incluem os avisos de licença e fontes correspondentes.

Versões disponíveis: [PC 0.16.3 alpha](https://github.com/Ainstem/GSM-downloads/releases/tag/v0.16.3-alpha), [Android 0.7.1 alpha](https://github.com/Ainstem/GSM-downloads/releases/tag/android-v0.7.1-alpha) e [iPhone 0.7.1 teste 3](https://github.com/Ainstem/GSM-downloads/releases/tag/ios-v0.7.1-test.3).

## Instalar

Baixe o instalador da sua plataforma na página [Releases](https://github.com/Ainstem/GSM-downloads/releases).

Linux: execute `bash GSM-Linux-x86_64-0.16.3-alpha.run`. O pacote inclui o motor de captura e as ferramentas de vídeo; não exige instalação manual de GSR/FFmpeg. Drivers e autorização de compartilhamento de tela continuam sendo fornecidos pelo sistema. Depois abra pelo menu ou execute `GSM` em um novo terminal.

Windows: execute `GSM-Setup-0.16.3-alpha.exe` e siga o instalador.

## Celular

**Android:** baixe [GSM-Android-0.7.1-alpha.apk](https://github.com/Ainstem/GSM-downloads/releases/download/android-v0.7.1-alpha/GSM-Android-0.7.1-alpha.apk) e instale por cima da versão anterior. O certificado de assinatura foi preservado. O app também consulta o canal próprio em **Sobre e atualizações**.

**iPhone:** baixe [GSM-iPhone-0.7.1-test.ipa](https://github.com/Ainstem/GSM-downloads/releases/download/ios-v0.7.1-test.3/GSM-iPhone-0.7.1-test.ipa) e atualize pelo mesmo SideStore/AltStore e conta Apple, mantendo as duas extensões. O IPA exige reassinatura e não instala diretamente pelo Safari. A assinatura gratuita normalmente precisa ser renovada a cada sete dias. Consulte as instruções anexadas à Release.

O replay móvel usa captura temporária e continua sujeito à autorização e ao indicador do sistema. Áudio de chamadas e conteúdo protegido podem não ser disponibilizados. Na 0.7.1, as novas capturas mantêm o formato inicial: a imagem gira dentro dele ao virar o aparelho, e quem assistir vira o celular para vê-la deitada. O salvamento copia o vídeo já comprimido, sem outra conversão de vídeo. No Android, a recuperação de um clipe antigo não bloqueia novos replays. O som confirma o arquivo finalizado.

A personalização mobile agora permite escolher qualquer cor por HSV ou HEX e ajustar a aparência com controles contínuos. Fotos de fundo e presets usam referências ao armazenamento do app para sobreviver à troca de diretório em uma atualização. Instale por cima da versão anterior: desinstalar pode apagar os arquivos locais. O botão de captura de print foi retirado; imagens importadas continuam disponíveis.

## Atualizar

A partir da 0.5, o app verifica atualizações ao abrir e mostra um aviso central com as novidades da versão e a confirmação para **Atualizar**. Nas configurações, **Buscar atualizações** consulta as versões sem instalar. No Linux também é possível executar `GSM update`.

Quem usa 0.3/0.4 precisa executar o primeiro instalador uma vez para receber o atualizador. Clips e configurações não são apagados.

## Publicar uma versão — mantenedor

1. No build validado de `Ainstem/GSM`, use os instaladores Linux/Windows e fontes correspondentes disponíveis nos artifacts ou no rascunho privado de validação. Confira os hashes registrados no build.
2. [Crie uma Release](https://github.com/Ainstem/GSM-downloads/releases/new) com a tag `v0.16.3-alpha` (ou a versão correspondente).
3. Anexe os arquivos **GSM-Linux-x86_64-0.16.3-alpha.run** e **GSM-Setup-0.16.3-alpha.exe**. Anexe também **GSM-Linux-Media-Sources-0.16.3-alpha.tar.gz**, que oferece as fontes correspondentes. Os três arquivos devem estar anexados antes de publicar.
4. Publique a Release. O workflow **Publish update channel** calcula SHA-256, publica `update.json` e `SHA256SUMS` na Release e atualiza o manifesto público em `main`.
5. Confira o resultado em Actions. Somente depois os apps recebem o aviso. Não precisa criar tokens pessoais.

Para repetir a geração de uma Release já publicada, execute o workflow manualmente informando a tag. Nunca envie uma versão cujo número seja menor que a versão já publicada no canal.

Canal consultado pelos apps: https://raw.githubusercontent.com/Ainstem/GSM-downloads/main/update.json . Antes da primeira Release, o atualizador informa que o canal ainda não foi publicado. Não há uma atualização disponível só por este repositório existir.
