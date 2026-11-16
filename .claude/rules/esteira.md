# Esteira, trilhos e frentes

Como uma demanda anda do pedido à entrega, e quanto registro cada tipo de trabalho pede.

## Gavetas de demanda

O `<TIPO>` sai do prefixo do código da demanda:

| Prefixo | Gaveta | Uso |
|---|---|---|
| `TSK` | `TSK_tasks-sprint/` | task de sprint ou chamado comum |
| `INC` | `INC_incidentes/` | quebra ou instabilidade não planejada |
| `BI` | `BI_projetos/` | épico ou projeto de BI |
| `APP` | `APP_aplicacao/` | frente de aplicação |

Prefixo novo cria a gaveta `PREFIXO_descricao/` no mesmo padrão, e ganha linha em `gavetas` no
`sistema/config.json`. Épico tem filhas numeradas dentro da própria pasta:
`DEM_BI-005/DEM_BI-005.01/`. Quem fecha é a filha; o pai guarda o plano e o consolidado.

## Os trilhos

O peso do registro acompanha o tamanho do trabalho. **Quem escolhe o trilho é a triagem, na
abertura**, e o veredito é sempre mostrado com o motivo.

### Triagem (roda no `abrir-demanda`)

Sete sinais, todos verificáveis na entrada:

1. o pedido se quebra em tarefas independentes (vira épico com filhas)
2. toca mais de uma frente (pbi + dados, app + sql, …)
3. tem homologação formal, com rodadas de validação do solicitante
4. depende de terceiro (outra área, fornecedor, TI) para concluir
5. mexe em estrutura: modelo semântico, origem/ETL, banco, pipeline
6. é objeto novo do zero (greenfield)
7. o objeto alvo já tem histórico de retorno de validação em `gerencial/objetos/`

**Nenhum sinal aceso: CURTO. Um sinal: CURTO, com a ressalva dita em voz alta. Dois ou mais:
LONGO.** Quebra ou instabilidade não planejada não passa por aqui: é INCIDENTE. O veredito é uma
proposta. Diga qual trilho e quais sinais acenderam, e siga; se o usuário discordar, troca.

### Trilho DIRETO (a demanda que já chega resolvida, ou o ajuste trivial)

Quando a demanda chega com o trabalho já feito, ou quando o pedido é um ajuste trivial e
reversível (largura de coluna, texto de título, cor, ordem de campo), a triagem não roda. A
demanda nasce e fecha na mesma sessão, com `solicitacao.md` e `fechamento.md`. O `contexto.md`
entra só quando há mecanismo que valha guardar. Sem GATE 1, auditor, conferência em ambiente,
mockup ou captura de conhecimento. Na dúvida entre DIRETO e CURTO, vale o DIRETO: promover
depois custa barato.

### Trilho CURTO (o padrão, e o caso mais frequente)

`solicitacao.md` → `contexto.md` (análise e plano na mesma folha) → `fechamento.md` (o que foi
feito, como, validação, cabeçalho de SLA e o bloco de valor).

### Trilho LONGO (épico, greenfield, multi-frente, homologação)

`solicitacao.md` → `contexto.md` → `plano.md` → filhas, cada uma no trilho curto →
`entrega.md` (com o parecer do auditor da frente e o veredito do `qa`) → `documentacao.md` →
`valor.md`.

### Trilho INCIDENTE (start próprio)

`solicitacao.md` (o relato como chegou) → `contexto.md` (causa raiz) → `fechamento.md`
(estabilização e o que evita a reincidência). Fecha só quando **estabilizado**, e o aprendizado
vai obrigatoriamente para o baú.

## A esteira

1. `abrir-demanda` cria a pasta, grava o SLA e **decide o trilho**.
2. `analisar-especificacao` confronta o pedido com a realidade técnica e escreve o critério de
   pronto. **[GATE 1]** Trabalho de dados escreve o critério pela
   `.claude/rules/trabalho-de-dados.md`.
3. Desenvolvimento, só nas frentes do escopo (ver "Frentes" abaixo).
4. O auditor da frente dá a segunda opinião, e no trilho longo o `qa` confere o critério item a
   item.
5. Validação no ambiente real. **[GATE 2]** Na frente APP, `validar-tela` percorre no navegador
   o fluxo alterado e deixa a evidência no `entrega.md`.
6. `fechar-demanda` escreve o fechamento, passa o texto pelo `redator` e encadeia
   `capturar-conhecimento` e `capturar-valor`.
7. `publicar` commita, dá push e fecha o galho. Ela tem efeito colateral e só roda quando o
   usuário dispara; no fim da esteira, as outras skills oferecem e esperam.

Fluxo curto, sem GATE 1: `reconciliar-bases`, `ata-reuniao`, `registrar-incidente`. O trilho
DIRETO vai de `abrir-demanda` direto para `fechar-demanda` e `publicar`.

## Frentes

O núcleo (esteira, registro, gestão) serve a qualquer stack. As frentes são pacotes opcionais:
quem não trabalha com elas apaga as pastas listadas, e o resto continua funcionando.

| Frente | Skills | Agente | Padrões |
|---|---|---|---|
| Power BI | `modelagem-dados` · `medidas-dax` · `montar-visuais` · `legibilidade-ia` · `auditar-performance` | `auditor-pbi` | `PADRAO_DAX` · `PADRAO_FORMATACAO` · `PADRAO_LEGIBILIDADE_IA` · `PADRAO_PERFORMANCE_PBI` · `PADRAO_VISUAL_DASHBOARDS` |
| Aplicação (APP) | `desenvolver-app` · `validar-tela` | `auditor-app` | `PADRAO_APP` · `PADRAO_PROMPT_AGENTE` |

Frente nova (SQL, automação, engenharia de dados) segue o mesmo desenho: uma skill por etapa de
construção, um auditor somente leitura e um padrão em `conhecimento/padroes/`. A matriz de
roteamento por frente fica em [[ROTEAMENTO_FRENTES]].

## Documentação proporcional

O trilho curto fecha em um documento só, e o rastro fino sai de graça do log. A documentação
pesada fica onde ela paga: épico, incidente e entrega com homologação. Formato de cada documento
em `conhecimento/modelos/`; a régua de SLA, complexidade e risco em
`conhecimento/padroes/PADRAO_SLA.md`. O que vale para o texto que sai para o solicitante está na
`.claude/rules/documento-que-sai.md`.

## Prontuário do objeto

Chamado é evento; **objeto é o que dura**. Todo fechamento que toca um objeto nomeado (um
dashboard, um agente, um pipeline) acrescenta uma linha em `gerencial/objetos/<objeto>.md`. É
dali que saem retrabalho, tempo de homologação e histórico de devolutiva, que nenhum registro por
chamado consegue enxergar. Formato em `conhecimento/modelos/prontuario-objeto.md`.

## Os dois marcadores de estado

| Arquivo | O que significa | Efeito |
|---|---|---|
| `ARQUIVADO.md` | parada por decisão | sai da contagem de abertas; vale para a pasta e todas as filhas |
| `AGUARDANDO.md` | travada em terceiro | continua aberta, sai da conta de esquecidas e ganha card próprio |

O `AGUARDANDO.md` leva frontmatter com `quem`, `desde` (`AAAA-MM-DD`) e `nota`. Passando de 30
dias, a espera acende em âmbar. Remover o arquivo devolve a demanda ao estado anterior. Marcador
não conta como toque na demanda.
