# Ritmo e manutenção

O que mantém o caderno andando de um dia para o outro sem depender de alguém lembrar: como o dia
abre e é planejado, como o estado de uma nota é guardado, o que avisa quando uma demanda parou e
como o próprio caderno é revisado.
Os parâmetros ficam em `sistema/config.json`, nas seções `abertura`, `ritmo` e `revisao`.

## O dia em três tempos

O dia abre em três tempos, cada um com um dono. O hook `abrir_dia.py` põe os números na mesa antes
da primeira pergunta. A `briefing` dá contexto a esses números sem priorizar: prazo duro, o próximo
passo que o último fechamento deixou, as demandas abertas com a etapa, o que parou, o que escorregou,
a fila do baú e o que está sem commit, gravado em `ritmo.pasta_briefing`. A `planejar-dia` escolhe
no máximo `ritmo.prioridades_max` prioridades, cada uma com o motivo e o critério de feito, escreve o
que fica de fora e espera o OK. O plano mora em `fechamento.plano_do_dia`, na seção
`fechamento.secao_do_plano`, e é o mesmo arquivo que a `fechar-dia` compara com o log no fim do dia.

A grade dia a dia da `planejar-semana` é opção para quem trabalha em sprint, ligada por
`ritmo.grade_semanal`. Desligada, que é o padrão, a `reporte-semana` não a encadeia, porque grade
inventada faz o plano prometer o que o dia não comporta.

## O que escorregou

Prioridade que reaparece no plano dia após dia é o que escorregou, e o
`.claude/scripts/plano_dia.py` conta isso olhando os planos dos últimos `ritmo.janela_escorregou_dias`
dias. A identidade de uma prioridade é o código da demanda, quando ela cita um; sem código, o trecho
em negrito do item. A contagem é de vezes seguidas: um plano sem a prioridade zera o
contador, dia sem plano (o fim de semana, por exemplo) não interrompe, e demanda que fechou não
conta. O contador aparece na proposta do plano e no briefing, e a
partir de `ritmo.escorregou_vira_pergunta` vezes a prioridade vira pergunta: corta, quebra menor ou
muda de dono.

## Estado em frontmatter e gate assíncrono

O estado de uma nota do baú mora num campo do frontmatter, e o corpo guarda só o conteúdo. Assim
o hook conta o estado sem ler o texto, e ninguém precisa manter uma lista à parte.

A captura de conhecimento roda sem pedir licença, e mesmo assim nada vira verdade validada sem o
usuário olhar. O que resolve os dois é o gate assíncrono: a `capturar-conhecimento` grava a nota
com `status: pendente`, `capturado` e `origem`, e quando o que chegou contradiz uma nota existente
ela escreve as duas versões com data e fonte e aponta a outra no campo `contradiz`. A conversa
segue. A fila aparece na abertura da sessão, no `PAINEL.md` e no briefing, com as contradições
contadas, até o usuário passar por ela e cada nota virar `status: validado`.

Nota sem `status` é anterior ao gate e conta como validada. A fila é lida por
`.claude/hooks/_ritmo.py`, que abre só o frontmatter de cada nota de `conhecimento/`.

## Sonda de demanda parada

Demanda aberta sem escrita há `abertura.dias_para_parada` dias ou mais aparece na abertura, no
painel e no briefing. A idade é a escrita mais recente entre duas fontes baratas: o log automático
dos últimos N dias e a data de modificação dos arquivos da pasta, que a abertura já lê para o
painel. Demanda com `AGUARDANDO.md` fica de fora, porque o atraso é de outra pessoa, e a com
`ARQUIVADO.md` já saiu da cobrança. Zero no parâmetro desliga a sonda.

A sonda é aviso, e não cobrança: ela diz o que parou e há quantos dias, e quem decide se a demanda
volta, espera ou é arquivada é o usuário. Numa máquina recém-clonada a data de modificação é a do
clone e o log começa vazio, então a sonda só passa a valer depois de N dias de uso.

## O painel não depende de nada

O `PAINEL.md` é markdown gerado pelo `abrir_dia.py` a cada abertura de sessão. Ele abre igual no
Obsidian, no editor ou no navegador do repositório, e nenhuma parte dele pede Dataview ou plugin.
O Obsidian é opcional de verdade: o cofre continua válido para quem usa, e quem não usa não perde
nada.

## Manutenção: curador, revisar-sistema e revisão semanal

Três peças com papéis separados. O `curador` aponta e não conserta, e todo achado dele leva uma
classe só: `estrutura`, `vinculo`, `nome`, `duplicidade` ou `desatualizado`, com a gravidade (quebra,
dívida ou ruído) ao lado. A `revisar-sistema`, disparada só pelo usuário, roda as conferências,
aciona o curador, passa a tabela pelo `.claude/scripts/achados_curador.py`, que conta quantas
revisões seguidas cada achado apareceu, e só corrige o que for aprovado.

Achado repetido vira decisão. Quando a contagem chega em `revisao.repeticoes_para_decisao`
revisões seguidas (três, por padrão), o achado sai da fila e volta como pergunta: ou se corrige
agora, ou a regra muda, e a escolha fica registrada em `conhecimento/decisoes/`. Achado corrigido
some da contagem na revisão seguinte. A contagem mora na memória do curador, em
`.claude/agent-memory/curador/achados-recorrentes.md`, e viaja com o git.

A revisão semanal agendada, `.claude/scripts/revisao_semanal.py`, roda fora de qualquer sessão,
pelo Agendador de Tarefas do Windows ou pelo cron, como o `GUIA.md` mostra. Ela só lê: roda as
conferências, conta o que a abertura conta, compara com o relatório da semana anterior e grava um
único arquivo em `revisao.pasta`, com o que mudou e as decisões com opção e recomendação. Nunca
move, apaga, corrige, commita nem faz pull. O que ela aponta vai para a próxima `revisar-sistema`.
