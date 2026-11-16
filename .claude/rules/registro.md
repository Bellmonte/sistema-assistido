# Registro orgânico

O que acontece sem ninguém acionar, e como se lê o que ficou registrado. Os hooks moram em
`.claude/hooks/` e são ligados no `.claude/settings.json`.

## Os hooks

- **`log_acao.py`** (PostToolUse) grava toda escrita de arquivo em `local/.log/AAAA-MM-DD.jsonl`,
  inclusive a que um script fez sem dizer o caminho, achada pela data de modificação.
  É determinístico: acontece mesmo que a sessão morra no meio. Cobre o caderno e, se
  `registro.repo_trabalho` do `sistema/config.local.json` (ou a variável `CADERNO_REPO_TRABALHO`)
  apontar para ele, o repositório de código onde o trabalho acontece.
  Cada linha carrega `etapa` da esteira e `demanda`. Escrita em `fechamento.md` ou
  `documentacao.md` lê do próprio documento a data em que o trabalho terminou e grava
  `entrega_declarada`, marcando `retroativo` quando ela não é a de hoje. Cada trilho nomeia essa
  data do seu jeito: `Entrega` no chamado, `Encerramento` no incidente e `Data` na frente APP.
- **`log_pedido.py`** (UserPromptSubmit) anota a hora de cada pedido e um trecho curto, já
  mascarado, em `local/.log/AAAA-MM-DD-pedidos.jsonl`.
- **`registrar_dia.py`** (Stop) escreve sozinho a seção "Registro automático" do diário do dia, a
  partir do log, sem tocar no que foi escrito à mão.
- **`cobrar_diario.py`** (Stop) não deixa a sessão terminar com trabalho feito e sem narrativa.
  Cobra uma vez por sessão.
- **`guarda_escrita.py`** (PreToolUse) é a barreira de escrita: segura segredo e dado pessoal indo
  para caminho versionado, e protege `entrada/`, a fonte de migração e o dia fechado.
  Regra completa em `.claude/rules/seguranca.md`.
- **`abrir_dia.py`** (SessionStart) traz o remoto com `git pull --ff-only` e põe na mesa o que
  está aberto, o que parou, a fila do baú a validar e que dia ficou sem narrativa. Pull que não
  passa vira aviso curto, sem travar. A sonda e a fila estão na `.claude/rules/ritmo.md`.
- **`guarda_instrucao.py`** (Stop) segura a resposta que repete um pedido já atendido.

O dia termina com a `fechar-dia`, que compara o plano com o que o log mostra, escreve o
fechamento no diário e o sela com `fechado: true`. Dia selado não é mais reescrito.

Os parâmetros dos hooks (limites, gavetas, pull na abertura, frentes ligadas) ficam em
`sistema/config.json`, e não no código. A bateria `.claude/scripts/testes_hooks/conferir.py`
prova, com casos pelo stdin, que cada hook bloqueia e libera o que deve; o `verificar.cmd` a roda.
Hook alterado só sobe com a bateria verde, e caso novo entra junto com o comportamento novo.

## O que sai derivado

Por causa disso, **a daily e a semanal são derivadas**. Elas leem o log bruto mais o diário e
saem completas mesmo depois de uma semana sem ninguém acionar nada. O estado de uma demanda
também se tira daí, pelo `.claude/scripts/estado_demanda.py` e pela
`.claude/rules/estado-da-demanda.md`.

## A régua de leitura do log

O log registra quando o arquivo foi escrito, e isso responde o que foi tocado no dia. Para afirmar
o que foi **entregue**, vale o campo de entrega do fechamento, que o log carimba como
`entrega_declarada`. Linha com `retroativo` nunca entra na contagem de entregas do dia.
