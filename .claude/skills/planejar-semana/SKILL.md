---
name: planejar-semana
description: Opcional, ligada por ritmo.grade_semanal no config, para quem trabalha em sprint. Monta o calendário concreto da PRÓXIMA semana (segunda a sexta, só uma semana para a frente) distribuindo as demandas em aberto de forma equilibrada, com reserva de dias para a fila de chamados. Lê o estado em aberto do caderno ao fim da semana, respeita as dependências entre tarefas-filhas dos épicos, gira as frentes em vez de afunilar uma só, e grava a grade dia a dia que a reporte-dia consome para já oferecer a tarefa planejada do dia. Encadeada no fim da reporte-semana (roda junto), mas também serve avulsa. Transversal.
---

# Skill: planejar-semana (calendário concreto da próxima semana)

## Papel
**Opcional.** O padrão do caderno é o plano do dia com até três prioridades, da `planejar-dia`. Esta grade é para quem trabalha em sprint e liga `ritmo.grade_semanal` no `sistema/config.json`: com ela desligada, a `reporte-semana` não a encadeia, e pedida avulsa ela roda do mesmo jeito.

Transformar o que está em aberto no caderno num **calendário dia a dia da próxima semana**, equilibrado e realista. É o passo que falta entre o "Foco da próxima semana" que a `reporte-semana` decide (a intenção) e o "Hoje" que a `reporte-dia` monta todo dia (a execução). A semanal diz para onde ir, esta skill quebra isso em dias, e a daily lê a grade e já parte da tarefa planejada.

**Escopo: só UMA semana para a frente.** Não monta cronograma longo. Planeja a próxima semana útil (segunda a sexta) e para. A cada sexta o processo se repete com o estado novo, então o plano longo emerge semana a semana em vez de ser cravado de uma vez.

Irmã da `reporte-dia` (que consome a grade) e da `reporte-semana` (que a dispara). Só lê o caderno e escreve em `gerencial/semana/`; não mexe em demanda nem cria registro de demanda.

## Argumento (opcional)
- `/planejar-semana`: planeja a semana seguinte à de hoje (a que começa na próxima segunda).
- `/planejar-semana AAAA-MM-DD`: trata esse dia como a semana que FECHA e planeja a seguinte. É o modo que a reporte-semana usa ao encadear, passando a própria data de referência.
- `--fila=N` ou `--fila=seg,qui`: sobrescreve a reserva de fila (padrão de 2 dias, segunda e quinta).
- `--prioridade=COD`: dá peso a uma frente no rodízio (por exemplo `--prioridade=APP-002` para fechar a frente da aplicação antes). Sem isso, o rodízio é parelho.

## Datas
Trabalho é **segunda a sexta**. A partir da referência:
- **Semana a planejar** é a semana útil seguinte. Se a referência é hoje, é a próxima segunda a sexta; se é uma data (modo encadeado), é a semana seguinte à que contém essa data.
- Resolva `SEG` (segunda alvo) e `SEX` (sexta alvo) da semana a planejar.
- **Rótulo humano:** `Semana DD-DD <mês> AAAA` (mesmo padrão da semanal).
- **ID da semana (pasta):** semana ISO da segunda alvo, `date -d <SEG> +%G-W%V` (por exemplo `2026-W30`). O Git Bash resolve `date -d`.
- **Semana corrente (a que fecha)** é a semana da referência; o ID dela é `<ID-1>` em relação à alvo.

## Fontes (sempre na raiz do caderno)
1. **`demandas/*/DEM_*/`**, o estado em aberto e insumo principal:
   - **Aberta ou fechada:** fechada tem `fechamento.md` ou `documentacao.md` no topo (ou, sendo épico, todas as filhas fechadas mais a documentação do épico). Sem isso, está aberta.
   - **Estágio de cada demanda ou filha**, do mais adiantado ao mais cru: `documentacao.md` (fechada), `entrega.md` (desenvolvimento pronto, só falta documentar ou o GATE 2), `plano.md` (passou o GATE 1, pronta para desenvolver), `contexto.md` (analisada) e `solicitacao.md` (crua).
   - **Épicos** (pasta com filhas `DEM_XXX.NN`): leia o estágio de CADA filha e o **mapa de dependências** (tabela "Depende de" no `EPICO_*.md` ou no `solicitacao.md` do pai). Só é agendável a filha cujas dependências já fecharam OU cabem antes dela na própria semana.
2. **`gerencial/semana/<ID-1>/resumo.md`**, o "Foco da próxima semana" que a semanal acabou de gravar. É a intenção estratégica, e a grade a materializa. Quando encadeada, esse arquivo acabou de nascer nesta mesma rodada.
3. **`gerencial/semana/<ID-1>/plano-semana.md`** (se existir), a grade da semana que está fechando. Serve de continuidade: o que estava planejado e não fechou volta para a fila de candidatos da próxima.
4. **`demandas/INC_incidentes/DEM_INC-*/`**, incidentes com Status diferente de ESTABILIZADO. Não viram tarefa de épico; se um incidente aberto exige trabalho seu na semana, reserve nele um espaço, que conta como fila ou operação e não como épico.

## Regras de distribuição (o motor)
1. **Uma tarefa substancial por dia focado.** Tarefa leve (documentar uma filha já validada, fechar um épico curto) pode juntar duas num dia. Tarefa pesada (investigação ou coleta profunda, construção de vários dias) ocupa o espaço inteiro e, se não couber, segue na semana seguinte, sem espremer.
2. **Reserva de fila de chamados.** O padrão é **2 dias por semana, segunda e quinta**, que abre a semana na fila e dá um respiro no meio. Esses dias recebem "Fila de chamados" e sobram 3 dias de épico. A reserva é sobrescrita por `--fila`. Uma demanda com data de início marcada dentro da semana (por exemplo uma task de sprint que arranca na segunda) vive nesse espaço de fila e não toma dia de épico.
3. **Dependência manda.** Nunca agende uma filha antes das dependências dela. Se a dependência fecha nesta mesma semana, a filha pode vir depois dela, no mesmo intervalo.
4. **Rodízio, sem afunilar.** Gire as frentes abertas para todas andarem, e evite a mesma frente em dias seguidos se houver outra frente pronta para avançar. Exceção: com `--prioridade`, a frente escolhida ganha mais dias.
5. **Fechar rápido o que está quase pronto.** Filhas em `entrega.md` (só falta o GATE 2 ou documentar) e épicos a um passo do fim entram cedo na semana, porque tiram uma frente da mesa e liberam foco.
6. **Gate é trabalho seu, marcado.** Validação no Power BI Desktop, decisão que depende de gestor ou de governança externa entram como item **seu** (tipo `gate`), e não como desenvolvimento. Deixe explícito com quem está a bola.
7. **Só entra o que dá para começar.** Filha com dependência não satisfeita nem agendável na semana fica fora da grade e vai para a seção "Fora da grade" com o motivo (dependência, começa em data futura, aguardando governança).

## Saída (o artefato que a daily lê)
Grave em **`gerencial/semana/<ID>/plano-semana.md`**, com o `<ID>` da semana ALVO. Crie a pasta se não existir; a semanal daquela semana depois escreve `resumo.*` na mesma pasta, sem colisão de nome.

Estrutura:
```
# Plano da semana <ID>: <Rótulo humano>

Gerado em DD-MM-AAAA a partir das demandas em aberto ao fim da semana <ID-1>.
Reserva de fila: <dias> (padrão segunda e quinta). Frente prioritária: <COD ou "rodízio parelho">.

## Grade
| Dia | Data  | Frente   | Tarefa                                   | Tipo  |
|-----|-------|----------|------------------------------------------|-------|
| Seg | DD/MM | Chamados | Fila de chamados                         | fila  |
| Ter | DD/MM | APP-002  | .06 Modelo de dados                      | epico |
| Qua | DD/MM | BI-001   | .02 Mapa dashboard, base e origem        | epico |
| Qui | DD/MM | Chamados | Fila de chamados                         | fila  |
| Sex | DD/MM | BI-002   | Você valida .06 e .07 no Desktop         | gate  |

## Fora da grade esta semana
- <FRENTE>.<NN> <título>: <motivo, como dependência X aberta, começa em DD/MM ou aguardando governança>
```
O tipo é um de `fila`, `epico` e `gate` (identificadores, sem acento). A coluna Tarefa nomeia a filha pelo número e pelo título curto (o mesmo do mapa do épico), para a daily casar direto.

## Fluxo (3 fases)
1. **Ler:** resolva SEG, SEX e o ID da semana alvo; percorra as demandas em aberto, com estágio e dependências das filhas; leia o foco da semanal (`<ID-1>/resumo.md`) e o plano da semana que fecha (`<ID-1>/plano-semana.md`) para a continuidade.
2. **Montar a grade:** aplique as regras acima. Rodando avulsa e sem argumentos, use os padrões (fila na segunda e na quinta, rodízio parelho) e mostre a grade pronta para ajuste, sem perguntar antes. Encadeada pela semanal, faça o mesmo sem travar o fluxo.
3. **Salvar e mostrar:** grave `plano-semana.md` e mostre a grade no chat. Deixe claro que a `reporte-dia` vai puxar dela o candidato de "Hoje" automaticamente.

## Boas práticas
- Só uma semana para a frente. Não invente cronograma de meses; a repetição semanal constrói o longo prazo.
- Equilíbrio antes de velocidade: melhor toda frente andar um passo do que uma fechar e as outras pararem. `--prioridade` é a válvula para quando você quiser o contrário.
- A realidade escorrega. A grade é um ponto de partida para a daily, e a daily sempre confirma.
- A prosa do cabeçalho e dos motivos segue a régua de escrita do CLAUDE.md: natural, sem travessão, sem a construção "não é X, é Y", sem pergunta retórica, sem palavra pomposa. A grade é tabela fácil de bater o olho, com frase curta.
- Só lê o caderno e escreve em `gerencial/semana/<ID>/plano-semana.md`; não toca demanda nem cria registro de demanda.
