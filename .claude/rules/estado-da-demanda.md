# Estado da demanda: descobrir antes de perguntar

O usuário não deveria precisar contar o que já fez. O caderno guarda as evidências, e o Claude cruza
as fontes antes de dizer "feito", "pendente" ou "onde parei". Perguntar o que um arquivo já responde
gasta a atenção de quem pediu e ainda erra mais do que ler.

## Antes de afirmar qualquer coisa sobre uma demanda

1. Rode `python .claude/scripts/estado_demanda.py <CODIGO>` (com `--dias N` para alargar a janela).
   Ele junta, numa leitura só, os documentos da pasta e a etapa da esteira que eles revelam, os
   marcadores `AGUARDANDO.md` e `ARQUIVADO.md`, as caixas marcadas e abertas, as filhas de um
   épico, o log de escrita e o de pedidos em `local/.log/` e os commits que tocaram a pasta.
2. Leia o registro da demanda que o script aponta: `contexto.md`, `plano.md`, `entrega.md` e o
   fechamento, quando houver. Nenhuma afirmação sobre a demanda sai antes disso.
3. Quando o trabalho técnico mora em outro repositório (`registro.repo_trabalho`), o log cobre os
   dois, e o histórico do git daquele repositório também conta como fonte.

## Regras de leitura

- **Ausência de registro não é pendência.** Ela diz apenas que aquela fonte não viu. Só é pendente
  o que nenhuma fonte mostra e que nada na ordem do trabalho implica.
- **A ordem do trabalho é evidência.** Se já existe `entrega.md`, a análise e o plano foram feitos,
  salvo indício contrário. Se o usuário está no passo seguinte, o anterior está feito.
- **Caixa aberta em roteiro costuma estar atrasada.** Marque o que as fontes provam, citando a
  evidência (arquivo, linha do log, hash do commit), e ao fim de cada passo marque a caixa na mesma
  passada, para o roteiro não envelhecer.
- **O que o usuário diz vale como fato**, pela `.claude/rules/conduta.md`.
- **Fonte inacessível não bloqueia.** Sem rede ou sem o repositório de código, siga com as outras e
  diga qual ficou de fora.
- **Só se pergunta o que nenhuma fonte responde e que muda a próxima ação**, em uma pergunta só.

## O caderno é a fonte, e ele se lê antes de concluir

- Com remoto configurado, o hook `abrir_dia.py` faz `git pull --ff-only` antes de montar o painel.
  Se o pull não passar, ele não trava a sessão e devolve um aviso curto. Aviso de pull que falhou
  quer dizer trabalho não commitado nesta máquina ou falta de rede: pare e mostre ao usuário antes
  de mexer em arquivo, sem resolver por cima.
- **Decisão escrita no caderno vale.** Artefato que contraria decisão registrada é defeito, e isso
  se diz com a data e o trecho.
- `local/` e `espelho/` podem estar velhos ou ausentes. Estado de ambiente não se deduz de arquivo
  ausente: peça a saída.
- Caderno e ambiente divergindo, diga qual dos dois está velho e por quê.
