# Sessão nativa de manutenção por USB

Preparada separadamente da imagem de diagnóstico curta. Não instala partições nem altera o Android padrão. Ainda requer confirmação física de rede USB, autenticação SSH, Xfce e retorno no aparelho.

## Preparação e início

O kit é montado por prepare-maintenance.sh usando pacotes ARM64 dos repositórios assinados Alpine 3.23. Há chave de cliente exclusiva e identidade do servidor em outputs/instalacao-astro/maintenance/keys. Essa pasta é privada, ignorada pelo Git; não enviar suas chaves a outra IA. O cliente verifica a identidade do servidor previamente gerada, sem aceitar identidades desconhecidas.

```powershell
wsl -u root -- sh work/astro-inspection/prepare-maintenance.sh
./astro.ps1 compilar-manutencao
./astro.ps1 verificar
./astro.ps1 preparar --hipotese "acesso ao Linux independente da interface" --mudanca "SSH USB antes do Xorg" --esperado "SSH autenticado e eventos consultáveis na mesma sessão"
```

Transferir request/kit ao cartão conforme PROCEDIMENTO.md e autorizar uma partida temporária antes de executar testar ID --autorizado. Na modalidade de manutenção, testar termina após o boot ser aceito; isso NÃO comprova que SSH ou o Linux iniciou. A coleta pelo Android é feita depois do retorno, com o mesmo ID.

## Conexão e trabalho na mesma sessão

O telefone oferece CDC NCM pelo USB, DHCP restrito à interface e SSH em 172.16.42.1:2222. O PC deve receber 172.16.42.2/30. Nenhuma rota padrão ou DNS é fornecida. Se o Windows não reconhecer a interface, conferir adaptador/driver e maintenance.txt antes de alterar a imagem. O suporte do kernel e a criação de configfs ainda precisam de confirmação física.

```powershell
wsl -- python3 work/astro-inspection/manutencao.py estado
wsl -- python3 work/astro-inspection/manutencao.py renovar
wsl -- python3 work/astro-inspection/manutencao.py executar 'cat /proc/interrupts'
wsl -- python3 work/astro-inspection/manutencao.py executar 'cat /run/astro-record/raw-touch.txt'
wsl -- python3 work/astro-inspection/manutencao.py voltar-android
```

Cada conexão autenticada pelo cliente renova a sessão por cinco minutos, com limite absoluto de duas horas. Comandos muito demorados exigem renovar em outra conexão. Antes de entrar no PID 1 Linux continua valendo o watchdog inicial de três minutos; a substituição só é feita quando o novo watchdog abre o controle de reinício. Se a imagem falhar antes desse ponto, acesso remoto não estará disponível. O retorno programado também requer validação no telefone e pode exigir intervenção física se o kernel travar.

Configurações e alterações remotas são feitas na camada de RAM da raiz somente leitura. Reiniciar perde esses ajustes; guardar os comandos e a correção no PC antes de retornar. O cliente não oferece interface de gravação de partições. Seus comandos arbitrários executam como root, portanto a operação deve respeitar a autorização vigente e evitar alterações em armazenamento persistente.

## Evidência e próximo diagnóstico

Confirmar SSH primeiro. Depois registrar eventos Himax e IRQ enquanto o usuário toca; comparar com a recuperação funcional. Só então ajustar o tradutor de toque ou a inicialização do controlador conforme os registros. Não alterar novamente o modo DRM já validado para investigar entrada. Ler maintenance.txt, kernel-early.txt e status.txt se a sessão não abrir; isso ainda não cobre falhas anteriores à montagem do cartão.

Referências usadas: https://docs.kernel.org/usb/gadget_configfs.html e configuração USB original do Motorola preservada em work/astro-inspection/android-init.qcom.usb.rc.

