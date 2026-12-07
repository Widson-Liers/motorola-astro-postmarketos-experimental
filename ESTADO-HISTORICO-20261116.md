# Retomada do projeto Motorola One Fusion

**3b59bcd1, módulos na ordem corrigida.** Xfce visível, modo 60 Hz aceito, janela GTK mapeada. O Himax registrou event2 e o leitor abriu o dispositivo. Clique não confirmado. Aos 66 s a operação de firmware Himax 0f retornou -11. A imagem oferece hlt_Himax_firmware.bin, e o módulo contém tanto esse padrão com fornecedor quanto o nome genérico Himax_firmware.bin. Não há confirmação de qual nome foi pedido. A revisão astro-himax-firmware-ram expõe o mesmo arquivo também pelo nome genérico para o painel HLT identificado. Requer teste físico autorizado.

**587c9d16, registros recolhidos.** SetCrtc teve sucesso, Xfce e janela GTK foram iniciados, mas nenhum dispositivo de toque apareceu em 60 s. O usuário não viu a janela. Aos 14,79 s o kernel registrou falha no teste de estado do painel (PANEL_DEAD). O início experimental carregava Novatek antes do Himax e o módulo principal antes do módulo específico. Preparada imagem astro-himax-order-ram com os três módulos na ordem relativa da recuperação funcional (HX83102D, Himax principal, Novatek) e registro individual de carregamento. Não validada fisicamente. Verificar separadamente registro de entrada e estabilidade do painel.

**Coleta concluída, execução 700bae78.** SetCrtc retornou zero com o modo original DSI 720×1600 a 60 Hz e status confirmou Xfce panel running. Nenhum clique registrado. O diagnóstico anterior procurava o dispositivo de toque apenas uma vez e deixava os erros da janela e do leitor em RAM. Revisão astro-himax-touch-ram aguarda até 60 s pelo Himax em paralelo, apresenta a janela em primeiro plano e preserva touch.txt e window.txt no cartão. Ainda não testada fisicamente.

**700bae78, Xfce nativo visível no aparelho.** Com xorg-connector-mode.patch, o usuário confirmou o Xfce na tela física, mas a janela de teste ou o toque não funcionou. A revisão utiliza o modo completo anunciado pelo conector quando há correspondência única de timings. A bancada passou e o boot foi temporário. Após o prazo o PC ainda não detectou o telefone; recolher status, xorg e gdb com `diagnostico.py coletar 700bae783bee4df7beae9abc337a1787` quando o Android retornar. Confirmar separadamente a apresentação da janela, registro do dispositivo Himax e entrega de eventos antes de instalar.

**Resultado físico f4df921d.** AddFB aceitou 720×1600, XR24 legado, pitch 2944, fb 160. SetCrtc devolveu EINVAL (22) com CRTC 101, conector 26, clock 77760, flags 0 e nome vazio. O monitor virtual também aceitou um nome vazio, portanto isso sozinho não prova a causa. O backend DRM da recuperação copia o modo completo anunciado pelo conector; o Xorg reconstrói os campos. Próximo teste discriminante: comparar o modo anunciado com o solicitado e testar o modo original no mesmo conector, CRTC e framebuffer, caso os timings correspondam. Não atribuir a falha à cor somente porque os formatos diferem.

**Rastreamento DRM preparado.** Driver e imagem temporária conferidos. Na GPU virtual o registro mostrou AddFB XR24 legado, pitch 2880, seguido de SetCrtc, ambos com retorno zero e saída 720×1600. Evidência em outputs/instalacao-astro/xorg-himax/qemu-drm-trace.log. Execução f4df921d251e4a38a3bf7da9902850ee preparada no cartão. A próxima partida temporária deve coletar os retornos correspondentes no painel físico para localizar o erro.

**Observação física do teste 7cb5a0ea:** o usuário viu somente tela preta/logotipo/carga, sem a janela GTK. Toque ainda sem avaliação. Xorg 21.1.23 registra o erro ao retornar de drmmode_crtc_set_mode (drmmode_display.c:1587); a mensagem não individualiza a operação DRM. O binário libminuitwrp.so usado anteriormente contém XBGR8888 no backend DRM, que usa drmModeAddFB2. O log do Xorg informa profundidade 24 e 32 bits por pixel, insuficientes para identificar o formato DRM. Próxima alteração: distinguir em log a obtenção do framebuffer e a aplicação do modo, registrando formato, conector e CRTC antes de escolher uma correção.

**Teste físico 7cb5a0ea.** O Motorola voltou automaticamente ao Android. A raiz interna foi usada somente para leitura. O registro confirma o SHA-256 do driver corrigido na camada RAM, carregamento pelo Xorg e resposta RandR com DSI-1 em 720×1600. O SIGSEGV anterior não reapareceu. O Xorg também registrou `failed to set mode: Invalid argument` aos 6,624 s; a resposta RandR sozinha não confirma imagem física. O cartão não registrou toque no botão GTK. Antes de repetir o teste, confrontar a observação física com a falha na aplicação do modo DRM.

**Driver ARM64 compilado e verificado em 16/11.** Binário pronto em `outputs/instalacao-astro/xorg-himax/modesetting_drv.so` (SHA-256 `67da86f41c725189ec597bd6b4fc29ca9b74b6fbdbb0fdde7de3e8085ab5470b`). Fonte Xorg 21.1.23 conferido com SHA-512 da receita Alpine 21.1.23-r0. A função corrigida passou no teste de propriedade ausente, gravação de propriedade válida e rejeição de formato incorreto. Em ARM64/QEMU com virtio-gpu, o Xorg original iniciou a 720×1600 com o mesmo binário e respondeu à consulta das propriedades do conector. A bancada cobre vídeo 2D; toque e aceleração não foram validados. Próximo teste: inserir o módulo no ambiente temporário em RAM e verificar o painel físico, mantendo o Android padrão. Nenhuma operação no Motorola nesta etapa.

**Diagnóstico físico 10b39bdf.** Registro coletado do cartão após o retorno ao Android. O Xorg 21.1.23 caiu em drmmode_output_set_property, drmmode_display.c:2965, ao ler p->atoms[0], durante o callback de criação das propriedades de saída. Fonte oficial e pilha coincidem. Correção de fonte em work/astro-inspection/xorg-modesetting-properties.patch, conferida com git apply --check na tag xorg-server-21.1.23. Próxima etapa: compilar o módulo para Alpine aarch64 com a mesma ABI, validar na bancada e só então propor uma inicialização temporária. Ainda não testado no telefone.

**Resultado do diagnóstico 2226a491.** O telefone aceitou o boot em RAM, executou o init experimental e reiniciou aos 7,63 s. Voltou automaticamente ao Android no slot B. Nenhum relatório no cartão; o último marcador no kernel foi initializing. Evidência em `outputs/instalacao-astro/testes/2226a491e2a544d3acf03ffa3c04d616/kernel.txt`. A imagem revisada valida o controlador SD pelo caminho físico observado no aparelho e registra no kernel as etapas e erros de montagem. A causa exata da parada anterior permanece indeterminada. A revisão precisa de um novo teste autorizado.

**Preparação nativa em 16/11.** Configuração real do painel e toque copiada em `work/astro-inspection/himax-xt2073-2`. Os módulos Himax estão ativos, mas fb0 é virtual (640×400); o programa de painel da sessão funcional requer libminuitwrp.so e o carregador do Android. No teste independente o Xorg detecta DSI-1 em 720×1600 e registra SIGSEGV em endereço zero. Kit do depurador já gravado e conferido no cartão de 32 GB para a execução `2226a491e2a544d3acf03ffa3c04d616`. Aguardar autorização do reinício específico.

**16/11, variante física identificada.** O usuário abriu o gerenciador de arquivos pelo toque no Xfce do microSD. Na sessão em execução, a linha do kernel indica `dsi_hlt_hx83102d_video_display:config0` e a entrada se identifica como `himax-touchscreen`. A [ficha do astro na Nura](https://wiki.nura.eco/wiki/Motorola_One_Fusion_%28motorola-astro%29) documenta suporte gráfico apenas para DJN-Novatek no port comunitário e informa que Holitech-Himax ainda precisa de suporte. Para a instalação interna funcional, priorizar o caminho gráfico já validado neste aparelho e a confirmação de início bem-sucedido no slot B. Para um port independente, investigar o painel HX83102D e o toque correspondente. A falha registrada do Xorg em nosso kernel é uma questão distinta. O método da wiki que substitui userdata apaga também a instalação em /data; depende de um pacote próprio do aparelho e autorização para a gravação.

**16/11, teste físico pelo microSD de 32 GB.** Inicialização temporária autorizada; Android continua padrão no slot B. No Motorola, o Xfce e o processo do painel estavam ativos, e o loop da raiz ext4 apontou para `/tmp/jelly-cartao/PMOS-ASTRO-32/postmarketos.ext4`, no cartão FAT32. O postmarketOS é v25.12 com componentes de recuperação. A cópia inicial de 3 GiB foi conferida no PC e no cartão (SHA-256 `319bd69ec9f72ac154cb71b935af470304e834504e76c954fb3a3cd56aa0ad22`). Jellyfin exigiu 2 GiB livres. Após ampliar o arquivo do cartão para 3968 MiB, sobraram 2,4 GiB e o serviço respondeu `Healthy` via HTTP local. Clipe em `Jellyfin-Teste/Teste-Motorola.mp4`. A imagem temporária no PC preparada para a próxima partida com ambos os tamanhos é `astro-desktop-sd-ram.img`, SHA-256 `28a4c61f12a26d6a406cbc7d05592c4acd2b1a031c130408d079b02e286a3ca0`; essa revisão ainda não teve um segundo boot físico. O hash inicial da raiz não se aplica à cópia gravável depois do uso. Próxima verificação do usuário: tela e toque no Xfce desta sessão.

**Última confirmação física, 15/11/2026.** Motorola One Fusion XT2073-2 (astro), Android 11 RETBR RPLS31.Q2-63-10-2-9 como sistema padrão no slot B. O usuário confirmou a tela do Android após restaurar o boot original. Em 16/11, foi preparada no PC a automação abaixo.

- O Xfce, toque, áudio, Ethernet do hub e Jellyfin funcionaram na instalação que usa componentes do TWRP. O backup dessa instalação é `outputs/instalacao-astro/postmarketos-xfce-jellyfin-20261115.ext4`, SHA-256 `ec34cd10e569b20de8b80d1392a711eda44c38a6c629d657e154c05debbe1b94`.
- No boot independente, o telefone montou o Linux e chegou ao PID 1. O Xorg 21.1.23-r0 caiu com SIGSEGV mesmo usando apenas DSI-1 em 720 × 1600. Evidência física em `outputs/instalacao-astro/registro-teste-dsi-unico.txt`. A janela exibida na bancada e o ponto de parada em ScreenInit foram resultados do emulador.
- Um ensaio anterior esgotou as tentativas do slot B. O slot foi recuperado, marcado como bem-sucedido e depois voltou ao boot original do Android. A próxima execução consulta novamente o estado do bootloader. A imagem original conferida está em `work/astro-inspection/stock-boot-control.img`.

**Única pergunta do próximo teste:** em qual função o Xorg recebe SIGSEGV no Motorola? Para retomá-lo, ler este arquivo e o resumo do teste mais recente. Abrir o registro completo apenas se o resumo não responder à pergunta.

## Fluxo pelo PC

Execute na pasta deste projeto, no PowerShell. O comando usa o Python do WSL e as ferramentas USB do Windows. A verificação padrão é local.

```powershell
wsl -- python3 work/astro-inspection/diagnostico.py verificar
wsl -- python3 work/astro-inspection/diagnostico.py preparar
```

`preparar` cria um ID e a pasta `outputs/instalacao-astro/testes/ID/ASTRODIAG` no PC. Para um teste autorizado, copie essa pasta para a raiz do microSD FAT32, mantendo os demais arquivos do cartão. Se já houver ASTRODIAG no cartão, recolha o resultado anterior e guarde a pasta anterior com outro nome. O kit usa cerca de 35 MB. Recoloque o cartão no Motorola, desbloqueie o Android e conecte o cabo USB. Substitua ID pelo valor impresso.

```powershell
wsl -- python3 work/astro-inspection/diagnostico.py testar ID --autorizado
```

Esse comando exige autorização específica para reiniciar. Confere modelo, imagem, kit, cartão e slot, executa apenas boot temporário e aguarda o Android voltar. A raiz do postmarketOS é aberta em leitura. O diagnóstico cria uma pasta exclusiva no microSD e grava as etapas, a saída completa do depurador e, quando disponível, o log do Xorg. Uma interrupção antes da montagem do cartão pode deixar o teste sem registro.

Depois do retorno, a coleta é automática se o Android permitir ler o cartão. Se o cabo cair ou o Android estiver bloqueado, desbloqueie e use `coletar` com o mesmo ID. Em Recovery, preserve o cartão; a coleta também funciona pelo leitor do PC. Exemplo para um cartão na unidade E:

```powershell
wsl -- python3 work/astro-inspection/diagnostico.py coletar ID
wsl -- python3 work/astro-inspection/diagnostico.py coletar ID --cartao /mnt/e/ASTRODIAG
wsl -- python3 work/astro-inspection/diagnostico.py resumo ID
```

Os arquivos completos ficam na pasta do ID no PC. O resumo mostra o sinal e até três quadros da pilha, ou a última etapa disponível. O script não formata o cartão, não altera o slot e não executa flash.
