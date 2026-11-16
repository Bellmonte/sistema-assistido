---
name: processo-bpmn
description: Desenha um processo em BPMN a partir da descrição dele. Monta com o usuário a descrição estruturada (etapas, decisões, raias e fluxos) em JSON, gera o arquivo .bpmn válido com o desenho posicionado sozinho, que abre em qualquer modelador, e nunca sobrescreve uma versão anterior. Use quando o usuário pedir "desenha esse processo", "mapeia o fluxo", "quero o BPMN disso" ou colar a descrição de um processo. Módulo opcional bpmn, ligado em sistema/config.json.
---

# Skill: processo-bpmn

## Antes de tudo

Confira que o módulo `bpmn` está ligado (`modulos.bpmn.ligado` em `sistema/config.json`).
Desligado, diga isso em uma frase, aponte a `.claude/rules/modulos.md` e pare.

## Fluxo

1. **Entender o processo.** Leia a descrição que o usuário trouxe, ou as anotações da reunião, e
   tire dela o início, o fim, as etapas, quem faz cada uma (as raias) e os pontos de decisão. O que
   não estiver claro vira uma pergunta só, e só se a resposta muda o desenho.
2. **Escrever a descrição** em JSON, no formato do exemplo fictício
   `.claude/skills/processo-bpmn/exemplo-pedido-de-compra.json`. Os tipos são `inicio`, `fim`,
   `tarefa`, `tarefa_usuario`, `tarefa_servico`, `tarefa_manual`, `decisao`, `paralelo` e `espera`.
   Nome de etapa é verbo no infinitivo com objeto ("Conferir pedido"), e decisão é pergunta curta
   com as saídas nomeadas ("sim", "não"). A descrição fica na pasta da demanda, ao lado do `.bpmn`.
3. **Gerar**:

   ```bash
   python .claude/scripts/bpmn.py <descricao.json> --saida <pasta da demanda>/<id>.bpmn
   ```

   Sem `--saida`, vai para `modulos.bpmn.pasta_saida`. Se o arquivo já existe, a versão nova sai como
   `<id>-v2.bpmn`, e a anterior fica intacta.
4. **Problema na descrição** (fluxo para etapa que não existe, decisão com uma saída só, processo sem
   fim) volta em português, item a item, e nada é gerado. Corrija a descrição e rode de novo.
5. Responda com o caminho do arquivo e um resumo de uma linha do processo. O `.bpmn` abre em
   qualquer modelador que leia BPMN 2.0.

## Guardrails

- Nome de sistema interno, de pessoa ou de cliente não entra no desenho que vai sair do caderno:
  use o papel ("Compras", "Financeiro"), pela `.claude/rules/seguranca.md`.
- O gerador posiciona sozinho. Ajuste fino de layout é feito no modelador, sobre a versão gerada.
