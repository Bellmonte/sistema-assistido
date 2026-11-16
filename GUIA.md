# O que fazer quando

Este guia é para o dia a dia, organizado pela situação em que você está. Ele não explica como o
sistema funciona por dentro: isso fica no [README](README.md) e no [CLAUDE.md](CLAUDE.md). Aqui
você acha a frase para dizer ao Claude e o que esperar de volta.

Tudo começa do mesmo jeito: abrir o Claude Code na pasta do caderno. Você fala em linguagem
natural, e os comandos com barra (`/abrir-demanda`, `/publicar`) são atalhos para quando quiser
ser direto. Onde este guia fala em `verificar.cmd` ou `atualizar.cmd`, fora do Windows vale o
script de mesmo nome em `.claude/scripts/manutencao/`, chamado com `python`.

## Quero instalar numa máquina nova

No Windows, dê dois cliques no `instalar.cmd`. Ele confere Python, Git e Claude Code, oferece
instalar pelo `winget` o Python e o Git que faltarem, liga a trava de segredo no commit, cria a
configuração desta máquina, copia a persona global para `~/.claude/CLAUDE.md` quando ela ainda não
existe e termina conferindo tudo. Depois, troque os campos entre `<>` dessa persona pelo seu nome e
pelo seu jeito de trabalhar. Se algum passo falhar, abra o Claude Code na pasta e diga em qual foi,
por exemplo "o instalar.cmd falhou no passo 2". No Linux e no Mac, siga o caminho manual da seção
Começar do README. Para levar o trabalho de uma máquina para outra, o passo a passo está em
`conhecimento/runbooks/processo_instalar_maquina_nova.md`.

## Começou o dia

Basta abrir a sessão. O hook de abertura traz o que mudou no remoto (`git pull --ff-only`) e põe
na mesa as demandas abertas, as que esperam terceiro, as que pararam sem escrita há alguns dias, as
notas do baú que esperam a sua validação e os dias que ficaram sem narrativa. O mesmo retrato fica
em `PAINEL.md`, na raiz, em markdown puro, para olhar fora da conversa em qualquer editor.

Se a abertura avisar que o pull não passou, pare antes de mexer em arquivo e peça "me mostra o
que está pendente no git". Quase sempre é trabalho desta máquina que ainda não subiu, ou falta de
rede.

Diga "bom dia" ou "onde paramos" para o briefing: prazo que vence, o próximo passo que o último
fechamento deixou, o que parou e o que escorregou de plano em plano. Ele não escolhe por você. Para
isso, diga "planeja meu dia": a `planejar-dia` propõe até três prioridades com o motivo de cada
uma, diz o que fica de fora, marca quantas vezes seguidas uma prioridade já voltou e espera o seu
OK. Na terceira volta ela pergunta se corta, quebra menor ou muda de dono.

Para a daily, diga "monta a daily". A `reporte-dia` lê o log automático e o diário e devolve um
bloco pronto para colar.

## Chegou uma demanda

Cole o texto do chamado, do e-mail ou da conversa e diga "abre essa demanda", ou use
`/abrir-demanda`. O Claude cria a pasta, grava o prazo e escolhe o trilho (direto, curto ou
longo), sempre dizendo o motivo. Se discordar do trilho, diga qual prefere e ele troca. Se o que
chegou é uma quebra, como carga que falhou ou painel fora do ar, diga o que quebrou ("a carga
falhou", "o painel caiu"): a `registrar-incidente` abre a demanda no trilho de incidente, com
relato, causa raiz e prevenção.

Material que veio junto (planilha, PDF, print) vai para `local/<demanda>/`, fora do git. O
registro da demanda cita o caminho, e o conteúdo nunca sai da máquina.

## Quero entender o pedido antes de construir

Diga "analisa a demanda" ou use `/analisar-especificacao`. Ela confronta o pedido com o que existe
de fato e para no primeiro portão com uma de três saídas: o plano viável, o impedimento
documentado ou a pergunta que falta responder. Nada é construído antes do seu OK.

## Não lembro onde parei numa demanda

Diga "onde parei na TSK-1042" ou "o que falta na TSK-1042". O Claude roda o
`.claude/scripts/estado_demanda.py`, que junta os documentos da pasta, os marcadores, as caixas
marcadas, o log das últimas duas semanas e os commits, e responde pelas fontes, sem pedir que você
conte. Ele só pergunta o que nenhuma fonte responde.

## Terminei, quero validar e fechar

Valide no ambiente real (o segundo portão) e diga "fecha a demanda". A `fechar-demanda` escreve o
fechamento no peso do trilho, em linguagem de negócio, atualiza o prontuário do objeto e chama a
captura de conhecimento e a de valor, que rodam sozinhas e dizem em uma linha o que guardaram.

## Tive uma reunião

Cole as anotações que você fez no dia, ou aponte o arquivo, e diga "faz a ata". A `ata-reuniao`
pergunta no máximo uma coisa, e só quando muda o resultado. Ela grava a ata em
`gerencial/reunioes/`, espalha o que for reaproveitável pelo caderno e deixa um ponteiro no
diário do dia.

## Aprendi algo que vale guardar

Diga "anota que..." ou "guarda isso". A `capturar-conhecimento` procura antes se a nota já existe,
guarda no lugar certo do baú e responde com o caminho, sem parar a conversa. A nota nasce com
`status: pendente`, e se o que você disse contradiz algo registrado, as duas versões ficam escritas
com data. A fila aparece na abertura e no painel; quando tiver um minuto, diga "valida o baú" e
decida nota por nota.

## Quero publicar o que foi feito

Use `/publicar`. Ela nunca dispara sozinha, e por isso o caminho é o comando com barra. Antes de
qualquer commit, lista o que mudou, aponta o que tem cara de segredo ou de dado bruto, adiciona
arquivo por arquivo e espera o seu OK. Push forçado é negado de qualquer jeito.

## Uma demanda travou, ou parou de fazer sentido

Travou em outra pessoa: diga "marca a demanda X como aguardando fulano desde hoje". O Claude cria
o `AGUARDANDO.md`, e a demanda sai da conta de esquecidas. Parou por decisão: diga "arquiva a
demanda X". O `ARQUIVADO.md` tira a demanda da cobrança sem apagar nada, e remover o marcador
devolve tudo ao painel.

## Quero uma segunda opinião

Cada agente revisa em contexto isolado, aponta e não conserta. "Revisa esse texto antes de eu
mandar" chama o `redator`. "Posso subir isso?" chama o `seguranca`. "Isso está pronto?" chama o
`qa`, que confere o critério item a item. "Revisa o caderno" chama o `curador`, e a rodada
completa, com a contagem dos achados e a correção do que você aprovar, é a `/revisar-sistema`, que
nunca dispara sozinha. "Isso dá trabalho toda vez" chama o `kaizen`, que propõe skill, agente,
hook, regra ou nada, sempre com a contagem de vezes que o atrito apareceu. Cada um guarda o que
aprendeu em `.claude/agent-memory/`, que viaja com o git. Quem decide o que entra é você.

## Fim da semana

Diga "monta o reporte da semana". A `reporte-semana` gera a página da semana em PDF, com o e-mail
para o gestor. Quem trabalha em sprint pode ligar `ritmo.grade_semanal` no `sistema/config.json`, e
aí ela encadeia a `planejar-semana`, que monta a grade da semana seguinte.

## Quero a revisão semanal rodando sozinha

O `.claude/scripts/revisao_semanal.py` confere o caderno, compara com a semana anterior e grava um
relatório em `gerencial/revisao/AAAA-MM-DD-semanal.md`. Ele nunca altera conteúdo: não move, não
apaga, não corrige, não commita e não faz pull. O que ele apontar, você leva para a
`/revisar-sistema` quando quiser. Para agendar, troque `<caminho-do-caderno>` pela pasta do caderno.

No Windows, pelo Agendador de Tarefas, toda sexta às 17h:

```bat
schtasks /Create /SC WEEKLY /D FRI /ST 17:00 /TN "caderno-revisao-semanal" /TR "python <caminho-do-caderno>\.claude\scripts\revisao_semanal.py"
```

No Linux ou no Mac, com `crontab -e`:

```
0 17 * * 5 cd <caminho-do-caderno> && python3 .claude/scripts/revisao_semanal.py
```

O script acha o caderno pela própria pasta, então não importa de onde o agendador o chama. Para
rodar na hora, sem agendar, basta o mesmo comando no terminal.

## O sistema não registrou alguma coisa

O log automático (`local/.log/`) registra escrita feita pelas ferramentas de edição, por comando
de shell e, depois de cada comando, o que um script gravou nas pastas do caderno, achado pela data
de modificação. Ficam de fora a escrita no repositório de código com o caminho montado dentro do
script, a mudança feita por um servidor MCP (como o do Power BI, que altera o modelo direto no
Desktop) e o que uma ferramenta externa grava sem passar pelo Claude. Nesses dias a daily sai mais
magra que o trabalho, e o diário narrado vira a fonte principal. Os limites estão descritos em
`conhecimento/decisoes/log_automatico_nao_ve_escrita_por_script.md` e em
`conhecimento/decisoes/log_cobre_write_edit_e_nao_ve_mcp_nem_script.md`. Quando acontecer, diga
"registra no diário o que eu fiz em X" e o Claude escreve a narrativa à mão.

Se o painel parece velho, feche e abra a sessão: ele é regravado a cada abertura. Se o lembrete
do diário não apareceu, confira em `sistema/config.json` se `cobranca_diario.ligada` está em
`true`; ele só cobra quando a sessão gravou pelo menos três arquivos de trabalho.

Para saber se os hooks estão de pé, rode o `verificar.cmd`. Ele roda a bateria de teste dos
hooks, que prova com casos de exemplo que cada um bloqueia e libera o que deve.

## Um hook bloqueou o que eu queria fazer

Leia a mensagem: ela diz o arquivo e o motivo, e nunca mostra o valor. A barreira de escrita e a
trava de commit barram segredo e dado pessoal de terceiro (CPF, e-mail, telefone) indo para o git.
Troque o valor por `<TOKEN>` ou por exemplo fictício, passe o texto por
`python .claude/scripts/mascarar.py`, ou grave em `local/`, que fica fora do git. Se for exemplo de
documentação, marque a linha com `allowlist-secret` ou `allowlist-pessoal`. O `--no-verify` existe,
mas é decisão sua e nunca do Claude.

A barreira também recusa mexer no que já entrou em `entrada/`, na pasta de onde você está migrando
(`barreira.fontes_imutaveis`) e no diário de um dia já fechado. A regra inteira está em
`.claude/rules/seguranca.md`.

## Quero atualizar a ferramenta

Dê dois cliques no `atualizar.cmd`. Ele busca a versão nova no repositório original (no remoto
`upstream`, se você tiver um, ou no GitHub), mostra o plano e pede confirmação. A troca respeita a
fronteira declarada em `sistema/ferramenta.json`: skills, agentes, hooks e scripts que vêm do
repositório original são trocados, depois de um backup em `local/backup-ferramenta/`, e o seu
conteúdo nunca perde nada. `CLAUDE.md`, `README.md` e `sistema/config.json` ficam como você
deixou, com a versão nova ao lado como `.novo`. Para trazer o que interessa, diga "compara o
CLAUDE.md com o CLAUDE.md.novo".

Nada é commitado na atualização. Confira com `git status` e publique quando estiver satisfeito.
Para só ver o que mudaria, rode `atualizar.cmd --simular`.

## Quero mudar um parâmetro

Os parâmetros moram em `sistema/config.json`, e cada seção explica a si mesma: quantos dias até
uma demanda contar como esquecida, os nomes das gavetas, se a abertura faz pull, se a frente de
Power BI está ligada. O que é só desta máquina, como o caminho do repositório de código, vai em
`sistema/config.local.json`, que fica fora do git. Depois de mexer, rode o `verificar.cmd`.

## Quero ligar um módulo opcional

Alguns recursos vêm desligados porque só uma parte das pessoas usa: iniciativas com limite de
trabalho em andamento e o fechamento delas com pausa, reporte de horas do mês, BPMN, conversão para
PDF, infográfico e o agente `cientista`. O alerta de prazo já vem ligado. Para ligar um deles, abra
o `sistema/config.json`, ache o módulo na seção `modulos` e troque `ligado` para `true`. Depois rode
o `verificar.cmd`, que confirma o que ficou ligado e avisa se faltar arquivo ou dependência. A partir
daí, é só pedir em linguagem natural: "tive uma ideia", "fecha as horas do mês", "desenha esse
processo", "gera o PDF". A exceção é o fechamento de iniciativa, que vai por `/fechar-iniciativa` e
nunca dispara sozinho. O que cada módulo faz está em `.claude/rules/modulos.md`.

## Alguma coisa deu errado e não sei o quê

Rode o `verificar.cmd`. Ele só lê e devolve, item a item, OK, FALTA ou AVISO, com o comando de
correção ao lado. Se ainda assim não ficar claro, abra o Claude Code na pasta e diga "roda o
verificar e me explica o que falta".

## Rotinas

### O que roda sozinho

| Quando | O que acontece | Quem faz |
|---|---|---|
| ao abrir a sessão | pull do remoto, demandas abertas, esperas, paradas e fila do baú na mesa, `PAINEL.md` regravado | `abrir_dia.py` |
| ao abrir a sessão | o aviso de cada módulo ligado: prazo perto ou vencido, vaga de iniciativas | `avisos_modulos.py` |
| toda semana, se agendado | confere o caderno e grava o relatório, sem alterar conteúdo | `revisao_semanal.py` |
| a cada pedido | a hora e um trecho curto já mascarado no log de pedidos | `log_pedido.py` |
| antes de cada escrita | barra segredo e dado pessoal indo para o git, e protege `entrada/`, a pasta de migração e o dia fechado | `guarda_escrita.py` |
| a cada escrita de arquivo | uma linha no log do dia, com demanda e etapa da esteira, inclusive o que um script gravou | `log_acao.py` |
| ao fim de cada resposta | refaz a seção "Registro automático" do diário do dia | `registrar_dia.py` |
| ao fim de cada resposta | segura a tabela de passos que pede ao usuário um arquivo que já está no disco | `guarda_instrucao.py` |
| ao encerrar a sessão | cobra a narrativa do dia, uma vez, se houve trabalho e só existe a seção gerada | `cobrar_diario.py` |
| ao escrever DAX, M ou relatório do Power BI | confere formatação e estrutura antes de seguir | `valida_formatacao.py`, `valida_pbir.py` |
| a cada commit | barra segredo, dado pessoal, tipo de arquivo sensível e área local no staging | `.githooks/pre-commit` |

### O que roda quando você pede

| Você diz | Roda |
|---|---|
| "abre essa demanda" | `abrir-demanda` |
| "a carga falhou", "o painel caiu" | `registrar-incidente` |
| "analisa a demanda" | `analisar-especificacao` |
| "fecha a demanda" | `fechar-demanda`, com `capturar-conhecimento` e `capturar-valor` |
| "bom dia", "onde paramos" | `briefing` |
| "planeja meu dia" | `planejar-dia` |
| "faz a ata" | `ata-reuniao` |
| "anota que...", "valida o baú" | `capturar-conhecimento` |
| "monta a daily" | `reporte-dia` |
| `/fechar-dia` | `fechar-dia`, que nunca dispara sozinha |
| "monta o reporte da semana" | `reporte-semana`, com `planejar-semana` se a grade estiver ligada |
| `/revisar-sistema` | `revisar-sistema`, que nunca dispara sozinha |
| `/publicar` | `publicar`, que nunca dispara sozinha |
| "onde parei na X" | `estado_demanda.py` |
| "revisa esse texto", "posso subir isso?", "isso está pronto?" | agentes `redator`, `seguranca`, `qa` |
| "revisa o caderno", "isso dá trabalho toda vez" | agentes `curador`, `kaizen` |
| duplo clique | `instalar.cmd`, `verificar.cmd`, `atualizar.cmd` |

### Um dia comum

1. Você abre o Claude Code na pasta do caderno, e a abertura traz o remoto e mostra o que está
   aberto.
2. Pede o briefing, aprova as prioridades que a `planejar-dia` propõe e, se o time faz daily,
   pede a daily e cola o bloco no grupo.
3. Chega um chamado: você cola o texto, a demanda nasce com o trilho escolhido, e a análise para
   no portão esperando o seu OK.
4. Você constrói com o Claude na frente certa, e o auditor da frente dá a segunda opinião.
5. Depois de uma reunião, cola as anotações e a ata sai pronta, com o conhecimento espalhado.
6. Valida no ambiente, fecha a demanda e o aprendizado vai para o baú sem você pedir.
7. Roda `/publicar`, confere a lista do que vai entrar e dá o OK.
8. Ao longo do dia, o diário ganha sozinho a seção "Registro automático". Ao encerrar, se a
   narrativa ficou vazia, o hook lembra uma vez e o Claude escreve a partir do log.
9. Você roda `/fechar-dia`: o fechamento compara o plano do dia com o que o log mostra, escreve a
   diferença e o próximo passo, e sela o dia, que não muda mais.

## Onde as coisas ficam

O mapa completo das pastas está na [Estrutura do README](README.md#estrutura). Três delas pedem
cuidado porque não se comportam como as outras: `entrada/` guarda o que chega de fora exatamente
como chegou, `local/` guarda o material bruto e o log, fora do git, e `espelho/` guarda a cópia de
leitura dos ambientes, também fora do git.
