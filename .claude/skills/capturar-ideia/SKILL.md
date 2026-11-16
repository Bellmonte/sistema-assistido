---
name: capturar-ideia
description: Registra uma ideia de iniciativa (melhoria, ferramenta, projeto paralelo) como uma linha no índice IDEIAS.md, sem pasta e sem página, e idealiza a ideia que amadureceu, criando a página própria com problema, resultado esperado e definição de pronto. Use quando o usuário disser "tive uma ideia", "anota essa ideia", "e se a gente fizesse", "essa ideia amadureceu" ou "vamos idealizar". Módulo opcional iniciativas, ligado em sistema/config.json.
---

# Skill: capturar-ideia

## Antes de tudo

Confira que o módulo `iniciativas` está ligado (`modulos.iniciativas.ligado` em
`sistema/config.json`). Desligado, diga isso em uma frase, aponte a `.claude/rules/modulos.md` e
pare. O script também se recusa a agir com o módulo desligado.

## Modo 1: ideia nova

A ideia custa uma linha. Ela não ganha pasta, página nem repositório, e por isso pode ser anotada sem
cerimônia.

1. Escolha um nome curto em kebab-case, sem acento, e procure duplicata no índice antes de gravar:
   `python .claude/scripts/iniciativas.py listar`. Ideia parecida com uma que já existe vira
   complemento da linha que existe, e não linha nova.
2. Grave: `python .claude/scripts/iniciativas.py ideia <slug> --titulo "<título>" --passo "<próximo passo>"`.
3. Responda numa frase o que ficou registrado. Nada de perguntar mais do que o necessário: o que não
   se sabe da ideia fica como não sabido.

## Modo 2: idealizar

A ideia amadureceu quando já dá para dizer qual dor ela resolve e como se sabe que acabou.

1. `python .claude/scripts/iniciativas.py idealizar <slug>` cria a página em
   `modulos.iniciativas.pasta_paginas` e liga a linha do índice a ela por wikilink.
2. Preencha com o usuário as quatro seções da página: problema, resultado esperado, definição de
   pronto e fora de escopo. A definição de pronto é uma lista de critérios verificáveis, e trabalho
   de dados segue a `.claude/rules/trabalho-de-dados.md`. O que ele não souber fica escrito como não
   sabido, e nunca inventado para fechar a estrutura.
3. Termine dizendo se há vaga no WIP. Abrir é outro passo, a `abrir-iniciativa`.

## Guardrails

- Uma ideia não vira pasta nem página antes de ser idealizada.
- Dado real, nome de pessoa e conteúdo corporativo não entram no índice nem na página, pela
  `.claude/rules/seguranca.md`.
