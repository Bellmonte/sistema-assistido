#!/usr/bin/env python3
"""Motor de horas: o reporte do mes por demanda, sem integracao externa.

Modulo opcional `horas` (sistema/config.json, modulos.horas). Duas fontes, as duas locais:

1. o log automatico em local/.log/ (escrita de arquivo e pedido), que da o medido;
2. o apontamento manual em modulos.horas.apontamento, que soma ao medido o que a maquina nao
   ve: reuniao sem escrita, trabalho fora do computador, ligacao.

Como o medido sai do log: os eventos do dia entram numa linha do tempo unica. Dois eventos
seguidos com pausa de ate `intervalo_max_min` minutos sao o mesmo bloco, e a pausa conta para a
demanda do segundo evento, porque foi o trabalho que levou a ele. Todo bloco ganha
`minimo_por_bloco_min` minutos pela demanda do evento que o abre, que e o trabalho antes da
primeira escrita. Nada conta duas vezes. O medido e piso: ele nunca ve o que nao deixou rastro.

O apontamento e uma tabela markdown (data, demanda, horas, nota), que e registro e vai para o
git. Caminho terminado em .csv tambem e aceito (data;demanda;horas;nota, com ; ou , e cabecalho
opcional), e ai o arquivo fica fora do git, porque o .gitignore trata CSV como dado bruto. Data em DD-MM-AAAA ou
AAAA-MM-DD; horas em 1,5 ou 1.5 ou 1:30.

    python .claude/scripts/horas.py [AAAA-MM]            mostra o reporte do mes, so le
    python .claude/scripts/horas.py [AAAA-MM] --gravar   grava em modulos.horas.pasta/AAAA-MM.md

Com o modulo desligado, diz isso e sai 0 sem ler nada.
"""
import argparse
import calendar
import csv
import io
import os
import re
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _comum  # noqa: E402
import _config  # noqa: E402

MODULO = "horas"
SEM_DEMANDA = "sem demanda"
CODIGO = re.compile(r"^DEM_([^_]+)")


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def parametros(cfg):
    p = _config.modulo(cfg, MODULO)
    try:
        p["intervalo_max_min"] = max(1, int(p.get("intervalo_max_min", 30)))
        p["minimo_por_bloco_min"] = max(0, int(p.get("minimo_por_bloco_min", 15)))
    except (TypeError, ValueError):
        p["intervalo_max_min"], p["minimo_por_bloco_min"] = 30, 15
    p["apontamento"] = str(p.get("apontamento") or "gerencial/horas/apontamento.md").replace("\\", "/")
    p["pasta"] = str(p.get("pasta") or "gerencial/horas").replace("\\", "/").strip("/")
    return p


def codigo_da_demanda(valor):
    valor = (valor or "").strip()
    if not valor:
        return SEM_DEMANDA
    m = CODIGO.match(valor)
    return (m.group(1) if m else valor).upper()


def minutos(hora):
    try:
        h, m = hora.strip()[:5].split(":")
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return None


def eventos_do_dia(r, dia):
    """[(minuto do dia, codigo da demanda)] do log de escrita e do de pedidos."""
    saida = []
    for nome in (None, _comum.arquivo_de_pedidos(dia)):
        for linha in _comum.ler_log(r, dia, nome):
            m = minutos(linha.get("hora", ""))
            if m is not None:
                saida.append((m, codigo_da_demanda(linha.get("demanda", ""))))
    saida.sort()
    return saida


def medido_do_dia(eventos, intervalo, minimo):
    """{demanda: minutos} pela linha do tempo unica do dia."""
    conta = {}
    anterior = None
    for momento, demanda in eventos:
        if anterior is None or momento - anterior > intervalo:
            conta[demanda] = conta.get(demanda, 0) + minimo
        else:
            conta[demanda] = conta.get(demanda, 0) + (momento - anterior)
        anterior = momento
    return conta


def data_iso(texto):
    texto = texto.strip()
    for formato in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(texto, formato).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def horas_em_minutos(texto):
    texto = texto.strip().lower().replace("h", ":")
    if ":" in texto:
        h, _, m = texto.partition(":")
        try:
            return int(h or 0) * 60 + int(m or 0)
        except ValueError:
            return None
    try:
        return int(round(float(texto.replace(",", ".")) * 60))
    except ValueError:
        return None


def linhas_do_apontamento(caminho):
    if not os.path.isfile(caminho):
        return []
    with io.open(caminho, encoding="utf-8-sig") as fh:
        texto = fh.read()
    if caminho.lower().endswith(".md"):
        linhas = []
        for linha in texto.splitlines():
            if linha.strip().startswith("|"):
                celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
                if len(celulas) >= 3:
                    linhas.append(celulas)
        return linhas
    separador = ";" if texto.count(";") >= texto.count(",") else ","
    return [l for l in csv.reader(io.StringIO(texto), delimiter=separador) if l]


def apontado(r, p, mes):
    """({(dia, demanda): minutos}, [linhas recusadas]) do apontamento manual no mes."""
    conta, recusadas = {}, []
    caminho = os.path.join(r, *p["apontamento"].split("/"))
    for n, celulas in enumerate(linhas_do_apontamento(caminho), 1):
        celulas = [c.strip() for c in celulas]
        dia = data_iso(celulas[0]) if celulas else None
        if dia is None:
            if n > 1 and not set(celulas[0]) <= set("-: "):
                recusadas.append(n)
            continue  # cabecalho, separador de tabela ou linha sem data
        if not dia.startswith(mes):
            continue
        quanto = horas_em_minutos(celulas[2]) if len(celulas) > 2 else None
        if quanto is None:
            recusadas.append(n)
            continue
        chave = (dia, codigo_da_demanda(celulas[1]) if len(celulas) > 1 else SEM_DEMANDA)
        conta[chave] = conta.get(chave, 0) + quanto
    return conta, recusadas


def dito(mins):
    return "%dh%02d" % (mins // 60, mins % 60)


def calcular(r, cfg, mes):
    p = parametros(cfg)
    ano, numero = (int(x) for x in mes.split("-"))
    medido = {}
    for d in range(1, calendar.monthrange(ano, numero)[1] + 1):
        dia = "%s-%02d" % (mes, d)
        for demanda, mins in medido_do_dia(eventos_do_dia(r, dia), p["intervalo_max_min"],
                                           p["minimo_por_bloco_min"]).items():
            medido[(dia, demanda)] = medido.get((dia, demanda), 0) + mins
    manual, recusadas = apontado(r, p, mes)
    return p, medido, manual, recusadas


def montar(r, cfg, mes):
    p, medido, manual, recusadas = calcular(r, cfg, mes)
    ano, numero = mes.split("-")
    linhas = ["---", "tipo: horas", "mes: %s" % mes, "---", "", "# Horas de %s-%s" % (numero, ano), ""]
    linhas.append("Medido pelo log local de escrita e de pedidos, em blocos com pausa de até %d minutos e %d "
                  "minutos pelo começo de cada bloco. Apontado é o lançado à mão em `%s`. O medido é piso: "
                  "o que não deixou rastro na máquina só entra pelo apontamento."
                  % (p["intervalo_max_min"], p["minimo_por_bloco_min"], p["apontamento"]))
    linhas.append("")
    chaves = set(medido) | set(manual)
    if not chaves:
        linhas += ["Nenhum registro no mês.", ""]
        return "\n".join(linhas)
    demandas = sorted({d for _, d in chaves}, key=lambda d: (d == SEM_DEMANDA, d))
    linhas += ["## Por demanda", "", "| Demanda | Medido | Apontado | Total | Dias |", "|---|---|---|---|---|"]
    tot_m = tot_a = 0
    for demanda in demandas:
        m = sum(v for (dia, d), v in medido.items() if d == demanda)
        a = sum(v for (dia, d), v in manual.items() if d == demanda)
        dias = len({dia for (dia, d) in chaves if d == demanda})
        tot_m, tot_a = tot_m + m, tot_a + a
        linhas.append("| %s | %s | %s | %s | %d |" % (demanda, dito(m), dito(a), dito(m + a), dias))
    linhas.append("| **Total** | %s | %s | %s | %d |" % (dito(tot_m), dito(tot_a), dito(tot_m + tot_a),
                                                         len({dia for dia, _ in chaves})))
    linhas += ["", "## Por dia", "", "| Dia | Medido | Apontado | Total |", "|---|---|---|---|"]
    for dia in sorted({dia for dia, _ in chaves}):
        m = sum(v for (x, _), v in medido.items() if x == dia)
        a = sum(v for (x, _), v in manual.items() if x == dia)
        linhas.append("| %s | %s | %s | %s |" % (datetime.strptime(dia, "%Y-%m-%d").strftime("%d-%m-%Y"),
                                                 dito(m), dito(a), dito(m + a)))
    if recusadas:
        linhas += ["", "Linha(s) do apontamento que não foram entendidas e ficaram de fora: %s."
                   % ", ".join(str(n) for n in recusadas)]
    return "\n".join(linhas) + "\n"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Reporte de horas do mês, pelo log local e pelo apontamento.")
    a.add_argument("mes", nargs="?", default=datetime.now().strftime("%Y-%m"))
    a.add_argument("--gravar", action="store_true")
    args = a.parse_args(argv)
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", args.mes):
        print("Mês no formato AAAA-MM, por exemplo 2026-03.")
        return 2
    r = raiz()
    cfg = _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        print("O módulo horas está desligado (modulos.horas.ligado em sistema/config.json). Nada foi lido.")
        return 0
    texto = montar(r, cfg, args.mes)
    print(texto)
    if args.gravar:
        p = parametros(cfg)
        rel = "%s/%s.md" % (p["pasta"], args.mes)
        caminho = os.path.join(r, *rel.split("/"))
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(texto)
        print("Gravado em %s." % rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
