---
name: capturar-valor
description: No fechamento de uma demanda, completa o registro INTERNO de valor (valor.md), passa pelo auditor-valor e auto-incrementa o consolidado (rollup derivado e portfolio-valor.md). Roda o mais autônoma possível, com interação mínima. Transversal. NUNCA compartilha com cliente.
---

> PRIVACIDADE (dura): o registro de valor é INTERNO e pessoal. NUNCA entra no documentacao.md nem em qualquer entrega compartilhada com o cliente ou o solicitante. Serve à conversa de crescimento de quem fez a entrega, e por isso fica só no caderno.

# Skill: capturar-valor (fechamento, camada de valor)

## Papel
Fechar o delta de valor da demanda de forma honesta e comparável, e alimentar o portfólio que se auto-incrementa. Irmã da capturar-conhecimento: uma cuida do aprendizado (baú), esta cuida do impacto (portfólio).

## Princípio de operação: autônoma, interação mínima
Rode sozinha a partir do que já está nos arquivos da demanda. NÃO abra um formulário nem faça rodada de perguntas. Só pergunte se um campo essencial (dimensão, baseline ou medida) não der para inferir e mudar a leitura do valor. Se der para inferir com uma ressalva, infira e rebaixe a confiança em vez de perguntar.

## Entradas (leia, sem pedir)
- `demandas/<TIPO>/DEM-XXX/valor.md`: se já existe o bloco de baseline semeado no GATE 1 (pela analisar-especificacao), complete o resto. Se não existe, crie a partir do `_TEMPLATE-DEM/valor.md`, reconstruindo o baseline do contexto.md e do diário e marcando a confiança rebaixada por ser retroativo.
- `demandas/<TIPO>/DEM-XXX/contexto.md` (dor, solicitante, origem), `entrega.md` (o que foi feito, evidência), resumo do commit e `documentacao.md` (SLA, esforço, objeto). Reaproveite, sem repetir.

## Fluxo
1. Complete o `valor.md`: preencha o "depois", a medida ou o proxy, a evidência (com link, sem copiar), o esforço (do cabeçalho de SLA), o horizonte, a confiança e o contra-argumento obrigatório.
   Preencha também as três linhas do registro de carreira: **Feedback** (quem comentou e o quê;
   aprovação de auditor não conta, e sem retorno escreva "nenhum recebido"), **Visibilidade**
   (quem ficou sabendo) e **Competências** (o que precisou usar ou desenvolver). Elas são lidas
   pelo `registro_desempenho.py`, e o que ficar em branco ali sai como inferido.
2. Classifique com honestidade: dimensão primária (uma das sete: tempo, confiabilidade, decisão, risco-dependência, adoção, capacidade, custo) e origem da prioridade (estratégica, rotina, urgência, volume). Valor pode ser baixo ou negativo, e se registra assim.
3. Chame o agente **auditor-valor** (segunda opinião adversarial). Aplique o parecer: rebaixe a confiança, troque medida inflada por proxy honesto, marque vaidade. Só segue o que passou pelo advogado do diabo.
4. NÃO mantenha contagem à mão em lugar nenhum. O consolidado é DERIVADO: rode
   `python .claude/scripts/rollup_valor.py --md`, que varre os blocos de valor das demandas e
   regrava `gerencial/valor/rollup.md` com as distribuições e as lacunas. O antigo
   `razao-valor.csv` morreu duas vezes justamente por ser mantido em paralelo à fonte.
   Na sequência rode `python .claude/scripts/registro_desempenho.py --md`, que regrava o
   registro e o painel anual de desempenho em `gerencial/desempenho/`.
5. Atualize `gerencial/valor/portfolio-valor.md` (crie na primeira entrega de destaque) só na NARRATIVA: se a entrega for de
   destaque, um parágrafo curto. Número nenhum entra ali à mão; quem guarda número é o rollup.
6. Em `gerencial/valor/indicadores-gerais.md`, quando existir, mexa apenas na ponte com o perfil: se a
   entrega lastreia uma competência, reforce a linha correspondente. As distribuições saem do
   rollup e não são copiadas para cá. Nunca higienize o registro interno, só acumule.
7. Responda com uma linha por arquivo tocado (o caminho e o que entrou) e siga. Ajuste vem se o usuário pedir.

## Antivaidade (regra dura)
Métrica de atividade NUNCA é valor: número de dashboards, de commits, de linhas. Valor é tempo devolvido, decisão habilitada, risco tirado da mesa, dado em que se passou a confiar. Sem linha de base, o campo diz "sem baseline medido" (a frase do modelo) e a confiança cai. Proxy é sempre marcado como proxy, com a conta explícita.

## Regra
Brevidade. O valor.md é curto e honesto. O número aqui vai ser lido por um gestor cético e, no limite, numa entrevista: número que não sobrevive a uma pergunta é pior que número nenhum.
