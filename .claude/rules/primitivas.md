# Régua das primitivas

Vale sempre que alguém propõe ferramenta nova para o caderno: skill, agente, hook ou regra. O
sistema cresce pelo uso, e a régua existe para ele crescer sem engordar.

## A régua

Uma vez, conversa. Repete, skill. Contexto isolado ou segunda opinião, agente. Precisa ser
garantido, hook.

| Primitiva | Quando | Custo de manter |
|---|---|---|
| conversa | aconteceu uma vez, ou ainda não se sabe se volta | nenhum |
| skill | o mesmo pedido apareceu pela segunda ou terceira vez, com o mesmo jeito de fazer | baixo: um arquivo de instrução que precisa acompanhar o caderno |
| agente | o trabalho pede contexto limpo, olho de fora ou um parecer que não pode ser contaminado por quem fez | médio: frontmatter, memória e fronteira com os outros agentes |
| hook | o comportamento precisa acontecer mesmo que ninguém lembre, e esquecer causa dano | alto: hook mal escrito trava trabalho legítimo em silêncio, e por isso só sobe com caso na bateria |
| regra | é critério que várias skills e agentes precisam aplicar do mesmo jeito | baixo, desde que alguém confira que ela é cumprida |

Existe ainda a quinta opção, que é a mais esquecida: nada. Quando o atrito é menor que o custo de
manter a solução, a resposta certa é conviver com ele e anotar a contagem, para a decisão mudar se
o número crescer.

## Skill nasce quando é usada

Skill nova nasce de um uso real que já se repetiu, escrita a partir do que foi feito na conversa, e
nunca de um plano de como o trabalho deveria ser. Skill escrita antes do uso descreve um processo
imaginado, e quase sempre é reescrita ou abandonada no primeiro caso de verdade.

Por isso toda proposta de primitiva nova declara três coisas: qual primitiva, a contagem de vezes
que o atrito apareceu (com as datas, tiradas do log em `local/.log/` ou do diário) e o sinal que
diria que ela não valeu. Proposta sem contagem é palpite com aparência de método. Quem faz essa
leitura de forma sistemática é o agente `kaizen`.

## Remoção também é melhoria

Skill que passou um mês de uso real sem ser acionada é candidata a sair, com a data da última vez
que rodou. Regra que ninguém segue tem duas saídas: passa a ser cumprida ou muda, porque regra morta
ensina que regra é decoração. A decisão de criar e a de remover são do usuário.

## Cuidados que acompanham cada primitiva

- Skill com efeito colateral (commit, push, publicar, mover, apagar, instalar) leva
  `disable-model-invocation: true` e só roda quando o usuário dispara.
- Agente que revisa aponta e não conserta. Formato e memória em `.claude/rules/agentes.md`.
- Hook novo ou alterado entra com caso na bateria `.claude/scripts/testes_hooks/conferir.py`.
- Toda primitiva nova do modelo entra em `sistema/ferramenta.json` na mesma mudança que a cria, e
  pedido novo que se repetir ganha linha em `.claude/rules/roteamento.md`.
