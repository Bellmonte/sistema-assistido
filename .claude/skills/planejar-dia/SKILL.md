---
name: planejar-dia
description: Planeja o dia com no máximo três prioridades, cada uma com o motivo e o critério de feito, mais o que fica de fora e o que escorregou de planos anteriores, com o contador de quantas vezes seguidas cada prioridade já foi planejada. Propõe, espera o OK e grava na seção Hoje de gerencial/dia/, que é o que a fechar-dia compara com o log à noite. Use quando o usuário disser "planeja meu dia", "o que eu faço primeiro", "por onde eu começo" ou pedir prioridade. A grade da semana é a planejar-semana, opcional. Transversal.
---

# Skill: planejar-dia

## Papel

A terceira parte da abertura. O hook põe os números na mesa, a `briefing` dá contexto, e aqui
isso vira o que fazer primeiro. O plano gravado é o que a `fechar-dia` lê no fim do dia para
comparar o planejado com o feito, e essa diferença é a informação mais útil do fechamento.

## Princípio

**Prioridade é decisão do usuário.** A skill propõe com motivo e só grava depois do OK. A exceção
é quando ele já disse a prioridade no pedido ("planeja o dia, primeiro a TSK-1042"): aí ela está
decidida, a skill organiza o resto em volta e grava direto.

**Pouco e cumprível vence muito e abandonado.** No máximo `ritmo.prioridades_max` prioridades
(três, por padrão). O resto vai escrito em "Fica de fora", para a escolha ficar visível. Horário
só aparece quando é duro de verdade, como uma reunião marcada.

**O que escorregou é contado, e não escondido.** Prioridade que volta dia após dia carrega a
marca de quantas vezes seguidas já foi planejada. A partir de `ritmo.escorregou_vira_pergunta`
vezes (três, por padrão), ela vira pergunta: corta, quebra menor ou muda de dono.

## Fontes

| O quê | Onde |
|---|---|
| contador e último plano | `python .claude/scripts/plano_dia.py`, que lê os planos anteriores e conta o que escorregou |
| o estado do dia | o briefing de hoje em `gerencial/briefing/`; sem ele, `python .claude/scripts/briefing.py` sem gravar |
| prazo duro e próximo passo | as seções Prazo e Onde paramos do briefing |
| a grade da semana | só com `ritmo.grade_semanal` ligado: a linha do dia que o `plano_dia.py` mostra |

## Fluxo

1. **Leia as fontes.** Rode o `plano_dia.py` e leia o briefing. O que tem prazo hoje ou hora dura
   entra primeiro.
2. **Monte a proposta.** Até três prioridades, cada uma com o motivo em uma frase e o critério de
   feito concreto o bastante para a `fechar-dia` dizer se saiu. Cite o código da demanda quando
   houver, porque é por ele que o contador reconhece a prioridade no dia seguinte. Depois, o que
   fica de fora e por quê.
3. **Marque o que escorregou.** Prioridade que veio do último plano leva a contagem que o script
   mostrou ("2ª vez seguida"). Na vez que vira pergunta, faça a pergunta junto da proposta.
4. **Portão.** Apresente e espere. O usuário troca, corta ou aprova. Prioridade dada no pedido pula
   este passo.
5. **Grave** no plano do dia (`fechamento.plano_do_dia`, por padrão `gerencial/dia/AAAA-MM-DD.md`),
   no molde abaixo, com Edit se o arquivo já existe. A seção `## Hoje` é desta skill; a daily da
   `reporte-dia`, quando houver, fica na seção `## Daily` do mesmo arquivo e não é tocada.
   Replanejar no mesmo dia troca a seção `## Hoje` e anota a mudança em uma linha no fim dela.
6. **Responda** com as prioridades aprovadas, uma linha cada, e o caminho gravado.

## Molde

```markdown
---
tipo: dia
data: AAAA-MM-DD
---

# Dia DD-MM-AAAA

## Hoje
1. **TSK-1042 filtro de região no painel.** Por que agora, em uma frase. Feito quando: critério verificável.
2. ...
3. ...

## Fica de fora
- O que foi considerado e não entrou, com o motivo em meia linha.

## Escorregou
- **TSK-1042**, 3ª vez seguida no plano: corta, quebra menor ou muda de dono.
```

O título da seção do plano é o de `fechamento.secao_do_plano` (por padrão "Hoje"). Seção vazia
não aparece.

## A grade semanal é opção

Quem trabalha em sprint pode ligar `ritmo.grade_semanal` no `sistema/config.json`. Com ela ligada,
a `reporte-semana` encadeia a `planejar-semana`, que monta a grade dia a dia da semana seguinte, e
esta skill traz a linha do dia como candidata, que entra ou não entre as três como qualquer outra.

## Guardrails

- Nada gravado antes do OK, salvo prioridade dada no pedido.
- Nunca mais que o teto de prioridades. Se tudo parece urgente, a proposta diz isso e pede corte.
- Nenhum horário inventado.
- Não abre demanda nem mexe em demanda. O plano é só o plano.
- Não chame subagente. Planejar é leitura e conversa.
