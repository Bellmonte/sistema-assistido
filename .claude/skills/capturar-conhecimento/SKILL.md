---
name: capturar-conhecimento
description: Guarda no baú o que foi aprendido, no lugar certo, e mantém o índice. Roda no fim da esteira, ao fechar uma demanda, e também avulsa quando o usuário disser "anota que", "guarda isso", "aprendi que", ou quando uma conversa, demanda ou reunião ensinar algo reaproveitável. A nota nasce com status pendente no frontmatter e a fila de validação aparece na abertura; use também quando ele pedir para validar o que está pendente no baú. Transversal.
---

# Skill: capturar-conhecimento (o caderno que cresce sozinho)

## Papel
Destilar o que é atemporal e reaproveitável e guardar no lugar certo, mantendo o índice atualizado. É a etapa que faz o sistema se auto-incrementar, e por isso roda sem pedir licença: captura, liga e diz em uma linha o que guardou. O portão existe, mas é assíncrono: o que entra fica pendente até o usuário olhar, pela `.claude/rules/ritmo.md`.

## O que capturar, e o que fica de fora
- Entra: procedimento que se repete (runbook), decisão e o seu porquê, termo novo (glossário), referência útil, conceito ou caminho de interface que custou descobrir e vai ser preciso de novo.
- Fica de fora: o registro cronológico (mora no diário e na demanda) e o detalhe que vale só para um caso. Sem novidade, não force registro.

## Fluxo
1. Identifique o que é reaproveitável no que acabou de acontecer.
2. **Procure antes de criar.** `Grep` em `conhecimento/` e no `contexto/glossario.md`. Se a nota já existe, acrescente um `## Caso N` ou atualize o trecho, sem duplicar.
3. Escreva no lugar certo:
   - `conhecimento/runbooks/<nome>.md`: procedimento, ou material didático que ensina um conceito ou o caminho pela interface para quem começa do zero.
   - `conhecimento/decisoes/<nome>.md`: decisão, com contexto, decisão e consequência.
   - `conhecimento/referencias/<nome>.md`: link, recorte, comportamento de ferramenta que engana.
   - `contexto/glossario.md`: termo, com a fonte.
   - `gerencial/objetos/<objeto>.md`: o que se descobriu sobre um objeto, como linha no prontuário.
4. **Nota nova ou alterada no baú nasce pendente.** O estado mora no frontmatter, e o corpo é só o conteúdo. A captura não para a conversa para pedir OK: ela grava, e a fila de validação aparece na abertura da sessão, no `PAINEL.md` e no briefing, até o usuário passar por ela.

   ```markdown
   ---
   status: pendente
   capturado: AAAA-MM-DD
   origem: DEM_TSK-1042, ou "conversa", ou "reunião de DD-MM-AAAA"
   contradiz: "[[nome-da-nota]]"
   ---
   ```

   `contradiz` só entra quando há contradição. Nota que já tinha `status: validado` e recebeu trecho novo volta para `pendente`. Linha de glossário e de prontuário não tem frontmatter: o que for duvidoso nelas vira nota em `conhecimento/` com o mesmo cabeçalho.
5. **Contradição com o que está escrito** não para o fluxo. Registre as duas versões na nota nova, numa seção `## Contradição`, cada uma com data e fonte, diga qual vale quando der para saber, e aponte a outra nota no campo `contradiz`. A nota antiga não é reescrita, e quem decide qual fica é o usuário, quando passar pela fila.
6. Atualize `conhecimento/INDICE.md` com uma linha por nota nova, na seção da gaveta.
7. **Matriz de roteamento** (`conhecimento/referencias/ROTEAMENTO_FRENTES.md`): só quando a demanda trouxe um caso de uso NOVO (que skill agiu ou cedeu a vez e ainda não estava mapeado). Caso recorrente não escreve nada.
8. No fechamento de demanda, marque a demanda como fechada no `diario/AAAA-MM-DD.md` e acione a `capturar-valor`, irmã desta: uma cuida do aprendizado, a outra do impacto.
9. Responda com uma linha por item guardado, com o caminho, e diga que ele entrou na fila de validação. Ajuste vem se o usuário pedir.

## Validar a fila

Quando o usuário disser "valida o baú", "mostra o que está pendente" ou abrir a fila que a abertura mostrou, liste as notas com `status: pendente`, as com contradição primeiro, e para cada uma mostre em duas linhas o que diz e o que contradiz. Para cada decisão do usuário:

- **vale como está**: `status: validado` e `validado: AAAA-MM-DD` no frontmatter;
- **vale a outra versão**: corrija o trecho, apague o campo `contradiz` e valide;
- **não vale**: diga o que fazer com a nota e espere o OK, porque apagar é decisão dele.

Nota sem `status` no frontmatter é anterior ao gate e conta como validada.

## Regras
- Afirmação do usuário sobre o estado das coisas é fato: documenta e segue.
- O que não está registrado nem é conhecimento geral não se inventa. Vira pergunta aberta no diário ou na ata.
- Dado pessoal de terceiro é anonimizado (LGPD) e segredo vira `<TOKEN>`.
- Brevidade é o padrão. Curto e consultável vence completo e abandonado.
