---
name: abrir-iniciativa
description: Abre uma iniciativa idealizada, ou retoma uma pausada, respeitando o limite de WIP do módulo iniciativas. Sem vaga, a iniciativa fica no índice IDEIAS.md (entra como ideia se ainda não estava lá) e a resposta diz isso na hora, com as ativas que ocupam a vaga. Use quando o usuário disser "vamos começar aquela iniciativa", "abre o projeto X", "retoma a X". Módulo opcional iniciativas, ligado em sistema/config.json.
---

# Skill: abrir-iniciativa

## Antes de tudo

Confira que o módulo `iniciativas` está ligado. Desligado, diga isso em uma frase, aponte a
`.claude/rules/modulos.md` e pare.

## Fluxo

1. Rode `python .claude/scripts/iniciativas.py abrir <slug>` e leia a saída.
2. Pela saída:

   | Código | O que aconteceu | O que dizer |
   |---|---|---|
   | 0 | aberta, ou retomada da pausa | o WIP agora, numa linha |
   | 3 | sem vaga no WIP | que não há vaga, quais ativas ocupam, e que a iniciativa ficou no índice como ideia ou como estava. Ofereça fechar ou pausar uma ativa, sem decidir qual |
   | 4 | há vaga, mas ainda é ideia | ofereça idealizar antes, pela `capturar-ideia` |
   | 2 | recusado (já fechada, nome fora do padrão) | o motivo que o script deu |

3. Aberta, leia a definição de pronto da página e devolva o primeiro passo concreto. Não crie pasta,
   repositório nem demanda sem o usuário pedir.

## Guardrails

- O limite de WIP é do usuário (`modulos.iniciativas.limite_wip`). A skill não fura o limite nem
  propõe subir o número para caber.
- Qual ativa pausar ou fechar para abrir vaga é decisão do usuário.
