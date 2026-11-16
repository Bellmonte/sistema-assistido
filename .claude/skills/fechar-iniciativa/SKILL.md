---
name: fechar-iniciativa
description: Fecha uma iniciativa ativa com um de três desfechos legítimos, concluída, pausada ou arquivada. Concluída passa antes pelo veredito do agente qa contra a definição de pronto da página; pausada exige motivo e condição de volta e libera a vaga do WIP; arquivada exige motivo. Use quando o usuário disser "essa iniciativa acabou", "terminei a X", "vamos pausar a X" ou "desisti da X". Módulo opcional fechamento_iniciativa, que depende do iniciativas. Disparada só pelo usuário.
disable-model-invocation: true
---

# Skill: fechar-iniciativa

## Antes de tudo

Confira que os módulos `iniciativas` e `fechamento_iniciativa` estão ligados em
`sistema/config.json`. Com o segundo desligado, o fechamento sem pausa e sem veredito continua
possível direto pelo script (`python .claude/scripts/iniciativas.py fechar <slug> --desfecho concluida`),
e a skill diz isso e para.

## Os três desfechos

Abandono silencioso não é desfecho. Toda iniciativa que sai de ativa sai por um dos três, com o
motivo escrito, e nenhum deles é fracasso: pausar com condição de volta e arquivar com motivo são
decisões tão boas quanto concluir.

| Desfecho | Quando | O que exige |
|---|---|---|
| concluída | a definição de pronto foi cumprida | veredito do `qa` com passa ou passa com ressalva |
| pausada | vale continuar, mas não agora | motivo e condição de volta; a vaga do WIP é liberada |
| arquivada | não vale mais continuar | motivo |

Qual desfecho é decisão do usuário. A skill apresenta o que a página mostra e espera.

## Fluxo

1. Leia a página da iniciativa (`modulos.iniciativas.pasta_paginas`), com a definição de pronto.
2. **Concluída.** Chame o agente `qa` com a definição de pronto e o que foi entregue. Ele devolve o
   veredito item a item, com evidência. Mostre ao usuário e, com o OK, grave na página a seção
   `## Veredito do qa`, começando pela frase do veredito (passa, passa com ressalva ou não passa) e
   com a tabela dele. Com não passa, a iniciativa continua ativa e a resposta diz o que falta.
3. **Pausada.** Pergunte o motivo e a condição de volta, se o usuário ainda não disse.
4. **Arquivada.** Pergunte o motivo, se ainda não foi dito.
5. Rode `python .claude/scripts/iniciativas.py fechar <slug> --desfecho <desfecho> --motivo "<motivo>" --volta "<condição>"`.
   O script recusa pausa sem motivo e sem volta, e concluída sem o veredito gravado quando
   `modulos.fechamento_iniciativa.exigir_veredito_qa` está ligado.
6. Responda com o desfecho e o WIP que ficou. Se havia iniciativa esperando vaga, diga que agora
   há vaga, sem abrir nada sozinho.

## Retomar

Pausada volta pela `abrir-iniciativa`, que confere a vaga como em qualquer abertura.
