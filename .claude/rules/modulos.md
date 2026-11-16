# Módulos opcionais

O núcleo do caderno serve a qualquer pessoa que vive de demanda e fica sempre ligado. O que serve só
a uma parte das pessoas entra como módulo opcional, ligado na seção `modulos` do
`sistema/config.json`, no mesmo desenho das frentes: cada módulo tem a chave `ligado`, os próprios
parâmetros e um `_leia_me`, e os arquivos dele formam um grupo de mesmo nome em
`sistema/ferramenta.json`.

## O que ligar e desligar muda

Desligado, o módulo não age. O hook e o script dele saem sem ler nada, a skill diz que o módulo está
desligado e para, e o agente não é chamado. O `verificar.cmd` deixa de cobrar os arquivos do grupo,
o `checar_metodo.py` deixa de exigir a linha dele no roteamento, e o `atualizar.cmd` deixa de trocar
o que é dele. Os arquivos continuam no disco, então ligar de novo é só trocar o `ligado`.

Para ligar, ponha `"ligado": true` no módulo (ou a forma curta `"horas": true`, que usa os parâmetros
padrão) e rode o `verificar.cmd`. Se ele disser que falta arquivo do módulo, rode o `atualizar.cmd`,
que traz o que estiver ligado. Parâmetro que só vale nesta máquina vai no `sistema/config.local.json`.

Os avisos de abertura dos módulos saem pelo hook `avisos_modulos.py`, no SessionStart, que só chama
quem está ligado. Ele roda ao lado do `abrir_dia.py` e não mexe no painel.

## Os módulos

| Módulo | Padrão | O que faz | Por onde se usa |
|---|---|---|---|
| `iniciativas` | desligado | ideias num índice de uma linha cada, página só ao idealizar, limite de WIP | `capturar-ideia`, `abrir-iniciativa` e `.claude/scripts/iniciativas.py` |
| `fechamento_iniciativa` | desligado | fecha a iniciativa como concluída, pausada ou arquivada, com veredito do `qa` | `fechar-iniciativa`, só por comando |
| `horas` | desligado | reporte do mês por demanda, pelo log local e pelo apontamento manual | `reporte-horas` e `.claude/scripts/horas.py` |
| `bpmn` | desligado | arquivo `.bpmn` válido a partir da descrição do processo em JSON | `processo-bpmn` e `.claude/scripts/bpmn.py` |
| `pdf` | desligado | markdown para `.docx` e PDF, com capa, sumário e rodapé | `documento-pdf` e `.claude/scripts/md_para_pdf.py` |
| `infografico` | desligado | peça de uma página com paleta neutra, em HTML e PNG | `infografico` e `.claude/scripts/infografico.py` |
| `prazos` | ligado | avisa da demanda com prazo dentro da antecedência ou vencido | abertura da sessão, `abrir-demanda` e `briefing`, pelo `.claude/scripts/prazos.py` |
| `cientista` | desligado | agente de estatística, ML, série temporal e experimento | agente `cientista`, com memória em `.claude/agent-memory/cientista/` |

**Por que o padrão é esse.** O `prazos` só lê o que a demanda já tem escrito e serve a qualquer
pessoa com prazo, então nasce ligado. O resto muda o jeito de trabalhar, pede dependência ou só faz
sentido para parte das pessoas, e nasce desligado.

### iniciativas

Iniciativa é o trabalho que nasce de dentro, como uma melhoria, uma ferramenta ou um projeto
paralelo, e não de um chamado. O funil é ideia, idealizada, ativa e o fim em concluída, pausada ou
arquivada. A ideia é só uma linha no índice (`modulos.iniciativas.indice`, o `IDEIAS.md` da raiz),
sem pasta e sem página, para anotar não custar nada. A página própria nasce na idealização, com
problema, resultado esperado, definição de pronto e o que fica de fora.

Ativa ocupa vaga, e o limite é `modulos.iniciativas.limite_wip`. Pedido para abrir sem vaga deixa a
iniciativa no índice (como ideia, se ainda não estava lá) e a resposta diz isso na hora, com as
ativas que ocupam a vaga. Pausada e arquivada não ocupam vaga. A abertura da sessão mostra a vaga
quando o índice existe. O painel continua sendo o `PAINEL.md`, e o índice é markdown puro, que abre
igual com ou sem Obsidian.

### fechamento_iniciativa

Depende do `iniciativas`. Acrescenta o desfecho pausada, que exige motivo e condição de volta e
libera a vaga, e o veredito do `qa` contra a definição de pronto da página antes de concluir, com
`exigir_veredito_qa`. Arquivar exige motivo nos dois casos. Sem este módulo, a iniciativa fecha
como concluída ou arquivada direto pelo script, sem a pausa e sem o veredito.

### horas

O motor de horas não conversa com ferramenta nenhuma. O medido sai do log local de escrita e de
pedidos: os eventos do dia formam uma linha do tempo única, a pausa de até `intervalo_max_min`
minutos entre dois eventos conta para a demanda do segundo, e cada bloco ganha
`minimo_por_bloco_min` minutos pelo trabalho antes da primeira escrita, sem contar nada duas vezes.
O apontamento manual (`apontamento`, uma tabela markdown com data, demanda, horas e nota, ou um CSV, que fica fora do git como dado bruto) soma ao
medido o que a máquina não viu. O medido é piso, e quando existe um sistema oficial de horas ele
continua sendo a fonte da verdade: o reporte serve para conferir o lançamento, sem competir com ele.

### bpmn

A descrição do processo em JSON (elementos, raias e fluxos) vira um arquivo BPMN 2.0 com o modelo e o
desenho, posicionado sozinho por colunas a partir do início, com as raias como faixas. A conferência
recusa a descrição com fluxo para elemento que não existe, decisão com uma saída só ou processo sem
início ou sem fim, e diz cada problema em português. Versão nova vira arquivo novo. O exemplo
fictício mora em `.claude/skills/processo-bpmn/exemplo-pedido-de-compra.json`.

### pdf

O markdown continua sendo a fonte, e o `.docx` ou o PDF é o arquivo que sai, gerado de novo quando a
fonte muda, pela `.claude/rules/documento-que-sai.md`. A dependência é declarada: o pacote
`python-docx` é obrigatório, e sem ele o script para e diz como instalar. O PDF sai pelo Word, no
Windows, ou pelo LibreOffice, em qualquer sistema (`motor`); sem nenhum dos dois, o `.docx` fica
pronto e a mensagem diz o que faltou. O `verificar.cmd` avisa quando o módulo está ligado e o
`python-docx` não está instalado.

### infografico

Uma peça de uma página com título, até quatro números, até seis blocos e uma sequência de passos,
montada sobre o modelo fixo `.claude/skills/infografico/modelo.html`, com paleta neutra em variáveis
CSS e sem marca de ninguém. O HTML sai sempre; o PNG sai quando há Edge ou Chrome na máquina, e a
imagem é conferida a olho antes de entregar.

### prazos

Lê o campo `**Prazo:**` da `solicitacao.md`, ou o fim da sprint pela régua do PADRAO_SLA, de toda
demanda aberta, e avisa quando faltam `antecedencia_dias` dias ou menos, e também quando o prazo já
venceu. O aviso sai em três momentos: na abertura da sessão, pelo hook; ao abrir a demanda, quando a
`abrir-demanda` roda `python .claude/scripts/prazos.py <CODIGO>`; e no topo do briefing do dia. A
seção Prazo do briefing continua mostrando a janela maior de `ritmo.janela_prazo_dias`, e o alerta é
o recorte curto do que pede atenção hoje.

### cientista

Agente para a demanda com forma de inferência, previsão, classificação, segmentação ou teste A/B.
Declara a linha de base antes de modelar, valida respeitando o tempo e entrega faixa, e não só
ponto, pela `.claude/rules/trabalho-de-dados.md`. Recomenda, e quem grava o registro da demanda é a
sessão principal.
