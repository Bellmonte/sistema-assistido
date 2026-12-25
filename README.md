# sistema-assistido

Um sistema de trabalho com Claude Code para quem vive de demanda: chamado, task de sprint,
projeto de BI, incidente. Ele conduz cada demanda do pedido até a entrega, registra sozinho o que
foi feito, guarda o que se aprendeu e mostra o que aquilo valeu. Tudo mora num repositório git, que
o sistema chama de caderno e que também abre como cofre do Obsidian, e as ferramentas (skills,
agentes e hooks) vêm junto em `.claude/`. Trocar de máquina é clonar e rodar o instalador.

Nasceu do uso diário de um analista de dados ao longo de centenas de demandas reais, e foi
generalizado para servir a qualquer pessoa ou time.

## O problema

Com o Claude Code, construir ficou rápido. O que continua lento é o resto: entender direito o
pedido antes de começar, saber quando parar para validar, documentar na medida certa, lembrar o
que foi feito na semana para a daily e para o gestor, e não aprender a mesma lição duas vezes. Sem
um método, cada sessão começa do zero e cada demanda é documentada de um jeito.

## O que ele faz

**Conduz a demanda por uma esteira com dois portões.** A abertura passa o pedido por sete sinais
objetivos e escolhe o trilho. A análise confronta o pedido com a realidade técnica e para no
primeiro portão, o GATE 1, antes de qualquer construção. A validação no ambiente real é o segundo
portão, o GATE 2, antes de fechar.

```
abrir-demanda → analisar-especificacao [GATE 1] → frente de desenvolvimento → auditor
             → validação [GATE 2] → fechar-demanda → capturar-conhecimento + capturar-valor → publicar
```

**Documenta na proporção do trabalho.** Cada trilho tem o seu conjunto de documentos, e o incidente
entra por fora da abertura, pela `registrar-incidente`:

| Trilho | Quando | Documentos |
|---|---|---|
| DIRETO | já chegou resolvido, ou ajuste trivial | `solicitacao.md` → `fechamento.md` |
| CURTO | o padrão: até um sinal aceso na triagem | `solicitacao.md` → `contexto.md` → `fechamento.md` |
| LONGO | dois ou mais sinais: épico, greenfield, multi-frente, homologação | `solicitacao` → `contexto` → `plano` → filhas → `entrega` → `documentacao` → `valor` |
| INCIDENTE | quebra não planejada | `solicitacao` (relato) → `contexto` (causa raiz) → `fechamento` (estabilização e prevenção) |

**Registra sem ninguém lembrar.** Os hooks gravam cada escrita de arquivo num log diário, cobram a
narrativa do dia antes de a sessão terminar e põem na mesa, ao abrir, o que está aberto e o que
ficou sem registro. A daily e a semanal são derivadas desse log e do diário, e por isso saem
montadas mesmo depois de dias sem ninguém rodar nada. A lista de cada hook, com o momento em que
roda, está na seção [Rotinas do GUIA](GUIA.md#rotinas).

**Aprende e mede.** Todo fechamento passa o aprendizado reaproveitável para o baú
(`conhecimento/`), acrescenta uma linha no prontuário do objeto tocado (`gerencial/objetos/`) e
registra o valor entregue. O prontuário mostra o que nenhum registro por chamado enxerga:
retrabalho, tempo de homologação, histórico de devolutiva de cada dashboard ou aplicação.

**Fala com o negócio.** O documento de fechamento é escrito para o solicitante, sem nome de objeto
técnico. O técnico fica nos arquivos internos da demanda.

## Começar

**Pré-requisitos:** [Claude Code](https://code.claude.com), Git e Python 3.8 ou mais novo no PATH
(os hooks são scripts Python). Opcional: [Obsidian](https://obsidian.md), para navegar o caderno
como cofre; nada depende dele nem de plugin.

**Custo:** o sistema é gratuito. O Claude Code precisa de um plano pago do Claude ou de acesso pela
API, e o plano gratuito não serve.

**Crie o seu repositório a partir deste.** Use o botão **Use this template** no GitHub, ou clone e
aponte para um repositório seu, de preferência privado, porque é ali que o seu trabalho vai morar:

```bash
git clone https://github.com/Bellmonte/sistema-assistido.git meu-caderno
```

Depois disso há dois caminhos, e os dois chegam no mesmo lugar.

### No Windows: duplo clique

Três arquivos na raiz cuidam da instalação e da manutenção, com passos numerados e diagnóstico em
português. No Linux e no Mac eles não rodam, e o caminho é o manual, logo abaixo.

| Arquivo | O que faz |
|---|---|
| `instalar.cmd` | confere Python, Git e Claude Code, oferece instalar pelo `winget` o Python e o Git que faltarem e mostra o comando de instalação do Claude Code, liga a trava de segredo, cria a configuração desta máquina, copia a persona global se ela não existir e termina conferindo tudo |
| `verificar.cmd` | só lê: devolve OK, FALTA ou AVISO para cada item, com o comando de correção ao lado, e roda a bateria de teste dos hooks |
| `atualizar.cmd` | traz a versão nova da ferramenta, do remoto `upstream` ou do GitHub, com backup datado, trocando só o que é ferramenta e preservando o seu conteúdo e a sua configuração |

Se algum passo falhar, abra o Claude Code na pasta e diga em qual foi, por exemplo "o
instalar.cmd falhou no passo 2". Ele lê os scripts e resolve com você. Terminada a instalação,
troque os campos entre `<>` da persona que ela copiou para `~/.claude/CLAUDE.md` e siga do passo 4
abaixo.

### Em qualquer sistema: o caminho manual

**1. Confira o ambiente.** `python .claude/scripts/manutencao/verificar.py` faz a mesma
conferência do `verificar.cmd`, em qualquer sistema.

**2. Ligue a trava de segredo.** O `core.hooksPath` é configuração local e não vem no clone:

```bash
git config core.hooksPath .githooks
```

**3. Copie a persona global.** Edite `conhecimento/modelos/CLAUDE-global.md` com o seu nome e o seu
jeito de trabalhar, e copie para `~/.claude/CLAUDE.md`, ou junte com o que já estiver lá, se você
tiver um. Ela vale em todo projeto; o `CLAUDE.md` da raiz vale só aqui.

**4. Conte ao caderno onde você está.** Preencha `contexto/empresa.md`, `stack.md`, `metodo.md` e
`glossario.md`. Pode ser aos poucos: o caderno usa o que estiver lá.

**5. (Opcional) Aponte o repositório de código.** Se o trabalho acontece em outro repositório
(dashboards, aplicação), copie `sistema/config.local.exemplo.json` para `sistema/config.local.json`
(fora do git, e no Windows o instalador já o criou) e ponha o caminho dele em
`registro.repo_trabalho`. O log passa a cobrir os dois.

**6. Abra a primeira demanda.** Na raiz do caderno:

```bash
claude
```

e peça `/abrir-demanda` colando o texto do chamado. O resto da esteira segue dali. Um exemplo de
demanda completa, do pedido ao fechamento, está em [`exemplos/`](exemplos/).

A partir daqui, o [GUIA.md](GUIA.md) diz o que fazer em cada situação do dia a dia, e os demais
parâmetros (dias até uma demanda contar como esquecida, nomes das gavetas, pull na abertura, frentes
ligadas) ficam em `sistema/config.json`, com a explicação de cada seção no próprio arquivo.

### Atualizar

A fronteira entre ferramenta e conteúdo está escrita em `sistema/ferramenta.json`, e é ela que
deixa atualizar sem medo. Skills, agentes, hooks e scripts que vêm do repositório original são
trocados. `demandas/`, `diario/`, `conhecimento/`, `gerencial/`, `contexto/`, `local/` e `espelho/`
nunca perdem nada, e em `conhecimento/modelos/` e `conhecimento/padroes/` a atualização só
acrescenta o arquivo que falta ou deixa a versão nova ao lado como `.novo`. `CLAUDE.md`,
`README.md` e `sistema/config.json` ficam como você deixou, com a versão nova ao lado como `.novo`.
Skill ou hook que você mesmo criou fica de fora da lista e também não é tocado.

No Windows, o `atualizar.cmd` faz a troca por duplo clique. Fora dele,
`python .claude/scripts/manutencao/atualizar.py` faz o mesmo, e nos dois casos `--simular` só
mostra o plano. Quem clonou direto deste repositório também pode usar o git:
`git remote add upstream https://github.com/Bellmonte/sistema-assistido.git` deixa o atualizador
buscar a versão nova pelo remoto, sem baixar zip.

O passo a passo para uma segunda máquina está em
[`conhecimento/runbooks/processo_instalar_maquina_nova.md`](conhecimento/runbooks/processo_instalar_maquina_nova.md),
e o guia de uso pelo terminal em
[`conhecimento/runbooks/infra_claude_code_pelo_terminal.md`](conhecimento/runbooks/infra_claude_code_pelo_terminal.md).

## Skills e agentes

**Núcleo**, para qualquer stack:

| Skill | Para |
|---|---|
| `abrir-demanda` | criar a pasta, gravar o SLA e decidir o trilho |
| `analisar-especificacao` | confrontar o pedido com a realidade técnica (GATE 1) |
| `fechar-demanda` | fechamento no peso do trilho, prontuário do objeto, captura de conhecimento e valor |
| `capturar-conhecimento` | destilar o aprendizado para o baú, com a nota pendente até você validar |
| `capturar-valor` | registrar o valor entregue e atualizar o consolidado |
| `publicar` | commit e push revisados: lista, sinaliza o suspeito e espera o OK. Só por `/publicar`, nunca dispara sozinha |
| `registrar-incidente` | transformar uma quebra em registro rastreável e aprendizado |
| `reconciliar-bases` | isolar as linhas que fazem duas bases não baterem |
| `ata-reuniao` | ata a partir das anotações da reunião, com o conhecimento espalhado pelo caderno |
| `gerar-mockup-validacao` | mockup HTML para validar uma solução visual ou estrutural |
| `briefing` | o contexto do dia sem priorizar: prazo, onde parou, o que está parado e o que escorregou |
| `planejar-dia` | até três prioridades com motivo, o que fica de fora e o contador do que escorregou |
| `reporte-dia` | a daily, derivada do log e do diário |
| `fechar-dia` | compara o plano do dia com o log, escreve a diferença e sela o dia. Só por `/fechar-dia`, nunca dispara sozinha |
| `reporte-semana` | o resumo da semana em uma página, em PDF, com o e-mail para o gestor. O PDF sai pelo Edge, então essa parte pede Windows |
| `planejar-semana` | opcional, para quem trabalha em sprint: a grade dia a dia da próxima semana |
| `revisar-sistema` | a rodada de manutenção com o curador, a contagem dos achados e a correção aprovada. Só por `/revisar-sistema`, nunca dispara sozinha |

**Agentes do núcleo.** Cada um roda em contexto isolado, aponta e não conserta, e guarda o que
aprendeu na própria memória em `.claude/agent-memory/`, versionada:

| Agente | Para |
|---|---|
| `redator` | o texto que sai para outra pessoa, nas regras de escrita do caderno e no tom de quem vai ler |
| `seguranca` | segredo, dado pessoal e terceiro antes de qualquer coisa sair |
| `qa` | o veredito de pronto contra o critério escrito, item a item |
| `curador` | organização do caderno, com cada achado numa classe e o repetido três vezes virando decisão |
| `kaizen` | o atrito do próprio sistema, com a proposta de skill, agente, hook ou regra e a contagem que a justifica |
| `auditor-valor` | as alegações de valor antes de entrarem no consolidado |

**Frentes opcionais.** Cada uma liga e desliga em `frentes`, no `sistema/config.json`, e o núcleo
segue igual sem elas:

| Frente | Skills | Auditor |
|---|---|---|
| Power BI | `modelagem-dados` · `medidas-dax` · `montar-visuais` · `legibilidade-ia` · `auditar-performance` | `auditor-pbi` |
| Aplicação | `desenvolver-app` · `validar-tela` | `auditor-app` |

A `auditar-performance` roda só por `/auditar-performance` e nunca dispara sozinha. Com a frente em
`false`, os hooks dela param de conferir, e o verificador e o atualizador deixam os arquivos dela de
lado. Para tirar a frente Power BI de vez, apague também as cinco skills e o `auditor-pbi`. As
entradas de `valida_pbir.py` e `valida_formatacao.py` no `.claude/settings.json` podem ficar,
porque com a frente desligada elas saem sem fazer nada, e a próxima atualização traria as duas de
volta. Frente nova (SQL, automação, engenharia de dados) segue o mesmo desenho: uma skill por
etapa, um auditor somente leitura e um padrão.

## Módulos opcionais

O que só uma parte das pessoas usa vem como módulo, ligado na seção `modulos` do
`sistema/config.json`. Para ligar, troque `ligado` para `true` no módulo (ou escreva só
`"horas": true`) e rode o `verificar.cmd`, ou o `verificar.py` fora do Windows. Desligado, o
módulo não age, e o verificador e o atualizador deixam os arquivos dele de lado.

| Módulo | Padrão | Para | Por onde |
|---|---|---|---|
| `prazos` | ligado | avisar da demanda com prazo perto ou vencido, na abertura, ao abrir a demanda e no briefing | `prazos.py` |
| `iniciativas` | desligado | ideias num `IDEIAS.md` de uma linha cada, página só ao idealizar e limite de iniciativas ativas | `capturar-ideia`, `abrir-iniciativa` |
| `fechamento_iniciativa` | desligado | fechar a iniciativa como concluída, pausada ou arquivada, com o veredito do `qa` | `/fechar-iniciativa`, que nunca dispara sozinha |
| `horas` | desligado | reporte do mês por demanda, pelo log local e pelo apontamento manual | `reporte-horas` |
| `bpmn` | desligado | arquivo `.bpmn` a partir da descrição do processo | `processo-bpmn` |
| `pdf` | desligado | markdown para `.docx` e PDF, com capa e sumário (pede `python-docx`, e Word ou LibreOffice para o PDF) | `documento-pdf` |
| `infografico` | desligado | peça de uma página com paleta neutra, em HTML e PNG | `infografico` |
| `cientista` | desligado | agente de estatística, previsão e experimento, com linha de base e faixa | agente `cientista` |

O detalhe de cada um está em [`.claude/rules/modulos.md`](.claude/rules/modulos.md).

## Estrutura

```
.claude/          skills, agentes, hooks, scripts e settings, versionados
  rules/            as regras por tema: esteira, roteamento, conduta, documento que sai, dados...
  agent-memory/     o que cada agente aprendeu, um índice por agente
CLAUDE.md         o mapa curto: onde cada coisa mora, as regras por tema e o inegociável
demandas/         o trabalho, uma pasta por demanda, agrupada por gaveta de tipo
diario/           a narrativa do dia, com a seção de registro escrita sozinha a partir do log
conhecimento/     o baú: o que se aprendeu e o que virou regra
  padroes/          a lei: SLA, DAX, visual, aplicação, prompt de agente
  modelos/          os formatos: fechamento, prontuário, reporte, template de demanda
  runbooks/         como fazer
  decisoes/         por que foi assim
  referencias/      apoio
gerencial/        dia/ · briefing/ · semana/ · revisao/ · objetos/ · valor/ · reunioes/ · desempenho/
contexto/         empresa, glossário, stack, método
entrada/          o que chega de fora e é guardado como chegou: entra uma vez e não muda
local/            material bruto recebido e o log bruto (.log/). Fora do git: pode ser lido, nunca sai
espelho/          cópia de leitura dos ambientes. Fora do git
sistema/          config.json e a fronteira da ferramenta (ferramenta.json)
GUIA.md           o que fazer em cada situação, com as rotinas do dia
PAINEL.md         o retrato do dia, regravado a cada abertura. Fora do git
*.cmd             instalar, verificar e atualizar, por duplo clique no Windows
exemplos/         uma demanda completa, para ver o sistema funcionando
```

## Obsidian

O caderno é um cofre válido: basta abrir a pasta no Obsidian. A configuração vem versionada em
`.obsidian/`, junto com um plugin próprio que só monta a barra de atalhos. O painel é o
`PAINEL.md`, markdown gerado pelo hook de abertura, que abre igual no Obsidian ou em qualquer
editor, sem Dataview e sem plugin. Ele fica fora do git, porque é regravado a cada abertura.

## Segurança

Segredo, chave, dado bruto e dado pessoal de terceiro nunca entram em arquivo versionado.
Extração, planilha recebida e export de ambiente vivem em `local/`, que o `.gitignore` cobre. O
controle está na saída: o Claude pode ler o material para trabalhar, e o que fica travado é o
caminho dele até o git. A barreira de escrita segura segredo e dado pessoal antes de o arquivo ser
gravado em pasta versionada, a trava em `.githooks/pre-commit` barra o commit com cara de segredo,
a `publicar` lista e sinaliza antes de adicionar, e as permissões negam leitura de `.env` e de
chave e negam `git push --force`. Detalhe em [SECURITY.md](SECURITY.md) e em
[`.claude/rules/seguranca.md`](.claude/rules/seguranca.md).

## Projetos relacionados

O [claude-worklog](https://github.com/natanaeloliver/claude-worklog) parte da mesma ideia por
outro ângulo. Ele resolve a mecânica de sessão para um time: injeta o contexto da demanda ativa,
trabalha com vários repositórios e várias janelas e se recupera de queda de terminal. O
sistema-assistido resolve o método: como conduzir, documentar, aprender e prestar contas. Os dois
convivem bem.

## Licença

[MIT](LICENSE)
