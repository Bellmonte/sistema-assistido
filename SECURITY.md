# Segurança: regras em linguagem humana

Para qualquer pessoa que use este repositório.

1. Segredo (senha, chave, token, connection string) nunca entra em arquivo nem em resposta. Use o placeholder `<TOKEN>`.
2. Dado corporativo bruto e sensível vive em `local/` (fora do git) ou nos sistemas sancionados da empresa, nunca no repositório.
3. Dado pessoal de terceiros é sensível (LGPD): anonimize antes de registrar.
4. Ative a trava com `git config core.hooksPath .githooks`. Ela barra commit com cara de segredo, mas não é infalível: olhe a lista de arquivos antes de commitar.
5. As permissões do `.claude/settings.json` negam a leitura de `.env`, chave e certificado, e negam `git push --force` e variantes. A leitura de `local/` é liberada de propósito: a régua é sobre o que sai, e o material da demanda precisa ser lido para o trabalho acontecer. Quem prefere a pasta fechada nega `Read(local/**)` no `.claude/settings.local.json`.
6. A skill `publicar` só roda por comando, lista o que vai entrar, aponta o que parece segredo ou dado bruto e espera o OK antes do commit.
7. Segredo que já foi commitado uma vez continua no histórico. Troque o segredo, considerando-o comprometido, e limpe o histórico.
8. O caderno guarda o seu trabalho. Mantenha o seu repositório privado, mesmo que este modelo seja público.

Se você encontrar uma falha no próprio sistema, como um hook que deixa segredo passar, reporte pelo canal privado do GitHub em Security, opção "Report a vulnerability", e não por issue pública, para o desvio não ficar exposto antes da correção. Nunca cole o segredo no relato.
