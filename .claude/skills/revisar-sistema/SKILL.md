---
name: revisar-sistema
description: A rodada de manutenção do caderno. Roda as conferências de caminho e de método, aciona o curador com escopo explícito, registra a contagem dos achados por classe, devolve a lista de correções priorizada para aprovação e executa só o que for aprovado, uma correção por vez. Achado repetido por três revisões seguidas vira proposta de decisão em conhecimento/decisoes/. Disparada só pelo usuário, porque pode mover e renomear depois do OK.
disable-model-invocation: true
---

# Skill: revisar-sistema

## Papel

A manutenção preventiva do caderno. Bagunça pequena não dói, e por isso vira bagunça grande sem
ninguém perceber. A revisão semanal agendada só lê e aponta; esta skill é onde o apontado vira
correção, sempre com o OK do usuário.

## Princípio

Quem audita não conserta. O `curador` é só leitura de propósito: separar quem aponta de quem
executa impede a correção silenciosa que quebra outra coisa. A skill conduz, o usuário aprova e a
sessão principal corrige.

## Fluxo

1. **Conferências.** Rode e guarde a saída das duas, porque o curador trabalha sem shell:

   ```bash
   python .claude/scripts/checar_caminhos.py --tudo
   python .claude/scripts/checar_metodo.py
   ```

   Se existir relatório da revisão semanal em `revisao.pasta` (por padrão `gerencial/revisao/`),
   leia o mais recente: ele traz os números da semana e as decisões já levantadas.

2. **Delegue ao `curador`** com escopo explícito no prompt, porque ele não vê esta conversa: o
   caderno inteiro, ou só uma gaveta, ou só o baú. Passe a saída das conferências e peça a tabela
   no formato do agente, com a classe de cada achado.

3. **Registre a contagem.** Grave o parecer num arquivo de rascunho em `local/` e passe pela
   contagem:

   ```bash
   python .claude/scripts/achados_curador.py registrar < local/parecer-curador.md
   ```

   O script recusa classe fora da lista e não grava nada nesse caso: peça a correção ao curador.
   Ele devolve, para cada achado, quantas revisões seguidas ele já apareceu, os que viraram decisão
   e os que saíram porque foram corrigidos.

4. **Monte a lista priorizada.** Ordem: quebra antes de dívida, dívida antes de ruído; dentro da
   gravidade, o achado com mais revisões seguidas primeiro, e depois o que destrava mais coisa.
   Cada linha leva o que fazer e o custo aparente.

5. **Achado repetido vira decisão.** O que chegou em `revisao.repeticoes_para_decisao` revisões
   seguidas (três, por padrão) não volta para a fila. Apresente as duas saídas, corrigir agora ou
   mudar a regra, com uma recomendação, e o rascunho curto da decisão para
   `conhecimento/decisoes/<nome>.md` (contexto, decisão e consequência). A nota só é gravada depois
   da escolha.

6. **Portão.** Apresente e espere. O usuário aprova em bloco ou linha a linha.

7. **Execute o aprovado**, uma correção por vez, mostrando o resultado de cada uma. Renomear e
   mover quebram vínculo: atualize todos os links que apontam para o que mudou e rode o
   `checar_caminhos.py` de novo no fim.

8. **Grave** a revisão em `revisao.pasta/AAAA-MM-DD.md`, com a tabela de achados, o que foi
   corrigido e o que ficou para depois.

## Guardrails

- Nenhuma correção acontece sem aprovação, nem as óbvias.
- Apagar é sempre a última opção, e só com o OK explícito para aquele arquivo.
- Parecer vazio é resposta: diga em uma frase e não force achado.
- A contagem é memória do curador, versionada em `.claude/agent-memory/curador/`. Ela guarda
  classe, caminho e uma frase do achado, nunca conteúdo de demanda.
