# Segurança

A régua cabe numa frase: ela vale na saída, e não na leitura. Dentro da máquina, ler o que existe é
condição para trabalhar, inclusive o material bruto em `local/` e a cópia de ambiente em
`espelho/`. O que trava é o que sai: arquivo versionado, commit, push, documento gerado, resposta
e mensagem.

## O que nunca sai

Segredo, chave, token, senha e connection string não entram em arquivo versionado nem em texto que
sai. O placeholder é `<TOKEN>` ou `<SECRET>`, e ao citar algo de um ambiente real o valor some
inteiro, sem os primeiros caracteres.

Dado pessoal de terceiro (CPF, CNPJ de pessoa, e-mail, telefone, e o que o domínio pedir) é
sensível pela LGPD e precisa ser tirado, trocado por exemplo fictício ou mascarado antes de virar
registro versionado. Exemplo em documentação usa domínio `exemplo.com` e documento gerado com
dígito verificador válido, numa linha marcada com `allowlist-pessoal`.

Sugestão gerada para o ambiente (fluxo, notebook, pipeline) que usaria um valor lido sai com
placeholder no lugar dele. Dado corporativo bruto também não sai: o registro cita o caminho em
`local/`, e nunca o conteúdo.

## Material local e espelho

Extração, planilha do solicitante, export de ambiente, credencial, PDF recebido, print e `.zip` de
transporte vivem em `local/` e só lá. Nenhuma skill escreve dado bruto fora de `local/`. Quando uma
demanda precisar de um arquivo desses, ele vai para `local/<demanda>/` e o registro referencia o
caminho.

O `espelho/` sai fiel do ambiente, com segredo, para permitir apontar credencial hardcoded. É local,
fora do git e regenerável. Ao citar algo de lá, mascare sempre (`Client-Token: <SECRET>`). O
racional da leitura liberada está em [[processo_leitura_de_local_liberada]], e quem prefere a pasta
fechada na própria máquina nega `Read(local/**)` no `.claude/settings.local.json`.

## As camadas que garantem isso

A instrução escrita é a camada mais fraca, e por isso ela não está sozinha.

| Camada | Onde | O que segura |
|---|---|---|
| permissão | `.claude/settings.json` | leitura de `.env`, chave e credencial; `git push --force` |
| barreira de escrita | `.claude/hooks/guarda_escrita.py` | segredo e dado pessoal indo para caminho versionado, log bruto, área imutável, fonte imutável, dia fechado |
| trava de commit | `.githooks/pre-commit` | tipo sensível no staging, área local que escapou do `.gitignore`, segredo e dado pessoal nas linhas adicionadas |
| máscara de saída | `.claude/scripts/mascarar.py` | segredo e dado pessoal no texto que vai para fora |

As três últimas usam o mesmo detector (`_comum.py` e `_dados_pessoais.py`), então enxergam a
mesma coisa. Os parâmetros estão em `barreira` no `sistema/config.json`, e a bateria
`.claude/scripts/testes_hooks/conferir.py` prova cada caso.

Hook com defeito nunca derruba a sessão: o erro vira uma linha em `local/.log/erros-hooks.log` e a
chamada segue. A contrapartida é que uma barreira quebrada libera, e por isso a trava de commit
existe embaixo dela e o `verificar.cmd` aponta quando aquele arquivo de erro tem linha nova.

## Áreas que não mudam

A pasta `entrada/` recebe o que chega de fora e vale guardar como chegou, com nome datado. Arquivo
novo entra; o que já entrou não é editado, apagado nem movido, e o trabalho derivado vai para a
demanda. Outras pastas entram em `barreira.areas_imutaveis`.

Quem migra um caderno antigo declara a pasta dele em `barreira.fontes_imutaveis`, no
`sistema/config.local.json`. Enquanto a migração não for validada, a fonte fica só para leitura:
copia-se para dentro e trabalha-se na cópia.

Dia fechado (`fechado: true` no frontmatter) também não muda. O que faltou entra no diário do dia
seguinte.

## Como escrever para a barreira enxergar

A barreira lê a chamada antes de ela rodar e reconhece padrão de escrita. Ela não interpreta
shell, então existe um jeito de escrever que ela cobre inteiro e um jeito que passa por baixo.

**Escrita em caminho versionado vai por Write e Edit**, que dizem o arquivo e o conteúdo, ou por
redirecionamento de shell com **caminho literal**. Fora do git (`local/`, `espelho/`) qualquer
jeito serve.

O que a barreira resolve sozinha, e por isso pode ser usado:

- caminho estilo Git Bash (`/c/Users/...`), traduzido para o caminho do Windows;
- cmdlet de escrita do PowerShell (`Out-File`, `Set-Content`, `Add-Content`, `Copy-Item`,
  `Move-Item`, `Remove-Item`);
- variável atribuída no próprio comando (`D=demandas/x` e depois `$D/plano.md`);
- caminho relativo depois de um `cd`, inclusive o `cd` de uma chamada anterior, porque o shell
  guarda a pasta entre chamadas e a barreira também;
- heredoc: o corpo é tratado como conteúdo, e é nele que o segredo e o dado pessoal são procurados.

O que ela recusa, em vez de deixar passar em silêncio:

- destino com variável que não foi atribuída no mesmo comando, porque o caminho avaliado não
  existiria;
- qualquer escrita no log bruto em `local/.log/`, que é escrito só pelos hooks.

**O limite que continua de pé.** Escrita feita por interpretador com o caminho montado dentro do
programa (`os.path.join`, f-string, caminho lido de arquivo) é invisível antes de acontecer. Um
programa que abre o arquivo sozinho não se parece com padrão de shell nenhum, e enxergar isso
exigiria executar o programa. Depois da escrita, a varredura por data de modificação do
`log_acao.py` encontra o que o script gravou nas pastas de `registro.areas_varridas`, e o arquivo
entra no log com `origem: varredura`; a trava de commit confere o conteúdo antes de ele sair. Por
isso script que grava em caminho versionado escreve o caminho literal no comando, ou grava em
`local/` e a cópia para o caderno vai por Write.

## Antes de publicar

Antes de todo commit, a lista do que está staged é lida em voz alta e o que tem cara de segredo ou
de dado bruto é sinalizado, com `git add` por caminho e nunca `-A`. Texto que sai por outro canal
(e-mail, mensagem, relatório) passa por `python .claude/scripts/mascarar.py`. Segredo que já foi
commitado não se resolve apagando o arquivo, porque o histórico guarda: a chave precisa ser trocada.

O escopo do commit é a sessão: arquivo que a sessão não escreveu só sobe depois de lido o diff, pela
régua da skill `publicar`. Skill com efeito colateral (commit, push, publicar, mover, apagar,
instalar) leva `disable-model-invocation: true` e só roda quando o usuário dispara. Antes de tornar
público ou de publicar uma leva grande, o agente `seguranca` revisa o que vai sair, inclusive o
histórico do git.
