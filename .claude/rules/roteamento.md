# Roteamento

O usuário fala em linguagem natural, e a sessão principal escolhe a skill ou o agente sem pedir que o
nome seja dito. Esta página existe para o roteamento acertar. Ela cresce quando um pedido novo se
repete pela terceira vez, pela `.claude/rules/primitivas.md`, e só cita skill e agente que existem:
a conferência `python .claude/scripts/checar_metodo.py` acusa nome que não existe e skill ou agente
que ficou sem linha aqui.

## Pedido para skill

| O que a pessoa diz, mais ou menos | Vai para | Grava em |
|---|---|---|
| "abre essa demanda", cola o texto do chamado ou do e-mail | `abrir-demanda` | `demandas/<TIPO>/DEM_<COD>_<slug>/` |
| "analisa a demanda", "isso é viável?", "o que falta para começar" | `analisar-especificacao` | `contexto.md` da demanda |
| "fecha a demanda", "pode fechar" | `fechar-demanda` | `fechamento.md` ou `documentacao.md`, prontuário |
| "anota que", "guarda isso", "aprendi que" | `capturar-conhecimento` | `conhecimento/` e `conhecimento/INDICE.md` |
| "quanto isso valeu", fechamento de trilho longo | `capturar-valor` | `valor.md` e `gerencial/valor/` |
| "faz a ata", cola as anotações da reunião | `ata-reuniao` | `gerencial/reunioes/AAAA-MM-DD-<slug>/` |
| "quebrou", "caiu", "a carga falhou" | `registrar-incidente` | `demandas/INC_incidentes/` |
| "esses dois números deviam bater e não batem" | `reconciliar-bases` | pasta da demanda, dado em `local/` |
| "mostra como fica antes de construir", "quero validar o desenho" | `gerar-mockup-validacao` | `mockup_<slug>.html` na demanda |
| "bom dia", "o que tem hoje", "me atualiza", "onde paramos" | `briefing` | `gerencial/briefing/AAAA-MM-DD.md` |
| "planeja meu dia", "o que eu faço primeiro", "por onde começo" | `planejar-dia` | seção Hoje de `gerencial/dia/AAAA-MM-DD.md` |
| "monta a daily" | `reporte-dia` | seção Daily de `gerencial/dia/AAAA-MM-DD.md` |
| "monta o reporte da semana" | `reporte-semana` | `gerencial/semana/` |
| "monta a grade da próxima semana" (opcional, `ritmo.grade_semanal`) | `planejar-semana` | `gerencial/semana/` |
| "fecha o dia" (só por comando) | `fechar-dia` | `diario/AAAA-MM-DD.md` |
| "tive uma ideia", "anota essa ideia", "vamos idealizar" (módulo `iniciativas`) | `capturar-ideia` | linha no `IDEIAS.md`; página em `modulos.iniciativas.pasta_paginas` só ao idealizar |
| "vamos começar a iniciativa X", "retoma a X" (módulo `iniciativas`) | `abrir-iniciativa` | status no `IDEIAS.md`; sem vaga, fica como ideia e a resposta diz |
| "essa iniciativa acabou", "pausa a X" (só por comando, módulo fechamento_iniciativa) | `fechar-iniciativa` | seção Fechamento da página e status no `IDEIAS.md` |
| "publica", "sobe isso", "commita" (só por comando) | `publicar` | repositório alvo |
| "faz a revisão do caderno", "revisa o sistema" (só por comando) | `revisar-sistema` | `gerencial/revisao/AAAA-MM-DD.md` |
| "quantas horas eu gastei", "fecha as horas do mês", "lança essa reunião" (módulo `horas`) | `reporte-horas` | `gerencial/horas/AAAA-MM.md` e o apontamento manual |
| "desenha esse processo", "quero o BPMN disso" (módulo `bpmn`) | `processo-bpmn` | `.bpmn` e a descrição em JSON na pasta da demanda |
| "gera o PDF", "manda em Word", documento para a gestão (módulo `pdf`) | `documento-pdf` | `.pdf` ou `.docx` ao lado da fonte em markdown |
| "faz um infográfico disso", "um card com os números" (módulo `infografico`) | `infografico` | `.html` e `.png` ao lado da descrição |
| modelo, tabela, relacionamento, Power Query | `modelagem-dados` | repositório de trabalho |
| medida, KPI, cálculo, DAX | `medidas-dax` | repositório de trabalho |
| visual, layout, página do painel | `montar-visuais` | repositório de trabalho |
| "o Copilot não entende o modelo", camada para IA | `legibilidade-ia` | repositório de trabalho |
| "o painel está lento" (só por comando) | `auditar-performance` | pasta da demanda |
| tela, rota, API ou ação da aplicação | `desenvolver-app` | repositório da aplicação |
| "confere no navegador", evidência de tela do GATE 2 | `validar-tela` | `entrega.md` da demanda |

Pedido sobre onde uma demanda parou ("onde parei na X", "o que falta na X") não tem skill: a sessão
principal roda `python .claude/scripts/estado_demanda.py <CODIGO>` e segue a
`.claude/rules/estado-da-demanda.md`. A revisão semanal agendada também não tem skill: é o
`python .claude/scripts/revisao_semanal.py`, que só lê e grava o relatório, pela
`.claude/rules/ritmo.md`. "O que vence?" com o módulo `prazos` ligado é o
`python .claude/scripts/prazos.py`. Pedido para skill ou agente de módulo desligado não roda: a
sessão diz que o módulo está desligado e como ligar, pela `.claude/rules/modulos.md`.

## Pedido para agente

| Assunto | Agente |
|---|---|
| texto que sai para outra pessoa: fechamento, e-mail, mensagem, ata compartilhada | `redator` |
| organização do caderno, nome, órfã, duplicidade, caminho quebrado | `curador` |
| segredo, dado pessoal, terceiro, "posso subir isso?", "posso mandar isso?" | `seguranca` |
| veredito de pronto, critério de aceite, caso de teste | `qa` |
| atrito no próprio sistema, "isso dá trabalho toda vez", "dá para automatizar?" | `kaizen` |
| revisão de entrega da frente Power BI | `auditor-pbi` |
| revisão de entrega da frente de aplicação | `auditor-app` |
| conferência das alegações de valor | `auditor-valor` |
| estatística, previsão, série temporal, teste A/B, "o dado sustenta isso?" (módulo `cientista`) | `cientista` |

## Encadeamentos automáticos

A sessão principal não espera ser mandada para a etapa seguinte quando ela é obrigatória.

- `abrir-demanda` oferece `analisar-especificacao` no trilho curto e no longo, e vai direto para
  `fechar-demanda` no trilho direto. Com o módulo `prazos` ligado, roda o `prazos.py` com o código
  e avisa quando o prazo já nasce dentro da antecedência.
- Pedido para abrir iniciativa sem vaga no WIP vira ideia no índice, e a resposta diz isso na hora,
  pela `abrir-iniciativa`. `fechar-iniciativa` chama o `qa` antes de concluir.
- `documento-pdf` converte só depois do `redator`, e do `seguranca` quando o documento leva dado real.
- Demanda de previsão, inferência ou experimento, com o módulo `cientista` ligado, passa pelo
  `cientista` antes do GATE 1, para a linha de base entrar no critério.
- `analisar-especificacao` para no GATE 1. Trabalho de dados sai dali com o critério escrito pela
  `.claude/rules/trabalho-de-dados.md`.
- O desenvolvimento numa frente termina no auditor dela (`auditor-pbi` ou `auditor-app`), e no
  trilho longo o `qa` confere o critério antes do GATE 2.
- `desenvolver-app` termina na `validar-tela`, que deixa a evidência no `entrega.md`.
- `fechar-demanda` passa o fechamento pelo `redator` antes de mostrar, e depois do OK chama
  `capturar-conhecimento` e, no trilho longo, `capturar-valor`.
- `capturar-valor` passa pelo `auditor-valor` antes de gravar o consolidado.
- `briefing` termina oferecendo a `planejar-dia`, que propõe até três prioridades e para no
  portão até o OK.
- `reporte-dia` usa o plano do dia que já existe; sem ele, segue a `planejar-dia` antes de montar a
  daily.
- `reporte-semana` passa o e-mail pelo `redator` e, só com `ritmo.grade_semanal` ligado, encadeia
  `planejar-semana`.
- `ata-reuniao` passa pelo `redator` a versão que vai para outra pessoa.
- `registrar-incidente` termina com o aprendizado no baú, pela `capturar-conhecimento`.
- `auditar-performance` chama o `auditor-pbi` no modo de diagnóstico.
- `publicar` chama o `seguranca` antes de tornar um repositório público ou de subir uma leva grande.
- Mudança na estrutura do caderno termina com o `curador`, recebendo a saída do
  `checar_caminhos.py` e do `checar_metodo.py`.
- `revisar-sistema` chama o `curador`, passa a tabela dele pela contagem do
  `achados_curador.py` e para no portão antes de corrigir qualquer coisa.

## Quando parar e perguntar

- **Nos portões.** GATE 1 e GATE 2 param e esperam o OK. Fora deles, siga sem pedir confirmação à
  toa.
- **No que tem efeito colateral.** Commit, push, publicar, mover, apagar e instalar nunca acontecem
  sozinhos: a skill oferece e espera, e as que fazem isso só rodam por comando.
- **No que é decisão do usuário.** Escopo, prioridade, arquitetura final, o que arquivar e o que
  publicar. A sessão apresenta as opções com o custo de cada uma e uma recomendação, e espera.
- **No que nenhuma fonte responde.** Uma pergunta só, e só se a resposta muda a próxima ação, pela
  `.claude/rules/estado-da-demanda.md`.
- **No aviso que não se resolve por cima.** Pull que falhou, trava de commit que bloqueou, barreira
  de escrita que recusou: pare e mostre. O `--no-verify` é decisão do usuário, nunca do Claude.
