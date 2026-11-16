---
name: reporte-horas
description: Monta o reporte de horas do mês por demanda e por dia, a partir do log local de escrita e de pedidos e do apontamento manual em CSV ou markdown, sem integração com ferramenta externa. Mostra medido, apontado e total, e grava em gerencial/horas/AAAA-MM.md. Use quando o usuário disser "quantas horas eu gastei", "fecha as horas do mês", "reporte de horas", "lança essa reunião de uma hora" ou precisar prestar conta de tempo. Módulo opcional horas, ligado em sistema/config.json.
---

# Skill: reporte-horas

## Antes de tudo

Confira que o módulo `horas` está ligado (`modulos.horas.ligado` em `sistema/config.json`).
Desligado, diga isso em uma frase, aponte a `.claude/rules/modulos.md` e pare.

## Princípio

**O medido é piso.** Ele sai do log local, e o log só vê o que deixou rastro na máquina. Reunião sem
escrita, ligação e trabalho longe do computador entram pelo apontamento manual, que soma ao medido e
nunca o substitui. O sistema oficial de horas, quando existir, continua sendo a fonte da verdade, e
este reporte serve para conferir o que foi lançado lá, sem nascer uma segunda verdade.

## Fluxo

1. **Lançar o que a máquina não viu**, quando o usuário pedir. Acrescente uma linha no arquivo de
   `modulos.horas.apontamento` (por padrão uma tabela markdown com data, demanda, horas e nota). O
   formato e um exemplo fictício estão em `.claude/skills/reporte-horas/exemplo-apontamento.md`. A nota é curta
   e não leva nome de pessoa nem conteúdo da demanda.
2. **Montar o reporte**:

   ```bash
   python .claude/scripts/horas.py AAAA-MM --gravar
   ```

   Sem o mês, vale o mês corrente. O arquivo vai para `modulos.horas.pasta`, e rodar de novo
   regrava o mesmo mês.
3. Responda em duas a três linhas: o total do mês, as demandas que mais pesaram e as linhas do
   apontamento que o script não entendeu, se houver.

## Guardrails

- Nunca inventar hora para fechar conta. Dia sem rastro e sem apontamento fica sem hora.
- O reporte é registro interno. Se for sair para outra pessoa, passa pela
  `.claude/rules/documento-que-sai.md` e pelo `redator`.
