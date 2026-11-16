# Instalar, conferir e atualizar

A manutenção do próprio sistema. O uso do dia a dia, por situação, está no `GUIA.md`.

## As três portas

Ficam na raiz, por duplo clique no Windows, e o mesmo existe em Python para qualquer sistema em
`.claude/scripts/manutencao/`:

- `instalar.cmd` prepara a máquina; `verificar.cmd` só lê e devolve OK, FALTA ou AVISO com o
  comando de correção; `atualizar.cmd` troca a ferramenta pela versão nova do modelo, com backup
  em `local/backup-ferramenta/`, sem tocar no conteúdo.
- Quando o usuário disser que um deles "falhou no passo N", leia o `.cmd` e o script Python do
  passo, rode o `verificar.py` e resolva com ele a partir do diagnóstico, sem reinstalar às cegas.

## A fronteira entre ferramenta e conteúdo

A fronteira é o `sistema/ferramenta.json`. Skill, agente, regra, hook ou script novo do modelo entra
na lista na mesma mudança que o cria; o verificar acusa o que ficar de fora. O que o usuário cria
para si fica fora da lista e nunca é tocado. A memória dos agentes (`.claude/agent-memory/`) é
conteúdo do usuário e fica em `preservar`: o atualizador traz o índice de um agente novo e nunca
sobrescreve o que já foi aprendido.

Parâmetro novo de hook ou de script entra em três lugares na mesma mudança: no
`sistema/config.json`, com a explicação no `_leia_me` da seção; no `PADRAO` de
`.claude/hooks/_config.py`, para valer mesmo sem o arquivo; e num caso da bateria.

## Referências que não envelhecem

Mudança que mexe em caminho corrige, na mesma passada, as referências em skill, regra e documento.
Duas conferências, que o verificar roda:

- `python .claude/scripts/checar_caminhos.py` acha caminho citado que não existe e wikilink sem
  destino (`--tudo` inclui as notas).
- `python .claude/scripts/checar_metodo.py` confere o método: o `CLAUDE.md` abaixo do teto de
  linhas, que toda regra citada nele existe e toda regra de `.claude/rules/` é citada nele, que todo
  agente do manifesto tem frontmatter completo e memória, e que o roteamento cita só skill e agente
  que existem e cobre todos eles.
