# O que fazer quando

Este guia é para o dia a dia, organizado pela situação em que você está. Ele não explica como o
sistema funciona por dentro: isso fica no [README](README.md) e no [CLAUDE.md](CLAUDE.md). Aqui
você acha a frase para dizer ao Claude e o que esperar de volta.

Tudo começa do mesmo jeito: abrir o Claude Code na pasta do caderno. Você fala em linguagem
natural, e os comandos com barra (`/abrir-demanda`, `/publicar`) são atalhos para quando quiser
ser direto.

## Quero instalar numa máquina nova

No Windows, dê dois cliques no `instalar.cmd`. Ele confere Python, Git e Claude Code, oferece
instalar o que faltar, liga a trava de segredo no commit, cria a configuração desta máquina e
termina conferindo tudo. Se algum passo falhar, abra o Claude Code na pasta e diga em qual foi,
por exemplo "o instalar.cmd falhou no passo 2". No Linux e no Mac, siga o passo a passo manual da
seção Começar do README.

## Começou o dia

Basta abrir a sessão. O hook de abertura traz o que mudou no remoto (`git pull --ff-only`) e põe
na mesa as demandas abertas, as que esperam terceiro e os dias que ficaram sem narrativa. O mesmo
retrato fica em `PAINEL.md`, na raiz, para olhar fora da conversa.

Se a abertura avisar que o pull não passou, pare antes de mexer em arquivo e peça "me mostra o
que está pendente no git". Quase sempre é trabalho desta máquina que ainda não subiu, ou falta de
rede.

Para a daily, diga "monta a daily". A `reporte-dia` lê o log automático e o diário e devolve um
bloco pronto para colar.

## Chegou uma demanda

Cole o texto do chamado, do e-mail ou da conversa e diga "abre essa demanda", ou use
`/abrir-demanda`. O Claude cria a pasta, grava o prazo e escolhe o trilho (direto, curto, longo ou
incidente), sempre dizendo o motivo. Se discordar do trilho, diga qual prefere e ele troca.

Material que veio junto (planilha, PDF, print) vai para `local/<demanda>/`, fora do git. O
registro da demanda cita o caminho, e o conteúdo nunca sai da máquina.

## Quero entender o pedido antes de construir

Diga "analisa a demanda" ou use `/analisar-especificacao`. Ela confronta o pedido com o que existe
de fato e para no primeiro portão com uma de três saídas: o plano viável, o impedimento
documentado ou a pergunta que falta responder. Nada é construído antes do seu OK.

## Não lembro onde parei numa demanda

Diga "onde parei na TSK-1042" ou "o que falta na TSK-1042". O Claude roda o
`.claude/scripts/estado_demanda.py`, que junta os documentos da pasta, os marcadores, as caixas
marcadas, o log do dia e os commits, e responde pelas fontes, sem pedir que você conte. Ele só
pergunta o que nenhuma fonte responde.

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
guarda no lugar certo do baú e responde com o caminho. Se o que você disse contradiz algo
registrado, as duas versões ficam escritas com data e a nota sai marcada para você decidir.

## Quero publicar o que foi feito

Diga "publica" ou use `/publicar`. Ela só roda quando você pede. Antes de qualquer commit, lista o
que mudou, aponta o que tem cara de segredo ou de dado bruto, adiciona arquivo por arquivo e
espera o seu OK. Push forçado é negado de qualquer jeito.

## Uma demanda travou, ou parou de fazer sentido

Travou em outra pessoa: diga "marca a demanda X como aguardando fulano desde hoje". O Claude cria
o `AGUARDANDO.md`, e a demanda sai da conta de esquecidas. Parou por decisão: diga "arquiva a
demanda X". O `ARQUIVADO.md` tira a demanda da cobrança sem apagar nada, e remover o marcador
devolve tudo ao painel.

## Quero uma segunda opinião

Cada agente revisa em contexto isolado, aponta e não conserta. "Revisa esse texto antes de eu
mandar" chama o `redator`. "Posso subir isso?" chama o `seguranca`. "Isso está pronto?" chama o
`qa`, que confere o critério item a item. "Revisa o caderno" chama o `curador`. "Isso dá trabalho
toda vez" chama o `kaizen`, que propõe skill, agente, hook, regra ou nada, sempre com a contagem
de vezes que o atrito apareceu. Cada um guarda o que aprendeu em `.claude/agent-memory/`, que viaja
com o git. Quem decide o que entra é você.

## Fim da semana

Diga "monta o reporte da semana". A `reporte-semana` gera a página da semana em PDF, com o e-mail
para o gestor, e encadeia a `planejar-semana`, que monta a grade da semana seguinte e já deixa o
"Hoje" de cada daily preparado.

## O sistema não registrou alguma coisa

O log automático (`local/.log/`) registra escrita feita pelas ferramentas de edição, por comando
de shell e, depois de cada comando, o que um script gravou nas pastas do caderno, achado pela data
de modificação. Fica de fora o que acontece no repositório de código com caminho montado dentro do
script, e o que uma ferramenta externa grava sem passar pelo Claude. O limite está descrito em
`conhecimento/decisoes/log_automatico_nao_ve_escrita_por_script.md`. Quando acontecer, diga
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

Dê dois cliques no `atualizar.cmd`. Ele busca a versão nova do modelo (no remoto `upstream`, se
você tiver um, ou no GitHub), mostra o plano e pede confirmação. A troca respeita a fronteira
declarada em `sistema/ferramenta.json`: skills, agentes, hooks e scripts do modelo são trocados,
depois de um backup em `local/backup-ferramenta/`, e o seu conteúdo nunca é tocado. `CLAUDE.md`,
`README.md` e `sistema/config.json` ficam como você deixou, com a versão nova ao lado como `.novo`.
Para trazer o que interessa, diga "compara o CLAUDE.md com o CLAUDE.md.novo".

Nada é commitado na atualização. Confira com `git status` e publique quando estiver satisfeito.
Para só ver o que mudaria, rode `atualizar.cmd --simular`.

## Quero mudar um parâmetro

Os parâmetros moram em `sistema/config.json`, e cada seção explica a si mesma: quantos dias até
uma demanda contar como esquecida, os nomes das gavetas, se a abertura faz pull, se a frente de
Power BI está ligada. O que é só desta máquina, como o caminho do repositório de código, vai em
`sistema/config.local.json`, que fica fora do git. Depois de mexer, rode o `verificar.cmd`.

## Alguma coisa deu errado e não sei o quê

Rode o `verificar.cmd`. Ele só lê e devolve, item a item, OK ou FALTA com o comando de correção.
Se ainda assim não ficar claro, abra o Claude Code na pasta e diga "roda o verificar e me explica
o que falta".

## Rotinas

### O que roda sozinho

| Quando | O que acontece | Quem faz |
|---|---|---|
| ao abrir a sessão | pull do remoto, demandas abertas e esperas na mesa, `PAINEL.md` regravado | `abrir_dia.py` |
| a cada pedido | a hora e um trecho curto já mascarado no log de pedidos | `log_pedido.py` |
| antes de cada escrita | barra segredo e dado pessoal indo para o git, e protege `entrada/` e o dia fechado | `guarda_escrita.py` |
| a cada escrita de arquivo | uma linha no log do dia, com demanda e etapa da esteira, inclusive o que um script gravou | `log_acao.py` |
| ao fim de cada resposta | refaz a seção "Registro automático" do diário do dia | `registrar_dia.py` |
| ao fim de cada resposta | segura a tabela de passos que pede algo que já está no disco | `guarda_instrucao.py` |
| ao encerrar a sessão | cobra a narrativa do dia, uma vez, se houve trabalho e só existe a seção gerada | `cobrar_diario.py` |
| ao escrever DAX, M ou relatório do Power BI | confere formatação e estrutura antes de seguir | `valida_formatacao.py`, `valida_pbir.py` |
| a cada commit | barra segredo, dado pessoal, tipo de arquivo sensível e área local no staging | `.githooks/pre-commit` |

### O que roda sob comando

| Você diz | Roda |
|---|---|
| "abre essa demanda" | `abrir-demanda` |
| "analisa a demanda" | `analisar-especificacao` |
| "fecha a demanda" | `fechar-demanda`, com `capturar-conhecimento` e `capturar-valor` |
| "faz a ata" | `ata-reuniao` |
| "anota que..." | `capturar-conhecimento` |
| "monta a daily" | `reporte-dia` |
| "fecha o dia" | `fechar-dia`, só por comando |
| "monta o reporte da semana" | `reporte-semana`, com `planejar-semana` |
| "publica" | `publicar`, só por comando |
| "onde parei na X" | `estado_demanda.py` |
| "revisa esse texto", "posso subir isso?", "isso está pronto?" | agentes `redator`, `seguranca`, `qa` |
| "revisa o caderno", "isso dá trabalho toda vez" | agentes `curador`, `kaizen` |
| duplo clique | `instalar.cmd`, `verificar.cmd`, `atualizar.cmd` |

### Um dia comum

1. Você abre o Claude Code na pasta do caderno, e a abertura traz o remoto e mostra o que está
   aberto.
2. Pede a daily e cola o bloco no grupo do time.
3. Chega um chamado: você cola o texto, a demanda nasce com o trilho escolhido, e a análise para
   no portão esperando o seu OK.
4. Você constrói com o Claude na frente certa, e o auditor da frente dá a segunda opinião.
5. Depois de uma reunião, cola as anotações e a ata sai pronta, com o conhecimento espalhado.
6. Valida no ambiente, fecha a demanda e o aprendizado vai para o baú sem você pedir.
7. Pede para publicar, confere a lista do que vai entrar e dá o OK.
8. Ao longo do dia, o diário ganha sozinho a seção "Registro automático". Ao encerrar, se a
   narrativa ficou vazia, o hook lembra uma vez e o Claude escreve a partir do log.
9. Você diz "fecha o dia": o fechamento compara a daily com o que o log mostra, escreve a diferença
   e o próximo passo, e sela o dia, que não muda mais.

## Onde as coisas ficam

| Pasta | O que guarda |
|---|---|
| `demandas/` | o trabalho, uma pasta por demanda |
| `diario/` | a narrativa de cada dia, com a seção "Registro automático" escrita sozinha; o log bruto mora em `local/.log/`, fora do git |
| `conhecimento/` | o baú: padrões, modelos, runbooks, decisões e referências |
| `gerencial/` | daily, semana, prontuário dos objetos, valor e reuniões |
| `contexto/` | empresa, glossário, stack e método |
| `local/` | material bruto recebido, fora do git |
| `sistema/` | configuração, a fronteira da ferramenta e o painel do Obsidian |
| `.claude/` | skills, agentes, regras por tema, hooks, scripts e a memória dos agentes |
