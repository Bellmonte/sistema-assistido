# Decisão: o log só enxerga script quando o caminho é literal no `open()`

## Contexto

Uma demanda de dashboard alterou 23 arquivos do repositório de código e o log bruto do dia
(`diario/.log/AAAA-MM-DD.jsonl`) registrou **zero** deles. Só os nove escritos dentro do caderno,
esses feitos pelas ferramentas de escrita.

A primeira explicação que me ocorreu, e que estava errada, é que o hook não escuta `Bash`. Escuta:
`log_acao.py` trata `Bash` e `PowerShell`, extrai candidatos do texto do comando e confirma cada um
por `mtime` numa janela de 90 segundos. Inclusive reconhece o repositório de código pelo nome da
pasta apontada em `registro.repo_trabalho` do config (ou em `CADERNO_REPO_TRABALHO`), e classifica objeto e camada.

A causa real está no padrão que captura script embutido:

```python
r"\b(?:io\.)?open\(\s*['\"]([^'\"]+)['\"]\s*,\s*['\"][wa]"
```

Ele exige o caminho como **literal de string dentro do `open()`**. Naquela sessão o padrão foi
`M = r"<caminho>\Medidas.tmdl"` no topo do script e depois `io.open(M, 'w', encoding='utf-8')`, com o
caminho em **variável**. O regex não casa com variável, então nenhum candidato foi levantado, e o
teste de `mtime` nem chegou a rodar.

Some a isso que `.png` não está em `EXTENSOES`: a imagem de fundo, que foi refeita quatro vezes,
seria invisível de qualquer jeito.

## Decisão

O buraco é estreito e conhecido; a cobertura de script existe e falha num caso só. Enquanto ele não
for fechado, valem duas coisas.

Ao editar por script um arquivo que deve aparecer no log, **escreva o caminho literal no `open()`**
em vez de guardar em variável. É uma linha mais feia e resolve.

E no fechamento, se o log de uma demanda só tem arquivos do caderno mas a entrega mexeu em objeto de
BI, **não conclua que faltou trabalho**: use o `git diff` do repositório do dashboard como fonte do
que foi tocado.

## Consequência

Fica em aberto, e vale decidir com calma fora de uma demanda: acrescentar ao `PADROES_SHELL` um
padrão que resolva atribuição simples de variável (`VAR = r"caminho"` seguido de `open(VAR`), e
incluir `.png` nas extensões, já que arte de fundo é trabalho de verdade na frente de BI. O risco de
alargar o regex é o falso positivo, mas ele é justamente o que a confirmação por `mtime` existe para
conter.

A régua de leitura do log ganha uma ressalva: **ausência de registro não prova ausência de
trabalho**, e o caso mais provável de falha é edição por script com caminho em variável. O que diz
o que foi entregue continua sendo o campo de entrega do fechamento, e não o log. Ver
[[log_cobre_write_edit_e_nao_ve_mcp_nem_script]] e [[hook_posttooluse_nao_ve_escrita_por_shell]].

## Atualização: o que mudou com a biblioteca comum dos hooks

O log passou a morar em `local/.log/` e a detecção de escrita por shell foi para uma biblioteca só
(`.claude/hooks/_comum.py`), a mesma da barreira de escrita. O caso que originou esta decisão, com o
caminho atribuído a uma variável no topo do script e usado depois no `open()`, agora é resolvido,
porque a biblioteca lê a atribuição dentro do programa. Por cima disso, depois de cada comando de
shell o `log_acao.py` percorre as pastas de `registro.areas_varridas` atrás de arquivo modificado
desde que o comando começou, e o que aparecer entra no log com `origem: varredura`, mesmo que o
caminho tenha sido montado de um jeito que nenhum padrão reconhece.

O limite que sobra é a varredura cobrir só o caderno. No repositório de código apontado em
`registro.repo_trabalho`, a escrita com caminho montado (`os.path.join`, f-string) continua
invisível, e o `git diff` daquele repositório segue como a fonte do que foi tocado. A régua de
escrita que acompanha isso está em `.claude/rules/seguranca.md`.
