---
name: fechar-dia
description: Fecha o dia comparando o plano com o que o log mostra. Lê o plano do dia (a seção Hoje de gerencial/dia/, gravada pela planejar-dia, por padrão), confronta com o log automático de escrita e de pedidos, escreve a seção Fechamento no diário com o que foi feito, a diferença para o plano e o próximo passo, e sela o dia com fechado true, que o torna imutável. Disparada só pelo usuário, no fim do dia.
disable-model-invocation: true
---

# Skill: fechar-dia

## Papel

Encerrar o dia com um registro que não muda mais. O diário já se escreve sozinho ao longo do dia,
na seção "Registro automático", e a narrativa que a pessoa foi deixando fica fora dela. O
fechamento acrescenta a única coisa que nenhum hook sabe fazer: dizer o que o dia foi em
comparação com o que tinha sido planejado, e por quê.

Quem dispara é sempre o usuário (`/fechar-dia`, "fecha o dia", "encerrando por hoje"), porque
selar é irreversível: depois do `fechado: true`, a barreira de escrita recusa qualquer edição no
diário do dia.

## Argumento

- `/fechar-dia` fecha hoje.
- `/fechar-dia AAAA-MM-DD` fecha um dia que ficou aberto.

## Fluxo

**1. Rascunho.** Rode e leia a saída inteira:

```bash
python .claude/scripts/fechar_dia.py <AAAA-MM-DD>
```

Ele lê o plano em `fechamento.plano_do_dia` do `sistema/config.json` (por padrão
`gerencial/dia/<data>.md`, seção "Hoje"), o log de escrita e o log de pedidos do dia, e devolve
cada item do plano com o rastro que o log tem dele, o que apareceu fora do plano e os números do
dia. Sem plano registrado, o fechamento conta o dia sem comparação, e isso é dito no texto.

**2. Classificar sozinho o que der.** Item "com rastro" foi tocado, e só vira "feito" se o
fechamento da demanda ou a conversa mostrarem que concluiu. Item "provável" é um palpite pelo
nome do arquivo: confira antes de afirmar. Item "sem rastro" ou "só conversa" é a única coisa que
vira pergunta, numa mensagem só, com no máximo três perguntas: pode ter sido reunião, análise ou
conversa que não gerou arquivo.

**3. Escrever a seção `## Fechamento`** no `diario/<data>.md`, fora da seção gerada, com Edit:

- uma frase de veredito do dia contra o plano ("planejei três, fechei dois, o terceiro esperou o
  retorno da área"), e dia fraco é escrito como fraco;
- o que foi feito, por demanda, em parágrafo curto e em linguagem de negócio;
- a diferença para o plano e o motivo de cada desvio;
- `### Amanhã`, com um próximo passo só, concreto o bastante para começar sem pensar.

Nunca edite a seção entre os marcadores `registro-automatico`, e nunca reescreva a narrativa que já
estava no arquivo: acrescente. Régua de escrita do `CLAUDE.md`.

**4. Selar.** Mostre a seção escrita e, com o OK do usuário (o próprio pedido de fechar vale como
OK quando ele já leu o rascunho), rode:

```bash
python .claude/scripts/fechar_dia.py --selar <AAAA-MM-DD>
```

O script recusa selar sem a seção `## Fechamento`, refaz a seção gerada uma última vez e grava
`fechado: true` e `fechado_em` no frontmatter. Responda em uma linha que o dia foi fechado.

## Boas práticas

- O log diz o que foi tocado. Só a pessoa sabe o que ficou pronto. Pergunte a segunda coisa,
  nunca a primeira.
- Dia já fechado não é reaberto. Correção ou coisa esquecida entra no diário do dia seguinte,
  citando o dia fechado.
- O fechamento não publica nada. Commit e push continuam sendo a `publicar`, disparada à parte.
- Texto que vai sair da máquina a partir do fechamento (daily, mensagem ao gestor) passa antes por
  `python .claude/scripts/mascarar.py`.
