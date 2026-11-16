---
name: ata-reuniao
description: Gera a ata de uma reunião a partir das anotações feitas no dia (texto colado, md, txt, docx ou pdf) e espalha o conhecimento reaproveitável pelo caderno. Use quando o usuário disser que teve reunião, colar ou apontar anotações de reunião, ou pedir uma ata.
---

# Skill: ata-reuniao

## Papel
Transformar as anotações de uma reunião, por mais soltas que estejam, numa ata clara e acionável, com decisões, pendências, responsáveis e prazos, e não deixar escapar o conhecimento que apareceu de passagem: a regra explicada no meio da conversa, o termo novo, a exceção que só quem opera conhece.

**Regra de ouro: o usuário passa as anotações e responde quase nada.** No máximo uma pergunta, e só quando ela muda o resultado (o caso típico é a que demanda a reunião pertence, quando não dá para deduzir). Objetivo, público e destaque se deduzem do próprio material e do que o caderno já sabe.

## Entradas
- As anotações podem vir coladas no chat ou como `.md`, `.txt`, `.docx` ou `.pdf`. Cada reunião tem a sua pasta em `gerencial/reunioes/AAAA-MM-DD-<assunto>/`, e as anotações brutas ficam lá como `raw.<ext>`, fora do git.
- `.md` e `.txt` se leem direto. `.docx` e `.pdf` têm o texto extraído com a ferramenta disponível (skills nativas de docx e pdf). Sem como extrair, peça o texto colado.
- Sem arquivo indicado, procure o mais recente em `gerencial/reunioes/` e diga qual pegou. Só pergunte se houver mais de um candidato do mesmo dia.

## Antes de escrever
Leia o que o caderno já sabe do assunto: `contexto/glossario.md`, as atas recentes da mesma área e, se a reunião for de uma demanda, o `contexto.md` dela. Saber o que já foi dito muda a leitura do que é novo.

## Estrutura da ata
Nesta ordem, salvo pedido diferente:
1. Resumo executivo, em 3 a 6 linhas
2. Contexto e objetivo, com o motivo da reunião e os temas
3. Decisões, com o motivo e a consequência
4. Discussões-chave, com os pontos debatidos
5. Pendências e ações, em tabela com o quê, quem e até quando. Pendência sem dono aparece como "sem dono", e isso se aponta no resumo
6. Riscos e bloqueios
7. Próximos passos
8. Perguntas que ficaram, com o que ninguém soube responder e o que o caderno não tinha

## Restrições
- Não invente decisão nem informação. O que estiver ambíguo nas anotações entra marcado como ambíguo.
- Consequência que ninguém citou e que se enxerga pelo contexto entra marcada como leitura, e não como fato.
- O conteúdo entra como conhecimento consolidado, e não como registro de quem falou o quê. Nada de citação literal longa nem atribuição de fala a pessoa nomeada.
- A origem do conteúdo é sempre "as anotações da reunião". Pessoa de fora do time entra por papel; dado pessoal de terceiro é anonimizado (LGPD); segredo vira `<TOKEN>`.

## Fluxo
1. Escreva a ata em markdown e salve direto em `gerencial/reunioes/AAAA-MM-DD-<slug>/ata.md` (versionada). `<slug>` é o assunto em ASCII, minúsculas, sem acento, palavras por hífen, de 3 a 6 palavras. Se as anotações vieram soltas, copie-as para a pasta como `raw.<ext>` e deixe o original onde estava.
2. Espalhe o que é reaproveitável, sem pedir licença: decisão que vale além desta reunião vai para `conhecimento/decisoes/`, procedimento para `conhecimento/runbooks/`, termo novo para `contexto/glossario.md`, e o que for sobre um objeto vai para o prontuário em `gerencial/objetos/`. Isso segue a régua da `capturar-conhecimento`, inclusive a de procurar antes se a nota já existe.
3. Se a reunião pertencer a uma demanda, acrescente uma linha no `contexto.md` dela com o link para a ata. Se ela gerou demanda nova, ofereça a `abrir-demanda`.
4. Registre a reunião no diário `diario/AAAA-MM-DD.md` (data da reunião), anexando sem sobrescrever: título `## Reunião | <título> | <área>` e 2 a 4 linhas com o objetivo, as decisões, as pendências com dono e o link para a ata. É um ponteiro; o detalhe vive na ata.
5. Responda curto: o caminho da ata, as decisões e pendências em poucas linhas, e uma linha por item espalhado pelo caderno. Se o usuário pedir ajuste, edite a mesma ata.

## Versão em Word ou PDF
Só quando pedida. O `render_ata.py` desta pasta preenche o modelo `conhecimento/modelos/ata-reuniao.docx` a partir de um JSON com os campos da ata, e o resultado fica na pasta da reunião, fora do git (o `.docx` e o `.pdf` são regeneráveis a partir do `ata.md`). Versão que sai para outra pessoa passa pelo agente `redator`, segue a `.claude/rules/documento-que-sai.md` e não menciona como as anotações foram feitas.
