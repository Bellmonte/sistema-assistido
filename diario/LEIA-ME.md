# Diário

Uma entrada por dia de trabalho relevante: `AAAA-MM-DD.md`. Registre o que fez, as decisões e os
aprendizados. É matéria-prima do baú, da daily, da semanal e dos 1:1s.

O título do dia vem no primeiro `## ` do arquivo, e é ele que o painel mostra em "Últimos dias
narrados". Se o arquivo já existe, anexe a seção nova sem reescrever o que estava lá.

Cada dia tem duas partes que não se misturam. A seção "Registro automático", entre dois
marcadores de comentário, é escrita sozinha pelo hook `registrar_dia.py` a partir do log e refeita
a cada resposta: pedidos, arquivos tocados por demanda e entregas declaradas. Todo o resto é a
narrativa, e o hook nunca encosta nela. O `cobrar_diario.py` segura o fim da sessão quando houve
trabalho e só existe a seção gerada.

O log bruto mora em `local/.log/`, fora do git, uma linha por escrita de arquivo e outra por
pedido. É rastro de máquina; o que atravessa máquinas é a narrativa destilada aqui. Dias antigos
podem ter ficado em `diario/.log/`, que continua sendo lido.

O dia termina com a skill `fechar-dia`, que acrescenta a seção `## Fechamento` comparando o plano
com o feito e grava `fechado: true` no frontmatter. Depois disso a barreira de escrita não deixa
reescrever o arquivo, e o que faltou entra no diário do dia seguinte.
