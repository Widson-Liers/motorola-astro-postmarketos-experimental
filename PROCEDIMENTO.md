# Procedimento integrado do astro

O assistente executa estas etapas por padrão. O proprietário não precisa escolher comandos. Todos partem da raiz do projeto no PowerShell; astro.ps1 encaminha os argumentos ao Python existente no WSL.

## Etapas

```powershell
./astro.ps1 compilar
./astro.ps1 verificar
./astro.ps1 preparar --hipotese "onde a inicialização para" --mudanca "coleta antecipada" --esperado "kernel-early e última etapa no cartão"
./astro.ps1 testar ID --autorizado
./astro.ps1 coletar ID
./astro.ps1 registrar ID --observacao "resultado físico informado" --proximo "próxima decisão baseada no registro"
./astro.ps1 resumo ID
./astro.ps1 logs ID --tema inicio
./astro.ps1 logs ID --tema toque
./astro.ps1 logs ID --tema video
```

Preparar é local. Antes de testar, o assistente transfere o request e o kit para ASTRODIAG no cartão, preserva os resultados anteriores e confere o hash. A transferência continua explícita; não é feita por preparar. A autorização específica de boot continua necessária para aquela execução; o parâmetro não substitui autorização do proprietário. O wrapper não contém flash, formatação nem mudança de slot. O diagnóstico existente confere aparelho, estado do slot, kit e imagem antes de iniciar em memória.

Compilar monta apenas o ramdisk de diagnóstico atual com o kernel e a raiz já existentes. Compara hashes das fontes e dependências; reutiliza uma imagem cujo hash ainda corresponde ao manifesto quando nada mudou. Não recompila o kernel ou o rootfs. Uma futura mudança de kernel precisa de uma etapa própria que atualize e confira seus módulos e o conteúdo da imagem; não chamar export de uma imagem antiga e assumir que foi atualizada.

O manifesto outputs/instalacao-astro/active-image.json seleciona a imagem por nome e SHA256. As imagens geradas têm nome por conteúdo; a compilação anterior de nome fixo é preservada em pipeline antes do build. Os recibos pipeline/*.json registram hashes de entradas e o log completo. AMBIENTE.txt, quando disponível, integra a identificação de fontes e versões já existentes. Não há atualização ou clonagem automática de repositórios; mudar fontes requer registrar a revisão e gerar novo manifesto.

Cada preparação produz execucao.json com hipótese, mudança, evidência esperada e imagem exata. Testar recusa manifesto diferente da preparação e o diagnóstico recusa reutilizar uma execução iniciada. Coletar, resumo e registrar escrevem resumo.md por ID e substituem apenas o bloco automático no início de ESTADO.md. O restante do histórico é preservado. Os resumos distinguem observação do usuário e evidência dos processos. Logs completos permanecem no PC; a consulta temática imprime até 50 linhas, limitadas em tamanho.

Começar sempre pelo bloco automático de ESTADO.md; abrir só o resumo e os trechos pertinentes. Não repetir uma inicialização sem mudança ou evidência nova a obter. A instalação definitiva é uma etapa posterior, com autorização própria.

Para manter uma sessão aberta para ajustes, usar a variante compilar-manutencao e seguir MANUTENCAO.md. A preparação é local. Nesta variante o comando testar apenas envia o boot; a conexão SSH deve ser confirmada separadamente. Não confundir boot aceito com sistema disponível.
