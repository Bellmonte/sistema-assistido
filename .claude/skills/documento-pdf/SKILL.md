---
name: documento-pdf
description: Converte o markdown de um documento que sai para outra pessoa (fechamento, proposta, parecer, relatório) em .docx ou PDF, com capa, sumário, rodapé com autoria e classificação, corpo justificado e tabela que não parte entre páginas. O markdown continua sendo a fonte, e o arquivo entregue é gerado de novo sempre que ela muda. Use quando o usuário disser "gera o PDF", "manda em Word", "isso vai virar documento para a gestão". Módulo opcional pdf, ligado em sistema/config.json.
---

# Skill: documento-pdf

## Antes de tudo

Confira que o módulo `pdf` está ligado (`modulos.pdf.ligado` em `sistema/config.json`). Desligado,
diga isso em uma frase, aponte a `.claude/rules/modulos.md` e pare.

## Fluxo

1. **O texto primeiro.** O documento segue a `.claude/rules/documento-que-sai.md` e passa pelo
   `redator` antes de converter, e pelo `seguranca` quando levar dado real ou nome de cliente.
   Converter texto que ainda vai mudar só gera arquivo velho.
2. **Converter**:

   ```bash
   python .claude/scripts/md_para_pdf.py <fonte.md> --pdf --versao N
   ```

   Sem `--pdf`, sai só o `.docx`, para quem precisa editar. Autor, cargo e classificação vêm de
   `modulos.pdf` e podem ser trocados na chamada (`--autor`, `--cargo`, `--classificacao`); peça
   pública sai com `--classificacao ""`. `--sem-capa` e `--sem-sumario` servem a documento curto.
3. **Pela saída**:

   | Código | O que aconteceu | O que fazer |
   |---|---|---|
   | 0 | gerado ao lado da fonte, com o mesmo nome | dizer o caminho |
   | 2 | falta o python-docx, ou a fonte não abre | repetir a instrução de instalação que o script deu; nunca instalar sem o usuário pedir |
   | 3 | o .docx saiu e o PDF não (sem Word e sem LibreOffice) | dizer o motivo e que o .docx abre em qualquer editor que exporta PDF |

4. Responda com o caminho do arquivo. Fonte e entrega convivem: quando a fonte mudar, os dois são
   regerados juntos.

## Armadilhas do markdown

Cada linha de citação (`> `) vira um parágrafo próprio, então um aviso em citação fica numa linha
só. Figura larga vai entre `<!-- paisagem -->` e `<!-- retrato -->`, e `<!-- quebra -->` força nova
página.
