#!/usr/bin/env python3
"""Leituras baratas do ritmo do caderno, usadas pela abertura, pelo briefing e pela revisao semanal.

Duas perguntas que se repetem todo dia e precisam de resposta em milissegundos:

- **o que esta na fila de validacao do bau**: nota de `conhecimento/` com `status: pendente` no
  frontmatter, que a captura gravou sem parar a conversa e que espera o olhar do usuario (o gate
  assincrono da `.claude/rules/ritmo.md`);
- **que demanda aberta parou**: sem escrita ha `abertura.dias_para_parada` dias, contando pela
  data mais recente entre o log automatico e a data de modificacao dos arquivos da pasta.

As duas so leem: o frontmatter (os primeiros 4 KB de cada nota) e os arquivos de log dos ultimos N
dias. Nada aqui varre conteudo nem escreve.
"""
import os
from datetime import timedelta

import _comum

PASTA_DA_FILA = "conhecimento"


def _limpo(valor):
    return (valor or "").strip().strip("\"'").strip()


def fila_de_captura(raiz):
    """Notas do bau com status pendente, na ordem em que foram capturadas."""
    saida = []
    base = os.path.join(raiz, PASTA_DA_FILA)
    if not os.path.isdir(base):
        return saida
    for atual, pastas, arquivos in os.walk(base):
        pastas[:] = sorted(p for p in pastas if not p.startswith((".", "_")))
        for nome in sorted(arquivos):
            if not nome.endswith(".md"):
                continue
            caminho = os.path.join(atual, nome)
            campos = _comum.frontmatter(caminho)
            if _limpo(campos.get("status")).lower() != "pendente":
                continue
            saida.append({
                "caminho": os.path.relpath(caminho, raiz).replace("\\", "/"),
                "nome": nome[:-3],
                "capturado": _limpo(campos.get("capturado")),
                "origem": _limpo(campos.get("origem")),
                "contradiz": _limpo(campos.get("contradiz")),
            })
    return sorted(saida, key=lambda x: (x["capturado"] or "9999", x["caminho"]))


def ultima_escrita_no_log(raiz, agora, dias):
    """Ha quantos dias cada demanda apareceu no log pela ultima vez, olhando so `dias` para tras."""
    vistas = {}
    for recuo in range(0, max(0, dias) + 1):
        dia = (agora - timedelta(days=recuo)).strftime("%Y-%m-%d")
        for linha in _comum.ler_log(raiz, dia):
            demanda = linha.get("demanda")
            if demanda and demanda not in vistas:
                vistas[demanda] = recuo
    return vistas


def idade_por_demanda(raiz, abertas, agora, dias):
    """Dias desde a ultima escrita de cada demanda aberta: a mais recente entre o log dos ultimos
    `dias` dias e a data de modificacao (`parada`, que o abrir_dia.demandas_abertas ja traz)."""
    no_log = ultima_escrita_no_log(raiz, agora, dias)
    saida = {}
    for d in abertas:
        fontes = [x for x in (d.get("parada"), no_log.get(d.get("nome"))) if x is not None]
        saida[d.get("nome")] = min(fontes) if fontes else None
    return saida


def demandas_paradas(raiz, abertas, agora, dias):
    """Demandas abertas sem escrita ha `dias` dias ou mais. Zero desliga a sonda.

    Demanda em espera de terceiro (AGUARDANDO.md) fica de fora, porque o atraso nao e de quem
    trabalha nela.
    """
    if not dias or dias <= 0:
        return []
    idades = idade_por_demanda(raiz, abertas, agora, dias)
    paradas = []
    for d in abertas:
        if d.get("espera"):
            continue
        idade = idades.get(d.get("nome"))
        if idade is None or idade >= dias:
            item = dict(d)
            item["sem_escrita"] = idade
            paradas.append(item)
    return sorted(paradas, key=lambda x: -(x["sem_escrita"] if x["sem_escrita"] is not None else 10 ** 6))
