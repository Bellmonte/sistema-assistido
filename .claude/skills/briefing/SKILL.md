---
name: briefing
description: O contexto de abertura do dia, derivado das fontes e sem priorizar. Mostra prazo duro, o próximo passo que o último fechamento deixou, as demandas abertas com a etapa e os dias sem escrita, o que a sonda achou parado, o que escorregou de plano em plano, a fila de validação do baú e o que está sem commit, e grava em gerencial/briefing/. Use quando o usuário disser "bom dia", "o que tem hoje", "me atualiza", "onde paramos" ou abrir o dia pedindo situação. Quem prioriza é a planejar-dia. Transversal.
---

# Skill: briefing

## Papel

A abertura do dia em três tempos. O hook `abrir_dia.py` põe os números na mesa antes da primeira
pergunta, o briefing dá contexto a esses números, e a `planejar-dia` escolhe o que vem primeiro.
O briefing é par da `fechar-dia`: um abre o dia a partir do que o outro deixou escrito.

## Princípio

**Derivado, nunca perguntado.** Tudo que entra já está escrito em algum arquivo do caderno, e a
skill só lê. Informação que não está em lugar nenhum não entra.

**Não decide.** O briefing diz o que existe e para. A única ordem permitida é a de urgência
objetiva: prazo que vence vem antes do resto. Recomendar por onde começar é prioridade, e
prioridade é da `planejar-dia`, com o OK do usuário.

## Fluxo

1. Rode e leia a saída inteira:

   ```bash
   python .claude/scripts/briefing.py --gravar
   ```

   O script monta o briefing pelas fontes e grava em `ritmo.pasta_briefing` (por padrão
   `gerencial/briefing/AAAA-MM-DD.md`). Rodar de novo no mesmo dia regrava o mesmo arquivo. Para
   outro dia, passe a data: `python .claude/scripts/briefing.py AAAA-MM-DD --gravar`.

2. Responda na tela em duas a quatro linhas: o que vence, onde o último fechamento parou e o que
   pede atenção (parada, escorregada, fila do baú). Não repita o arquivo inteiro.

3. Termine com uma frase oferecendo a `planejar-dia`, ou dizendo que o plano de hoje já existe.

## Fontes, para saber de onde veio cada linha

| Seção | De onde vem |
|---|---|
| Prazo | campo `**Prazo:**` da `solicitacao.md`, ou o fim da sprint pelo `conhecimento/padroes/PADRAO_SLA.md` |
| Alerta de prazo | o módulo `prazos`, quando ligado: o recorte de `modulos.prazos.antecedencia_dias`, no topo |
| Onde paramos | a seção `### Amanhã` do último fechamento no `diario/` |
| Demandas abertas | a pasta de cada demanda (etapa pela ordem dos documentos, como no `estado_demanda.py`) |
| Paradas | a sonda da `.claude/rules/ritmo.md`, pelo log e pela data dos arquivos |
| Escorregou | o contador do `.claude/scripts/plano_dia.py` |
| Fila do baú | as notas de `conhecimento/` com `status: pendente` |
| Sem commit | `git status`, só a contagem por pasta |

Fonte vazia sai em silêncio, e seção sem nada a dizer não aparece.

## Guardrails

- A única escrita é o arquivo do briefing. Nada de mexer em demanda, diário ou plano.
- Nada de "eu começaria por". Isso é a `planejar-dia`.
- Conteúdo de demanda, dado de terceiro ou valor de credencial não entra na resposta, mesmo que
  apareça numa fonte: cite o código e o caminho.
- Não chame subagente. O briefing é leitura de arquivo e precisa ser rápido.
