# A leitura de `local/` é liberada, e a trava fica na saída

**Data:** 11-11-2026. Revisa a linha de `local/` em [[processo_espelho_separado_do_material_bruto]].

## Problema

A primeira versão do caderno negava `Read(local/**)` no `.claude/settings.json`. A intenção era
boa, porque `local/` guarda material bruto recebido, mas o efeito no dia a dia foi o contrário do
esperado. A planilha do solicitante, a extração e o PDF do chamado são justamente o que a demanda
precisa analisar, e com a pasta fechada o trabalho acontecia de um destes jeitos ruins: o usuário
colava o conteúdo no chat (que é saída, e sem controle nenhum), copiava o arquivo para uma pasta
versionada (que é pior ainda) ou desistia da análise. A permissão também não impedia nada que
importa, porque um script chamado pelo Bash lia a pasta do mesmo jeito.

Ao mesmo tempo, a configuração não negava `git push --force`, que é a única operação do dia a dia
capaz de apagar trabalho de outra máquina sem volta.

## Decisão

A régua é sobre o que sai, e não sobre o que se vê. Ler `local/` passa a ser permitido, e a
proteção fica concentrada na saída:

- `local/` continua fora do git pelo `.gitignore`, com exceção do `LEIA-ME.md`;
- a trava em `.githooks/pre-commit` barra segredo nas linhas que vão para o commit;
- a skill `publicar` lista o que vai entrar, sinaliza o que parece segredo ou dado bruto, adiciona
  por caminho e espera o OK;
- resposta, documento e mensagem de commit nunca citam valor sensível: mascaram (`<TOKEN>`);
- `git push --force` e variantes ficam negados por permissão.

As leituras de `.env`, chave, certificado e arquivo de credencial continuam negadas, porque ali
não existe análise a fazer, só segredo.

## Consequência

O Claude pode abrir o material da demanda onde ele está, e o registro continua citando o caminho
em `local/<demanda>/`, nunca o conteúdo. Quem prefere a pasta fechada na própria máquina acrescenta
`"Read(local/**)"` na lista `deny` do `.claude/settings.local.json`, que é configuração por máquina
e não viaja no git. A conferência de integridade do `pacote_local.py` continua útil do mesmo
jeito, porque o veredito por hash é mais confiável que qualquer leitura a olho.
