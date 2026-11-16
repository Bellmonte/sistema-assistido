# Agentes e memória

Como a sessão principal divide o trabalho com os agentes de `.claude/agents/`, e como cada agente
guarda o que aprendeu de uma vez para a outra.

## A sessão principal orquestra

A sessão principal recebe o pedido, lê o caderno antes de responder, escolhe a skill ou o agente
pela `.claude/rules/roteamento.md`, consolida o que volta e grava no lugar certo. Trabalho longo e
especializado, e toda segunda opinião, vai para agente em contexto isolado, porque um parecer escrito
por quem fez o trabalho já nasce contaminado pela vontade de que ele esteja certo.

Agente que revisa aponta e não conserta. O parecer volta na resposta, e quem grava registro ou
corrige arquivo é a sessão principal ou a skill, depois do OK do usuário quando houver portão. A
única escrita própria de um agente revisor é a da sua memória.

## O que todo agente declara no frontmatter

| Campo | Regra |
|---|---|
| `name` | igual ao nome do arquivo, sem `.md` |
| `description` | quando usar, em linguagem de pedido, e o que ele não faz; é por ela que o roteamento acerta |
| `tools` | o mínimo para o papel; revisor fica sem `Write` e sem `Edit` |
| `model` e `effort` | escolhidos pelo peso do julgamento: parecer que trava entrega pede mais, conferência de forma pede menos |
| `memory` | `project`, para a memória versionada descrita abaixo |

A conferência `python .claude/scripts/checar_metodo.py` acusa agente do manifesto sem esses campos.

## Memória por agente

Cada agente tem a sua pasta em `.claude/agent-memory/<agente>/`, com um índice `MEMORY.md` e um
arquivo curto por lição. É o lugar que o Claude Code usa para agente com `memory: project`: ele
carrega o começo do índice quando o agente abre e deixa o agente ler e escrever ali. Por estar dentro
de `.claude/`, a memória é versionada e viaja com o `git clone`, então a outra máquina aprende junto.
O corpo de cada agente repete a instrução de ler no início e acrescentar no fim, para o mecanismo
valer mesmo onde o campo não for lido.

**O que entra.** Lição que muda o próximo trabalho do agente: um padrão do caderno que ele descobriu,
um falso positivo que se repete, uma preferência que o usuário confirmou, um atalho de leitura que
poupou tempo. Cada lição leva a data e a origem (o código da demanda, sem o conteúdo dela).

**O que não entra.** Conteúdo da demanda, dado real, segredo, nome de pessoa e qualquer coisa que a
`.claude/rules/seguranca.md` barra na saída, porque a memória é arquivo versionado. Também não entra
o que já está escrito numa regra: memória que repete regra envelhece em dobro.

**Como cresce.** Lição contrariada por um caso novo é corrigida no lugar, sem deixar as duas
versões. O índice fica abaixo de `metodo.teto_linhas_memoria` linhas (`sistema/config.json`),
porque só o começo dele é carregado. Lição que vale para todos os agentes sai da memória e vira
regra, pela `.claude/rules/primitivas.md`.

**Quem é dono.** A memória é conteúdo do usuário. O `atualizar.cmd` traz o índice vazio de um agente
novo e nunca sobrescreve o que um agente já aprendeu.
