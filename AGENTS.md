# Testes do Motorola One Fusion

Em todo teste ou reteste, adote por padrão o procedimento econômico de `ESTADO.md`. O usuário delegou a escolha e a execução das etapas de rotina. Comece pelo estado registrado e pelo resumo da última execução pertinente. Consulte apenas os trechos de log necessários para decidir o próximo passo.

Use `work/astro-inspection/diagnostico.py` para o diagnóstico de inicialização. Antes de repetir um teste, identifique o que mudou ou que evidência faltou. Reaproveite resultados válidos e registre em `ESTADO.md` o resultado novo e o próximo passo. Informe ao usuário brevemente o resultado e peça sua intervenção apenas quando uma ação física ou autorização específica for necessária. Respeite o alcance das autorizações já concedidas e a escolha do Android como sistema padrão.

A entrada de rotina integrada é astro.ps1 (work/astro-inspection/projeto.py), documentada em PROCEDIMENTO.md. Ela utiliza diagnostico.py para verificar, iniciar e recolher o diagnóstico. Preferir suas etapas e o bloco automático no início de ESTADO.md. Compilar reaproveita artefatos por hash; preparar exige hipótese, mudança e evidência esperada; registrar guarda observação física e próximo passo. Não reconstruir kernel/rootfs para alterações apenas no ramdisk.


Para registros do aparelho, preferir coleta automática pelo PC após retorno ao Android. Não pedir transcrição manual de logs pelo proprietário; solicitar apenas ações físicas necessárias, como reiniciar e desbloquear. Diagnóstico ao vivo só deve depender de entrada manual curta quando não houver alternativa e o proprietário concordar.

