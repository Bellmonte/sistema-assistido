#!/usr/bin/env python3
"""Fechamento do dia: compara o plano com o que o log mostra, e sela o dia.

Usado pela skill fechar-dia, em dois tempos:

    python .claude/scripts/fechar_dia.py [AAAA-MM-DD]          rascunho da comparacao, so le
    python .claude/scripts/fechar_dia.py --selar [AAAA-MM-DD]  marca o diario como fechado

O rascunho le o plano do dia (fechamento.plano_do_dia do config, por padrao o arquivo do dia em
gerencial/dia/, na secao fechamento.secao_do_plano, gravada pela planejar-dia) e o log bruto do dia, e devolve em
markdown: cada item do plano com o rastro que o log tem dele, o que o log mostra fora do plano, e
os numeros do dia. O rastro e evidencia de que algo foi tocado, e nunca prova de que ficou
pronto: isso so a pessoa sabe, e e o que a skill pergunta quando falta rastro.

Selar exige que o diario do dia ja tenha a secao "## Fechamento" escrita, refaz uma ultima vez a
secao gerada e grava `fechado: true` no frontmatter. Dali em diante a barreira de escrita recusa
qualquer edicao no arquivo e o diario automatico para de toca-lo. O que faltou entra no diario do
dia seguinte.
"""
import argparse
import io
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(AQUI, "..", "hooks")
# CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
RAIZ = os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))
sys.path.insert(0, HOOKS)
import _comum  # noqa: E402
import _config  # noqa: E402
import _diario  # noqa: E402

CODIGO = re.compile(r"\b([A-Z]{2,6}-\d{1,6})\b")
ITEM = re.compile(r"^\s*(?:[-*+•]|\d+[.)])\s+(.*\S)")
CERCA = re.compile(r"^\s*```")
PALAVRA = re.compile(r"[a-z0-9]{5,}")
GENERICAS = {"ajustar", "revisar", "conferir", "fazer", "terminar", "continuar", "seguir",
             "reuniao", "alinhamento", "projeto", "demanda", "dashboard", "relatorio"}


def sem_acento(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto or "")
                   if unicodedata.category(c) != "Mn").lower()


def _cabecalho(linha):
    """O texto de uma linha que e titulo de secao (markdown `#` ou `*Titulo*` do bloco de
    mensagem), ou None."""
    limpa = linha.strip()
    if limpa.startswith("#"):
        return limpa.lstrip("#").strip()
    m = re.match(r"^[^\w*]*\*([^*]+)\*\s*\S*$", limpa)
    if m and not ITEM.match(limpa):
        return m.group(1).strip()
    return None


def _itens(texto, alvo, so_markdown):
    itens, dentro, cerca = [], False, False
    for linha in (texto or "").splitlines():
        if CERCA.match(linha):
            cerca = not cerca
            continue
        if so_markdown and cerca:
            continue
        if so_markdown:
            limpa = linha.strip()
            titulo = limpa.lstrip("#").strip() if limpa.startswith("#") else None
        else:
            titulo = _cabecalho(linha)
        if titulo is not None:
            dentro = sem_acento(titulo).strip(" :") == alvo
            continue
        if dentro:
            m = ITEM.match(linha)
            if m:
                itens.append(m.group(1).strip())
    return itens


def itens_do_plano(texto, secao):
    """Os itens da secao do plano. Vale primeiro a secao markdown (`## Hoje`, gravada pela
    planejar-dia); sem ela, vale o titulo do bloco de mensagem da daily (`*Hoje*`)."""
    alvo = sem_acento(secao).strip()
    return _itens(texto, alvo, True) or _itens(texto, alvo, False)


def ler_plano(cfg, dia):
    fech = _config.secao(cfg, "fechamento")
    modelo = fech.get("plano_do_dia") or _config.PADRAO["fechamento"]["plano_do_dia"]
    rel = modelo.replace("{data}", dia)
    texto = _diario.ler(os.path.join(RAIZ, *rel.split("/")))
    return rel, itens_do_plano(texto, fech.get("secao_do_plano") or "Hoje"), bool(texto)


def evidencia(item, escritas, pedidos):
    """(estado, detalhe) de um item do plano contra o log do dia."""
    codigos = set(CODIGO.findall(item))
    if codigos:
        tocadas = sorted({e["demanda"] for e in escritas if e.get("demanda")
                          and any(("DEM_%s" % c) == e["demanda"] or e["demanda"].startswith("DEM_%s_" % c)
                                  for c in codigos)})
        if tocadas:
            n = sum(1 for e in escritas if e.get("demanda") in tocadas)
            return "com rastro", "%s, %d escrita(s)" % (", ".join(tocadas), n)
        citado = [p for p in pedidos if any(c in (p.get("trecho") or "") for c in codigos)]
        if citado:
            return "só conversa", "citado em %d pedido(s), sem arquivo" % len(citado)
        return "sem rastro", ""
    palavras = set(PALAVRA.findall(sem_acento(item))) - GENERICAS
    if not palavras:
        return "sem rastro", ""
    for e in escritas:
        alvo = sem_acento(e.get("arquivo", ""))
        if any(p in alvo for p in palavras):
            return "provável", "palavra do item no caminho %s" % e.get("arquivo")
    return "sem rastro", ""


def rascunho(dia):
    cfg = _config.carregar(RAIZ)
    data = datetime.strptime(dia, "%Y-%m-%d").strftime("%d-%m-%Y")
    proprio = "diario/%s.md" % dia
    barreira = _config.secao(cfg, "barreira")
    escritas = [l for l in _comum.ler_log(RAIZ, dia)
                if l.get("arquivo") and l["arquivo"] != proprio
                and not (l.get("repo") == "caderno" and _comum.fora_do_git_por_config(l["arquivo"], barreira))]
    pedidos = [l for l in _comum.ler_log(RAIZ, dia, _comum.arquivo_de_pedidos(dia))
               if l.get("evento") == "pedido"]
    rel_plano, itens, existe = ler_plano(cfg, dia)

    saida = ["# Rascunho do fechamento de %s" % data, ""]
    if not existe:
        saida += ["Sem plano registrado em `%s`. O fechamento conta o dia sem comparação." % rel_plano, ""]
    elif not itens:
        saida += ["O plano em `%s` não tem itens na seção esperada." % rel_plano, ""]

    cobertas = set()
    if itens:
        saida += ["## Plano contra o feito", "", "| Item do plano | Rastro | Evidência |",
                  "|---|---|---|"]
        for item in itens:
            estado, detalhe = evidencia(item, escritas, pedidos)
            for c in CODIGO.findall(item):
                cobertas |= {e["demanda"] for e in escritas if e.get("demanda", "").startswith("DEM_%s" % c)}
            saida.append("| %s | %s | %s |" % (item.replace("|", "/"), estado, detalhe or "nenhuma"))
        saida.append("")

    fora = {}
    for e in escritas:
        chave = e.get("demanda") or e.get("area") or "raiz"
        if chave in cobertas:
            continue
        fora.setdefault(chave, set()).add(e["arquivo"])
    if fora:
        saida += ["## Fora do plano", ""]
        for chave in sorted(fora):
            saida.append("- %s: %d arquivo(s)" % (chave, len(fora[chave])))
        saida.append("")

    horas = sorted(e.get("hora", "") for e in escritas if e.get("hora"))
    saida += ["## Números do dia", "",
              "- Pedidos: %d" % len(pedidos),
              "- Arquivos tocados: %d" % len({e["arquivo"] for e in escritas}),
              "- Faixa do log: %s" % ("%s a %s" % (horas[0], horas[-1]) if horas else "sem escrita")]
    entregas = sorted({e["demanda"] for e in escritas if e.get("demanda")
                       and e.get("entrega_declarada") and not e.get("retroativo")})
    if entregas:
        saida.append("- Entrega declarada hoje: %s" % ", ".join(entregas))
    saida.append("")
    caminho = _diario.caminho(RAIZ, dia)
    if os.path.isfile(caminho) and _comum.dia_fechado(caminho):
        saida.append("Atenção: o diário de %s já está fechado e não pode ser reescrito." % dia)
    return "\n".join(saida)


def selar(dia):
    caminho = _diario.caminho(RAIZ, dia)
    if not os.path.isfile(caminho):
        print("Não existe diario/%s.md. Escreva a seção ## Fechamento antes de selar." % dia)
        return 1
    if _comum.dia_fechado(caminho):
        print("diario/%s.md já estava fechado. Nada mudou." % dia)
        return 1
    texto = _diario.ler(caminho)
    if not re.search(r"(?m)^## Fechamento\b", _diario.narrativa(texto)):
        print("diario/%s.md ainda não tem a seção ## Fechamento. Escreva antes de selar." % dia)
        return 1

    # uma ultima passada do diario automatico, para o dia fechar com a secao completa
    if dia == datetime.now().strftime("%Y-%m-%d"):
        try:
            subprocess.run([sys.executable, "-B", os.path.join(HOOKS, "registrar_dia.py")],
                           input=b"{}", capture_output=True, timeout=30,
                           env=dict(os.environ, CLAUDE_PROJECT_DIR=RAIZ))
            texto = _diario.ler(caminho)
        except Exception:
            pass

    carimbo = "fechado: true\nfechado_em: %s" % datetime.now().strftime("%d-%m-%Y %H:%M")
    m = re.match(r"^﻿?---\s*\n(.*?)\n---\s*\n?", texto, re.S)
    if m:
        campos = [l for l in m.group(1).splitlines() if not re.match(r"^\s*fechad[oa](_em)?\s*:", l)]
        novo = "---\n" + "\n".join(campos + [carimbo]).strip("\n") + "\n---\n" + texto[m.end():]
    else:
        novo = "---\n" + carimbo + "\n---\n\n" + texto.lstrip()
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(novo)
    print("diario/%s.md fechado. Daqui em diante ele não é mais reescrito." % dia)
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Fechamento do dia.")
    p.add_argument("data", nargs="?", default=datetime.now().strftime("%Y-%m-%d"))
    p.add_argument("--selar", action="store_true")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        datetime.strptime(a.data, "%Y-%m-%d")
    except ValueError:
        print("Data no formato AAAA-MM-DD, por exemplo 2026-03-09.")
        return 2
    if a.selar:
        return selar(a.data)
    print(rascunho(a.data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
