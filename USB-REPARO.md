# Reparo USB CDC NCM na base com toque funcional

## Evidência que orientou a correção
A execução 34b5a883337949e98b6b70177caea53f manteve Xfce/toque: 4341 eventos e clique GTK. No USB, rndis_bam.rndis e rndis.rndis não existem no kernel em execução. gsi.rndis existe, mas gsi_bind retorna timeout (-110) esperando IPA. Não é um erro de DHCP ou senha SSH: esses serviços nem chegaram a iniciar.

A configuração EMBUTIDA no kernel real foi extraída por extract-real-usb-config.py, em outputs/instalacao-astro/usb-kernel-real/config.txt. Ela mostra CONFIG_USB_CONFIGFS_NCM=y e CONFIG_USB_CONFIGFS_ACM=y, mas CONFIG_USB_CONFIGFS_RNDIS e CONFIG_USB_CONFIGFS_QCRNDIS desativados. Não usar uma .config de outra árvore de compilação como prova do kernel efetivamente enviado.

## Correção preparada
usb-reparar.sh agora cria ncm.usb0, usando o driver genérico NCM compilado no mesmo kernel. O caminho não usa GSI/IPA. Os descritores foram ajustados para CDC composto e o PID experimental passou de 4e23 para 4e24 para distinguir a tentativa anterior. Não há descritores específicos de RNDIS. Windows 11 oferece UsbNcm.sys/UsbNcm.inf nativos, conforme https://learn.microsoft.com/pt-br/windows-hardware/drivers/usbcon/supported-usb-classes . Reconhecimento efetivo ainda exige validação no aparelho/PC.

A imagem de referência 5f461090967a163fd4c53610fbaf70d463033161cff70f79b20c03fc6faf7ba6 está preservada. A derivação mantém seu kernel, firmware e helper HLT e driver de vídeo. Não foram alteradas as partições do telefone, nem a raiz ext4 existente. O script exige postmarketOS/root, não desconecta outros gadgets e desfaz apenas os próprios serviços/conexão se falhar.

## Operação com Linux ligado

```sh
sh /astro-usb-repair.sh diagnosticar
sh /astro-usb-repair.sh ativar
cat /run/astro-record/usb-reparo.txt
```

A derivação já inclui o script e o executa antes do Xfce. Ele pode ser consultado/ajustado pelo terminal sem desligar. O log registra a etapa exata que falhou. O PC deve ganhar 172.16.42.2/30 via DHCP e conectar por chave a 172.16.42.1:2222 com `wsl -- python3 work/astro-inspection/manutencao.py estado`.

Verificações locais: sintaxe shell, build/hash e comparação do kernel/firmware/helper HLT/vídeo com a base funcional. Essas verificações não comprovam USB físico. Não houve nova inicialização para realizar esta correção. A imagem que já funcionou com toque continua disponível para reversão.

## Correção após coleta edaf2ec4
O primeiro script NCM escrevia dev_addr/host_addr antes da conexão. Neste downstream Motorola, u_ether_configfs.h retorna ENODEV nesse estado, pois f_ncm.c só aloca a rede em ncm_bind. A nova versão não escreve MAC: usa os endereços padrão válidos gerados pelo driver. Leitura de endereços e ifname ocorre depois de conectar ao UDC. Etapas de erro foram separadas para identificar qualquer falha posterior. Nova imagem 3c9e875ec0a121a9ea889d8c3322bddb7d1eb23cff66f9013b9658f42a68cfcf conferida no PC, ainda não iniciada no telefone durante a correção.

## Resultado do kernel corrigido
Execução fb386a45324d48d2bc198dfd9dc64ff5 validou NCM, DHCP e SSH no aparelho com kernel recompilado. Leia KERNEL-NCM.md para a base ativa e o fluxo de manutenção ao vivo. Não continuar tentando ajustes do script anterior nem reinstalar drivers Windows sem nova evidência: a comunicação foi confirmada.
