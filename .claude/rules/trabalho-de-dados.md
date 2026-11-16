# Definição de pronto de trabalho de dados

Vale quando a demanda tem forma de análise, de previsão ou de modelo: estimar, prever, segmentar,
explicar por que um número mudou, decidir se um teste deu resultado. Ela passa pela esteira como
qualquer outra, com triagem, portões e fechamento. O que esta regra muda é o critério de pronto, que
o `analisar-especificacao` escreve no GATE 1 e o `qa` confere antes do fechamento.

## Por que o critério é outro

Numa tela, o comportamento é determinístico: ela abre ou está com defeito. Num experimento, o
resultado é a informação. Um modelo que não bate a linha de base encerra a fase com aprendizado
válido, desde que a comparação tenha sido feita direito. Critério de aceite que exige uma acurácia
mínima antes de qualquer experimento rodar promete o que ninguém pode garantir, e a demanda trava
num número inventado.

## O que escrever no lugar

- **Linha de base declarada antes de modelar.** O palpite simples, a média do período anterior, a
  regra de negócio que já existe hoje. Sem ela não dá para afirmar ganho, e ela entra no
  `contexto.md` antes do primeiro experimento.
- **Critério de decisão, e não de resultado.** "Comparar três abordagens contra a linha de base, com
  validação que respeita o tempo, e decidir seguir ou parar com o número na mesa" é verificável.
  "Atingir 90% de acurácia" é torcida.
- **O que encerra a fase, inclusive o encerramento negativo.** Descobrir que o dado disponível não
  sustenta a pergunta é entrega, e precisa estar escrito como tal desde a abertura. O fechamento
  diz o que foi testado, contra o quê, e por que a resposta foi não.
- **A faixa, e não só o ponto.** Projeção sai com intervalo, e quem decide olha o pior caso
  plausível. Número solto onde a decisão precisa de faixa é limitação, e ela vai escrita no
  fechamento.

## Exemplo fictício

Pedido: prever a demanda semanal de um item para planejar a compra. Critério ruim: "erro abaixo de
5%". Critério bom: "a linha de base é a média das últimas quatro semanas; duas abordagens são
comparadas com ela em validação por janela móvel nos últimos seis meses; segue para uso a que
reduzir o erro em pelo menos um quinto e trouxer intervalo de 80%; se nenhuma reduzir, a demanda
fecha recomendando manter a média, com o motivo".

## Cuidados que valem sempre

- A divisão entre treino e teste respeita o tempo quando o dado tem tempo. Embaralhar série temporal
  vaza o futuro para o passado e produz um número bom que não se repete.
- A métrica casa com o custo do erro no negócio. Errar para cima e errar para baixo raramente custam
  o mesmo, e isso se diz no critério.
- Dado real usado no experimento mora em `local/<demanda>/`. O que vai para o caderno é o método, a
  comparação e o resultado agregado, pela `.claude/rules/seguranca.md`.
