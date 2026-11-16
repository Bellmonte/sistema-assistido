# Documento que sai

Vale para todo texto que sai do caderno e chega em outra pessoa: o `fechamento.md` e o
`documentacao.md` da demanda, a versão compartilhada de uma ata, o reporte da semana, uma proposta,
um parecer, um relatório para a gestão. Não vale para o registro interno (`contexto.md`, `plano.md`,
`entrega.md`, diário, notas do baú), que pode ser técnico e em primeira pessoa quando fizer sentido.

Antes de sair, o texto passa pelo agente `redator`. Quando ele leva dado real, nome de cliente ou
número sensível, passa também pelo `seguranca`. Com o módulo `pdf` ligado, o markdown revisado vira
`.docx` ou PDF pela `documento-pdf`, e a fonte continua sendo o markdown.

## Fala com o leitor, na língua dele

O `fechamento.md` e o `documentacao.md` são os únicos arquivos da pasta que saem para o solicitante,
e o leitor é analista de negócio. Nome de objeto técnico não entra ali (arquivo, medida, tabela,
pipeline, notebook, id de dataset). O técnico mora no `contexto.md`, no `plano.md` e no
`entrega.md`, e o que sobrar vira uma linha de rastreio no rodapé. A tabela de tradução está no
modelo [[fechamento-chamado]] e na skill `fechar-demanda`.

## Tom neutro e impessoal

Documento que sai não tem primeira pessoa: sem "eu", sem "nós", sem "a gente", sem "vocês". O texto
se apoia no sujeito concreto sempre que ele existe ("o painel", "a base", "a análise", "a fase 2") e
usa formulação impessoal no restante. Título de seção segue igual: "O que eu entendi" vira
"Entendimento do problema".

Neutralidade não enfraquece o juízo. "Eu recomendo" vira "a abordagem recomendada é", e "acho que não
dá" vira "o dado disponível não sustenta". Conclusão dura continua dura, com a mesma força.

## Densidade calibrada pelo leitor

Quem conhece o negócio não precisa que o problema seja desenhado em detalhe. Precisa ver o problema
nomeado com precisão, o que foi ou vai ser feito e o resultado. O corpo cabe no menor tamanho que
diz isso, e o detalhe vai para anexo ou para o registro interno.

A espinha é Situação, Ação e Resultado. Situação é o problema e o que o torna difícil. Ação é o que
foi feito ou vai ser feito. Resultado é o que se colhe. Dentro do texto, essa lógica aparece em
parágrafo corrido, e nunca como rótulo repetido bloco a bloco, que cansa na terceira vez.

A análise feita para chegar ali entra curta, como evidência do que se afirma, e o detalhe dela vai
para o anexo. Número que só existe para provar que a análise foi bem feita sai. Pendência interna
(o que ainda falta perguntar, o próximo passo entre quem fez e quem pediu) fica na conversa e no
registro interno, e nunca entra no documento.

## Reunião entra pelas anotações do dia

O conteúdo de uma reunião tem uma origem declarada só: as anotações feitas no dia. "Com base nas
anotações feitas no dia da reunião" e "as anotações da reunião indicam" são as formulações que
valem. Nenhum documento produzido pelo caderno cita, sugere ou deixa subentendida outra forma de
registro da reunião, nem registro automático de qualquer tipo.

A regra pega também o que revela por implicação: citação literal longa, marca de tempo, atribuição
de fala a pessoa nomeada. O conteúdo da reunião entra como conhecimento consolidado, e nunca como
registro de quem falou o quê. A `ata-reuniao` trabalha sobre anotações e segue a mesma régua.

## A régua de escrita continua por cima

Sem travessão, sem a construção "não é X, é Y", sem pergunta retórica respondida na linha seguinte,
sem palavra pomposa e sem frase solta empilhada. Neutro não quer dizer seco nem burocrático: o
texto flui em parágrafos, como alguém que sabe do assunto explicaria. A régua completa mora na
persona global (`conhecimento/modelos/CLAUDE-global.md`).
