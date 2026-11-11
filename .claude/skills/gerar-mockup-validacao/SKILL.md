---
name: gerar-mockup-validacao
description: Gera um mockup HTML autocontido para validação visual de uma solução ou desenho (arquitetura, modelo de dados, contrato, fluxo ou pipeline, layout, antes e depois, KPIs de diagnóstico). Transversal a todas as frentes. Use no GATE 2 para validar o que foi construído ou desenhado, ou no GATE 1 para visualizar a solução proposta, sempre que o entregável for visual ou estrutural o bastante para se beneficiar. NÃO use para ajuste trivial, documento de texto puro sem estrutura, nem para dashboard do Power BI cujo próprio Desktop já é a validação.
---

> DESTINO: o `.html` gerado vive na pasta da demanda (`demandas/<TIPO>/DEM_<COD>/mockup_<slug>.html`). É registro INTERNO do caderno e não vai para documentação compartilhada com o cliente, a menos que o usuário peça.

# Skill: gerar-mockup-validacao (apoio de validação visual)

Transforma um entregável denso de texto (um desenho de arquitetura, um modelo de dados, um contrato, um fluxo) numa página HTML que se valida no olho. Nasceu porque um mockup vale mais que três páginas de tabela markdown na hora de o usuário bater o martelo num gate. É utilitária e transversal: qualquer frente aciona; ela não decide arquitetura nem escreve código de produção, só espelha numa forma visual o que já foi decidido.

Princípio central: o mockup NÃO inventa. Ele espelha o entregável real (o `plano.md`, o `contexto.md`, o documento de desenho, a `entrega.md`) com os DADOS REAIS do diagnóstico semeados nas tabelas e nos KPIs, nunca placeholder genérico. Se o mockup mostra um número, esse número saiu do registro.

## 0. Gate de relevância (ANTES de tudo)

AGE quando o entregável tem forma visual ou estrutural que o texto esconde:
- desenho de arquitetura, modelo de dados (tabelas, colunas, relação), contrato de interface;
- fluxo ou pipeline, grafo de dependência, cadeia de etapas;
- antes e depois de uma refatoração, KPIs de um diagnóstico, mapa de-para;
- layout ou tela proposta antes de construir (mockup de conceito no GATE 1).

PASSA A VEZ (não gera, e diz por que em uma linha) quando:
- é ajuste trivial, pontual, ou documento de texto puro sem estrutura visual;
- já existe a COISA REAL para validar e o mockup seria redundante. O caso clássico é o dashboard do Power BI, cujo `montar-visuais` entrega o próprio `.pbip` e a validação é abrir o Desktop (ali o mockup só ajuda como conceito ANTES de montar, e não depois);
- o entregável ainda está cru demais, sem números nem estrutura para espelhar. Nesse caso, espere o desenho amadurecer.

Regra de bolso do "sempre que possível": gere quando o mockup encurta a validação de um gate. Se não encurta, não gere.

## 1. Insumos

- **O entregável a espelhar:** o documento canônico da demanda (`plano.md` no GATE 1; o desenho ou a `entrega.md` no GATE 2). É a fonte da verdade; o mockup não acrescenta decisão, só visualiza.
- **Os dados do diagnóstico:** os números e exemplos reais que já vivem no `contexto.md` e nos insumos (inventários, mapas, contratos). Vão semeados nas tabelas e nos KPIs.
- **O template:** são dois, na pasta desta skill, e formam o design system da casa, com paleta neutra nas variáveis CSS (troque pelas cores da sua empresa ali, se quiser). Copie e preencha, sem reinventar o CSS.
  - `template_mockup.html`: RELATÓRIO de validação, com KPI, antes e depois, tabela, grafo e critérios de aceite. É o padrão.
  - `template_fluxo_raias.html`: DIAGRAMA de fluxo em raias, com trilhas paralelas, marcos e a transferência de uma raia para outra. Use quando o entregável é um PROCESSO com etapas em ambientes ou atores diferentes (fluxo de branches, cadeia de ETL, desenvolvimento, homologação e produção, passagem entre áreas). Traz a faixa de passos de ponta a ponta no topo, o desenho no meio e um card por etapa embaixo.

## 2. Método (4 passos)

1. **Ler o entregável e escolher os blocos.** Do documento, tire as 3 a 6 ideias que se beneficiam de forma visual e associe cada uma a um bloco do template (KPI, antes e depois, tabela, fluxo, grafo, critérios). Não use todos os blocos por usar; use os que contam a história da validação.
2. **Semear com o real.** Preencha KPIs e tabelas com números e nomes que saem do registro (por exemplo "10 tabelas gold", "14 execuções sem efeito por dia", os nomes de objeto do inventário). Onde o nome for hipótese do padrão proposto, e não o objeto real que existe hoje, marque "ilustrativo" no rodapé, para o mockup não mentir sobre o que já existe.
3. **Montar do template.** Copie o template escolhido para `demandas/<TIPO>/DEM_<COD>/mockup_<slug>.html`, mantenha o `<style>` intacto e troque só o miolo das seções. Numere as seções (01, 02, ...) e dê a cada uma uma abertura curta de uma linha.
4. **Conferir as regras duras** (seção 3) antes de entregar.

## 3. Regras duras (o que não pode quebrar)

- **Autocontido.** Zero dependência externa: sem CDN, sem fonte remota, sem imagem por URL, sem fetch. Tudo inline; imagem, se precisar, vira `data:` URI. Além de ser política de artefato, é o que faz o arquivo abrir em qualquer lugar e sobreviver versionado.
- **Tema claro e escuro.** Já resolvido no template por `prefers-color-scheme` e pelo override `data-theme` do botão "alternar tema". Não fixe cor fora das variáveis CSS.
- **Responsivo.** O body nunca rola na horizontal. Tabela larga vai sempre dentro de `.tbl-scroll`, e bloco largo também.
- **Segurança (regra dura da casa).** NUNCA um segredo, token ou connection string no HTML. NUNCA dado corporativo bruto: número agregado do diagnóstico pode; linha de dado real de cliente ou de pessoa, não. Dado pessoal de terceiro é anonimizado (LGPD). Na dúvida, agregue ou rotule.
- **Não mentir sobre o real.** Nome de objeto que é proposta do padrão (ainda não existe em campo) vai marcado como ilustrativo. O mockup é de validação e não pode passar hipótese como fato.

## 4. Saída e fluxo

1. Confirme o gate de relevância (0). Se passar a vez, diga em uma linha por que e siga sem gerar.
2. Gere `demandas/<TIPO>/DEM_<COD>/mockup_<slug>.html` do template, semeado com o real.
3. Entregue renderizado para o usuário validar no olho (o arquivo abre no navegador; se for útil, aponte o caminho clicável). O mockup é apoio do gate, e não um entregável a mais: some no fluxo normal (no GATE 1 ajuda a aprovar o plano; no GATE 2 ajuda a validar o que foi construído).
4. Não commite por conta própria; o mockup entra no commit da demanda pela `publicar`, como o resto do registro. Se o usuário pedir ajuste visual, itere no mesmo arquivo.

## 5. Onde encaixa na esteira

Transversal, chamada por outra skill ou avulsa:
- **GATE 1 (analisar-especificacao):** quando a solução proposta é conceitual ou estrutural, um mockup do desenho proposto ajuda a aprovar o plano com mais confiança.
- **GATE 2 (desenvolvimento de qualquer frente):** quando o que foi construído ou desenhado se lê melhor visualmente (modelo de dados, arquitetura, contrato, fluxo). É o caso mais forte.
- **Avulsa:** "gera um mockup para eu validar isso" em cima de qualquer documento de desenho já pronto.

Não substitui a validação real (abrir o Desktop no Power BI, rodar a cadeia nos dados): é um espelho para decidir mais rápido, e a prova final continua sendo o ambiente.

## 6. PDF e GIF do mockup (`render.py`)

O mockup nasce HTML, mas às vezes precisa virar anexo (PDF) ou entrar numa apresentação (GIF).
O `render.py` desta pasta faz os dois com o Chrome instalado, sem dependência de rede:

```
python render.py pdf  mockup.html saida.pdf [--retrato] [--claro] [--com-margem] [--check]
python render.py gif  mockup.html saida.gif --estagios 8 [--largura 920] [--ms 1100]
```

**NÃO gere o PDF mandando imprimir na mão.** O Chrome usa a largura do PAPEL como viewport
(A4 paisagem, cerca de 1054px; retrato, cerca de 733px), abaixo do breakpoint do template, e o
CSS responsivo empilha tudo e quebra o layout. Escalar com `zoom` ou com `transform` sozinho
também não resolve, porque a caixa de layout continua do tamanho original e o Chrome pagina
igual. O script renderiza numa largura fixa, neutraliza as media queries e reduz a página inteira.

**E não confie em conferir numa janela larga**: nela o breakpoint não dispara, então o layout
aparece certo enquanto o PDF sai quebrado (isso já custou algumas idas e voltas). O `--check`
salva duas capturas, larga e estreita: se as duas saem iguais, o layout não depende mais do
viewport e o PDF está correto.

Por padrão o PDF sai em paisagem, tema escuro e SEM margem, com o fundo sangrando até a borda,
sem faixa branca. Para impressão em papel de verdade, use `--com-margem --claro`.

**Para o GIF**, marque no HTML o que aparece em cada estágio:

| marca | efeito |
|---|---|
| `data-s="3"` | aparece A PARTIR do estágio 3 e fica (o desenho se constrói) |
| `data-on="3"` ou `data-on="3 4 5"` | fica esmaecido e ACENDE nos estágios listados (o passo corrente) |
| sem marca | cenário: visível desde o primeiro quadro |

Vale para qualquer elemento, do SVG ou do HTML, e é o que deixa o desenho, a caixa do passo e o
card da etapa se moverem juntos. Para testar as duas saídas, rode o `render.py` direto sobre os
templates desta pasta: o `template_fluxo_raias.html` já traz marcas `data-s` de exemplo para o
GIF, e os dois servem para conferir o PDF.
