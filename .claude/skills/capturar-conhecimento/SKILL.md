---
name: capturar-conhecimento
description: Guarda no baú o que foi aprendido, no lugar certo, e mantém o índice. Roda no fim da esteira, ao fechar uma demanda, e também avulsa quando o usuário disser "anota que", "guarda isso", "aprendi que", ou quando uma conversa, demanda ou reunião ensinar algo reaproveitável. Transversal.
---

# Skill: capturar-conhecimento (o caderno que cresce sozinho)

## Papel
Destilar o que é atemporal e reaproveitável e guardar no lugar certo, mantendo o índice atualizado. É a etapa que faz o sistema se auto-incrementar, e por isso roda sem pedir licença: captura, liga e diz em uma linha o que guardou.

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
4. **Contradição com o que está escrito** não para o fluxo: registre as duas versões com data e fonte, diga qual vale quando der para saber, e quando não der deixe marcado como pendente na própria nota, para o usuário decidir quando passar por ela.
5. Atualize `conhecimento/INDICE.md` com uma linha por nota nova, na seção da gaveta.
6. **Matriz de roteamento** (`conhecimento/referencias/ROTEAMENTO_FRENTES.md`): só quando a demanda trouxe um caso de uso NOVO (que skill agiu ou cedeu a vez e ainda não estava mapeado). Caso recorrente não escreve nada.
7. No fechamento de demanda, marque a demanda como fechada no `diario/AAAA-MM-DD.md` e acione a `capturar-valor`, irmã desta: uma cuida do aprendizado, a outra do impacto.
8. Responda com uma linha por item guardado, com o caminho. Ajuste vem se o usuário pedir.

## Regras
- Afirmação do usuário sobre o estado das coisas é fato: documenta e segue.
- O que não está registrado nem é conhecimento geral não se inventa. Vira pergunta aberta no diário ou na ata.
- Dado pessoal de terceiro é anonimizado (LGPD) e segredo vira `<TOKEN>`.
- Brevidade é o padrão. Curto e consultável vence completo e abandonado.
