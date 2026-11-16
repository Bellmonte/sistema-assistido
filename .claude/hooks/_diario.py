#!/usr/bin/env python3
"""O diario do dia: a secao que o sistema escreve sozinho e a narrativa que e da pessoa.

Um arquivo por dia em diario/AAAA-MM-DD.md, com duas partes que nunca se misturam:

- a secao gerada, entre os marcadores INICIO e FIM abaixo, escrita pelo registrar_dia.py a partir
  do log bruto e refeita a cada resposta. Ela diz o que foi tocado, quando e de qual demanda;
- todo o resto, que e a narrativa escrita a mao (ou pelo Claude a pedido): o que foi feito, o que
  foi decidido, o que ficou aberto. O hook nunca toca nessa parte.

Quando o dia e fechado (frontmatter `fechado: true`, gravado pelo fechar_dia.py), o arquivo vira
imutavel: o hook para de refazer a secao e a barreira de escrita recusa qualquer edicao.

Usado pelo registrar_dia.py, pelo cobrar_diario.py, pelo abrir_dia.py e pelo fechar_dia.py, para
os quatro concordarem sobre o que e narrativa.
"""
import io
import os
import re

INICIO = "<!-- registro-automatico:inicio -->"
FIM = "<!-- registro-automatico:fim -->"
TITULO = "## Registro automático"

_BLOCO = re.compile(re.escape(INICIO) + r".*?" + re.escape(FIM) + r"\n?", re.S)
_FRONT = re.compile(r"^﻿?---\s*\n.*?\n---\s*\n?", re.S)


def caminho(raiz, dia):
    return os.path.join(raiz, "diario", dia + ".md")


def ler(p):
    try:
        with io.open(p, encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return ""


def narrativa(texto):
    """O que a pessoa escreveu: o arquivo sem frontmatter e sem a secao gerada."""
    texto = _FRONT.sub("", texto or "", count=1)
    return _BLOCO.sub("", texto).strip()


def tem_narrativa(p):
    return bool(narrativa(ler(p)))


def aplicar_bloco(texto, bloco):
    """O texto com a secao gerada trocada pela nova. Sem secao, ela entra no fim. A narrativa
    fica exatamente como estava."""
    novo = INICIO + "\n" + bloco.strip() + "\n" + FIM + "\n"
    if _BLOCO.search(texto or ""):
        return _BLOCO.sub(lambda _m: novo, texto, count=1)
    if not (texto or "").strip():
        return novo
    return texto.rstrip() + "\n\n" + novo


def titulo_do_dia(texto):
    """O primeiro `## ` da narrativa, que e o titulo que a pessoa deu ao dia."""
    for linha in narrativa(texto).splitlines():
        if linha.startswith("## "):
            return linha[3:].strip()
    return ""
