# Base independente validada — 16/11/2026

Imagem por conteúdo: astro-kernel-ncm-ba4feecd244ce7c93a41dc3cf56bed7da0523425f501498819f4bf9b83a7d420.img. SHA256 ba4feecd244ce7c93a41dc3cf56bed7da0523425f501498819f4bf9b83a7d420. Kernel 4.9.227-perf+, recompilado com GCC AArch64 15.2 usando a configuração extraída do kernel funcional.

## Evidência física e de rede

Execução fb386a45324d48d2bc198dfd9dc64ff5: proprietário confirmou Xfce e toque. Clique GTK e 950 eventos de entrada registrados. Windows reconheceu UsbNcm Host Device; após restaurar DHCP no adaptador dedicado, recebeu 172.16.42.2/30. SSH autenticou por chave a 172.16.42.1:2222, executou comandos e recolheu os logs durante a mesma sessão. O kernel-live.txt coletado não tem Wrong NDP SIGN. network-live.txt registra tráfego de entrada/saída e servidor SSH escutando. DHCP no Windows está Enabled e o endereço tem origem DHCP. A rede principal não foi alterada.

Isso valida inicialização temporária, interface/toque e canal de manutenção. Áudio, Wi-Fi, Bluetooth, hub/SSD, Jellyfin e inicialização permanente continuam exigindo suas próprias verificações nesta compilação. Android permanece como padrão.

## Correções e compatibilidade

- NCM: inicializar ndp_sign no reset e sincronizar ao trocar NCM16/NCM32, preservando CRC.
- Compatibilidade GCC/Clang: duas anotações de otimização presentes no GCC alteravam a descrição de tipos de printk e __stack_chk_fail. Um header aplicado SOMENTE à passagem __GENKSYMS__ desses dois objetos reproduz as descrições do Clang original. CRCs não foram editados e o verificador não foi desabilitado. Comparação das seções executáveis .text antes/depois é idêntica.
- Três módulos de toque mantêm todas as seções ELF e importações compatíveis; foram reassinados com a chave confiada pelo kernel novo. Verificação CMS passou e o certificado foi encontrado dentro do Image.
- DTB, DTBO, second stage e todos os arquivos não-módulo do ramdisk foram preservados em relação à base 3c9e. O helper de firmware HLT permanece ativo.

## Arquivos e retomada

Fontes isoladas: /home/USER/nura/kernel-src-ncm-signature. Objetos: /home/USER/nura/kernel-build-ncm-signature. Fonte original não foi alterada. Patch completo, Image.gz, configuração, Module.symvers e relatórios em outputs/instalacao-astro/ncm-signature-fix. A chave privada de assinatura permanece na área Linux de compilação; não compartilhar.

Não usar o build genérico compilar/compilar-manutencao para esta base: ele usa o kernel antigo e foi bloqueado quando o perfil corrigido está ativo. Para uma alteração do kernel, usar build-ncm-kernel.sh (incremental), package-ncm-kernel.py e validate-packaged-ncm-kernel.py, rever o manifesto e só então selecionar explicitamente a nova candidata. Para alteração futura do ramdisk, adaptar o empacotamento para partir desta imagem e não perder o kernel corrigido. Não reconstruir nada para simples coleta ou execução de comandos.

```powershell
./astro.ps1 verificar
wsl -- python3 work/astro-inspection/manutencao.py estado
wsl -- python3 work/astro-inspection/manutencao.py coletar ID
wsl -- python3 work/astro-inspection/manutencao.py executar 'COMANDO'
wsl -- python3 work/astro-inspection/manutencao.py renovar
wsl -- python3 work/astro-inspection/manutencao.py manter 30
```

O cliente verifica a identidade do servidor e usa chave dedicada. Coletar valida o ID do registro, transfere somente arquivos regulares permitidos e atualiza o resumo local. Nunca pedir transcrição manual de logs enquanto SSH estiver disponível. A lease de manutenção tem cinco minutos por renovação e limite de duas horas da sessão; manter 30 renova por até trinta minutos, respeitando o limite do watchdog.

O teste autorizado já foi realizado uma vez e passou nos critérios acima. Não repetir boot ou instalar por causa deste documento. Instalação permanente exige preparação e autorização apropriadas.
