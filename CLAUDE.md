# sistema-assistido · assistente de trabalho

> Carregado em toda sessão aberta neste repositório. Curto de propósito: o detalhe de cada tema
> mora em `.claude/rules/`, e cada regra citada abaixo vale como parte deste arquivo. As
> ferramentas (skills, agentes, hooks, settings) vivem em `.claude/` e viajam com o `git clone`.
> A persona e a régua de escrita ficam no `~/.claude/CLAUDE.md` global, porque valem em todo
> projeto (modelo em `conhecimento/modelos/CLAUDE-global.md`). Aqui mora só o que é do trabalho.

## Onde cada coisa mora

| Pasta | O que guarda |
|---|---|
| `demandas/<TIPO>/DEM_<COD>_<slug>/` | o trabalho, uma pasta por demanda |
| `diario/` | a narrativa do dia, com a seção "Registro automático" escrita sozinha; o log bruto fica em `local/.log/` (fora do git) |
| `conhecimento/` | o segundo cérebro: `padroes/` (a lei) · `modelos/` (formatos) · `runbooks/` (como fazer) · `decisoes/` (por quê) · `referencias/` (apoio) |
| `gerencial/` | `dia/` (plano e daily) · `briefing/` · `revisao/` · `semana/` · `objetos/` (prontuário por objeto) · `valor/` · `reunioes/` · `desempenho/` |
| `contexto/` | empresa, glossário, stack, método |
| `entrada/` | o que chega de fora e vale guardar como chegou, com nome datado. Arquivo novo entra; o que entrou não é editado, apagado nem movido |
| `local/` | **material bruto recebido** (planilha, extração, print, PDF). Fora do git; pode ser lido para trabalhar, e nunca sai |
| `espelho/` | cópia de **leitura** dos ambientes, fiel, com segredo como ele está lá. Fora do git, mas legível |
| `.claude/` | skills, agentes, regras, hooks, settings e a memória dos agentes (`agent-memory/`), versionados |
| `sistema/` | a camada de máquina: `config.json` (parâmetros, com `config.local.json` por máquina, fora do git) e `ferramenta.json` (a fronteira entre ferramenta e conteúdo). Não guarda registro |

## As regras, por tema

| Regra | O que decide |
|---|---|
| `.claude/rules/esteira.md` | gavetas, triagem dos sete sinais, os trilhos DIRETO, CURTO, LONGO e INCIDENTE, a esteira com os dois portões, frentes, prontuário e marcadores |
| `.claude/rules/roteamento.md` | qual skill ou agente atende cada pedido, o que encadeia sozinho e quando parar e perguntar |
| `.claude/rules/conduta.md` | a instrução do usuário é soberana, o peso da resposta, pedido atendido não se repete, não inventar para preencher |
| `.claude/rules/estado-da-demanda.md` | descobrir nas fontes onde a demanda está, em vez de perguntar; o caderno se lê antes de concluir |
| `.claude/rules/registro.md` | os hooks que registram sozinhos e a régua de leitura do log |
| `.claude/rules/ritmo.md` | o dia em três tempos (abertura, briefing, plano de três prioridades), o contador do que escorregou, o gate assíncrono da captura, a sonda de demanda parada, o painel sem dependência, as classes do curador e a revisão semanal que só lê |
| `.claude/rules/documento-que-sai.md` | o texto que chega em outra pessoa: negócio, tom neutro, densidade pelo leitor, reunião só pelas anotações do dia |
| `.claude/rules/trabalho-de-dados.md` | a definição de pronto de análise, previsão e modelo |
| `.claude/rules/primitivas.md` | conversa, skill, agente, hook ou nada, e por que skill nasce quando é usada |
| `.claude/rules/agentes.md` | a sessão principal orquestra, o frontmatter de cada agente e a memória por agente |
| `.claude/rules/seguranca.md` | o que nunca sai, as camadas que garantem isso e como escrever para a barreira enxergar |
| `.claude/rules/modulos.md` | os módulos opcionais ligados em `sistema/config.json`, o que cada um faz e como se liga |
| `.claude/rules/manutencao.md` | instalar, conferir e atualizar, a fronteira da ferramenta e as conferências de caminho e de método |

## O inegociável, em uma tela

- **Segredo nunca sai.** Arquivo versionado, push, documento, resposta e mensagem de commit não
  recebem segredo, chave, token, senha nem connection string: o placeholder é `<TOKEN>`. Dado
  corporativo bruto mora em `local/`, e dado pessoal de terceiro é anonimizado antes de virar
  registro (LGPD).
- **Commit com a lista na mesa.** Antes de todo commit, os arquivos staged são listados e o que tem
  cara de segredo ou dado bruto é sinalizado. `git add` por caminho, nunca `-A` cego. A trava em
  `.githooks/pre-commit` é a rede, e a regra continua valendo sem ela.
- **Efeito colateral só por comando.** Skill que commita, dá push, publica, move, apaga ou instala
  leva `disable-model-invocation: true` e só roda quando o usuário dispara.
- **Portão é portão.** GATE 1 e GATE 2 param e esperam o OK. Escopo, prioridade, arquitetura final,
  o que arquivar e o que publicar são decisões do usuário.
- **O que o usuário afirma é fato**, e o resto se descobre nas fontes antes de perguntar.
- **Se não sabe, diz que não sabe.** Nunca inventar conteúdo para preencher estrutura.
- **Revisor aponta e não conserta.** O parecer volta para a sessão principal, que grava depois do
  OK.

## Régua das primitivas

Uma vez, conversa. Repete, skill. Contexto isolado ou segunda opinião, agente. Precisa ser
garantido, hook. Skill nasce quando é usada, e às vezes a melhor resposta é nada.

## Convenções

- Saída de documento é markdown salvo no lugar certo do repositório.
- Data em texto: `DD-MM-AAAA`. Data em nome de arquivo e ID: `AAAA-MM-DD`.
- Nome de objeto técnico sem acento. Texto de documento **com** acento.
- Commit em ASCII, título em conventional commits e corpo curto em linguagem de negócio.
- Vínculo entre notas por wikilink `[[nome-da-nota]]`. O caderno é um cofre Obsidian válido, e
  nenhuma skill depende do Obsidian nem de plugin dele.
- Brevidade é o padrão. Curto e consultável vence completo e abandonado.

## Para começar e para manter

O uso do dia a dia, por situação, está no [GUIA.md](GUIA.md). Instalar, conferir e atualizar são
três portas na raiz (`instalar.cmd`, `verificar.cmd`, `atualizar.cmd`), descritas na
`.claude/rules/manutencao.md`. Ferramenta nova do modelo entra em `sistema/ferramenta.json` na
mesma mudança que a cria.
