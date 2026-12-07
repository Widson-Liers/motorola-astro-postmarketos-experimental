# Revisão do port astro — 16/11/2026

## Conclusão
O projeto não está parado na montagem do Linux: o PID 1 e o Xfce nativos já executaram e houve confirmação visual física. O ponto ainda aberto é a cadeia de entrada. Não há evidência suficiente para atribuir a falha atual exclusivamente ao firmware, ao kernel ou ao Xorg.

## Reconstrução das etapas
1. Boot stock em memória funcionou; remontagem alterada não reproduziu o controle. Depois houve diagnóstico por vibração: isso provou execução de código, não vídeo nem toque.
2. A sessão com componentes de recuperação chegou a Xfce, toque, teclado, rede, som, vídeo e Jellyfin confirmados pelo proprietário. É o controle funcional do hardware.
3. A gravação de boot chegou a iniciar essa sessão internamente. Não equivale ao port independente: ainda dependia dos componentes de recuperação. Android foi restaurado como padrão por escolha do proprietário.
4. No caminho independente a raiz interna montou e o Linux virou PID 1. GDB identificou falha de propriedades do Xorg; patch resolveu aquela queda nos registros posteriores.
5. A criação do framebuffer passou, mas SetCrtc retornava EINVAL. Preservar o modo completo anunciado pelo conector levou ao Xfce visível (700bae78). Este resultado deve ser preservado.
6. Na execução 587c9d16 não surgiu touchscreen e houve PANEL_DEAD. A mudança de ordem dos módulos precedeu o registro de event2 em 3b59bcd1. Isso é associação observada, não prova de causalidade isolada.
7. Em 3b59bcd1 houve erro -11 na operação Himax 0f. Foram oferecidos nomes de firmware com e sem fornecedor.
8. Em 56a3a343 os módulos carregaram, event2 abriu e a janela GTK foi mapeada. Os arquivos recolhidos não incluem kernel.txt. Portanto a ausência de -11 em arquivos do Xorg NÃO comprova que a operação de firmware passou. Clique físico permanece não confirmado. Android retornou.

## Diferença decisiva entre os dois caminhos
A sessão de recuperação preserva sua inicialização de hardware. A sessão nativa monta os dispositivos e carrega módulos por conta própria. O Xorg nativo desliga AutoAddDevices e utiliza /touch.py para transformar eventos do Linux em mouse via XTest; portanto libinput não é atualmente o caminho principal de entrada. O leitor herdado assume protocolo multitouch com slot/tracking ID e coordenadas fixas. Um arquivo event aberto não comprova que haja eventos, nem que esse protocolo corresponda ao emitido.

Não habilitar libinput por tentativa sem verificar eventos e capacidades; também não trocar o firmware repetidamente sem registrar a operação do kernel. A recuperação funcional permite comparar exatamente kernel, módulos, firmware, capacidades, IRQ e eventos com a variante nativa.

## Melhor sequência de correção
1. Preservar hashes e vídeo já validado. Acrescentar observabilidade sem mudar a inicialização de hardware.
2. Antes do próximo boot, preparar captura limitada de eventos brutos e capacidades (evtest ou leitor equivalente sem EVIOCGRAB) em paralelo com o leitor existente. Registrar IRQ antes/depois, estado do firmware e erros do leitor. A captura ainda precisa ser integrada; não iniciar teste apenas com os snapshots atuais.
3. Fazer uma única sessão temporária com instrução física de tocar e arrastar em três posições enquanto a captura roda. Separar: painel visível, eventos brutos, movimento X11, clique GTK.
4. Se não houver eventos: comparar IRQ/reset/alimentação/firmware e código Himax com a recuperação funcional. Se houver eventos mas não movimento X11: corrigir o tradutor para o protocolo e os limites reais ou configurar evdev/libinput com capacidades verificadas. Se houver movimento mas não clique: investigar foco, coordenadas e botão.
5. Validar partida a frio e estabilidade antes da instalação permanente. A localização interna da raiz não corrige o toque. Não formatar userdata para investigar entrada.

## Melhorias aplicadas nesta revisão
- diagnostico.py resumo agora apresenta Xfce, controlador, janela, clique e presença de log do kernel separadamente.
- coleta aceita kernel.txt e input.txt opcionais, mantendo compatibilidade com execuções antigas.
- fonte da sessão nativa captura dmesg e inventário de entrada/IRQ a cada 5 segundos, por no máximo 32 snapshots. Não limpa o ring buffer.
- Imagem existente não foi reconstruída nem enviada ao telefone. Mudanças de fonte não alteram o hash da imagem já aprovada. A próxima imagem exigirá novo manifesto/hash antes de uso.

## Economia de contexto
Ler primeiro ESTADO.md e resumo ID; este relatório só quando precisar da justificativa. Arquivar histórico longo fora do estado atual. Cada teste deve registrar hipótese, única mudança funcional, hash, evidência esperada, observação física e decisão. Gerar um resumo local curto e abrir apenas trechos de logs que respondem à hipótese. Não prometer percentual fixo de economia: logs enviados ao modelo e retomadas desnecessárias são o principal desperdício evitável aqui.

## Referências
- https://wiki.postmarketos.org/wiki/Troubleshooting:touchscreen : recomenda verificar eventos brutos com evtest e depois a interpretação por libinput. Adaptar ao tradutor XTest utilizado neste projeto.
- https://wiki.nura.eco/wiki/Motorola_One_Fusion_(motorola-astro) : acesso nesta revisão bloqueado pelo Anubis. A afirmação anterior sobre variantes de painel permanece como registro histórico, não como nova verificação do site.

O pacote completo anterior é um snapshot anterior a esta revisão. Este relatório e os scripts atuais no workspace são posteriores àquele ZIP.
