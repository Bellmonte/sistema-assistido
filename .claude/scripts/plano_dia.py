#!/usr/bin/env python3
"""Insumos do plano do dia e o contador do que escorregou. So le.

Usado pela skill planejar-dia antes de propor as prioridades, e pelo briefing.py:

    python .claude/scripts/plano_dia.py [AAAA-MM-DD]

O plano do dia mora em fechamento.plano_do_dia (por padrao gerencial/dia/{data}.md), na secao
fechamento.secao_do_plano, e e o mesmo arquivo que a fechar-dia compara com o log. Este script le
os planos dos dias anteriores, ate ritmo.janela_escorregou_dias para tras, e conta quantas vezes
seguidas cada prioridade apareceu. Prioridade que reaparece dia apos dia e o que escorregou, e a
partir de ritmo.escorregou_vira_pergunta vezes ela deixa de ser so repetida e vira pergunta:
corta, quebra menor ou muda de dono.

A identidade de uma prioridade e o codigo da demanda, quando ela cita um (TSK-1042); sem codigo,
e o trecho em negrito do item, ou o comeco dele ate o primeiro ponto, sem acento e sem pontuacao.
Prioridade cuja demanda ja tem fechamento nao conta como escorregada.
"""
import argparse
import os
import re
import sys
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(AQUI, "..", "hooks")
sys.path.insert(0, HOOKS)
sys.path.insert(0, AQUI)
import _config  # noqa: E402
import _diario  # noqa: E402
import fechar_dia  # noqa: E402


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def parametros(cfg):
    ritmo = _config.secao(cfg, "ritmo")
    padrao = _config.PADRAO["ritmo"]

    def inteiro(chave):
        try:
            return int(ritmo.get(chave, padrao[chave]))
        except (TypeError, ValueError):
            return padrao[chave]
    return {
        "prioridades_max": inteiro("prioridades_max"),
        "janela": inteiro("janela_escorregou_dias"),
        "pergunta": inteiro("escorregou_vira_pergunta"),
        "grade_semanal": bool(ritmo.get("grade_semanal", padrao["grade_semanal"])),
    }


def chave(item):
    codigos = fechar_dia.CODIGO.findall(item)
    if codigos:
        return codigos[0]
    m = re.search(r"\*\*(.+?)\*\*", item)
    base = m.group(1) if m else re.split(r"[.:;](?:\s|$)", item, 1)[0]
    base = re.sub(r"\([^)]*\)", " ", base)
    return " ".join(re.findall(r"[a-z0-9]+", fechar_dia.sem_acento(base)))


def caminho_do_plano(cfg, dia):
    fech = _config.secao(cfg, "fechamento")
    modelo = fech.get("plano_do_dia") or _config.PADRAO["fechamento"]["plano_do_dia"]
    return modelo.replace("{data}", dia)


def itens_do_dia(r, cfg, dia):
    """(rel, itens, existe) do plano gravado para o dia."""
    rel = caminho_do_plano(cfg, dia)
    texto = _diario.ler(os.path.join(r, *rel.split("/")))
    secao = _config.secao(cfg, "fechamento").get("secao_do_plano") or "Hoje"
    return rel, fechar_dia.itens_do_plano(texto, secao), bool(texto)


def planos_anteriores(r, cfg, dia, janela):
    """[(data, itens)] dos dias antes de `dia` que tem plano com itens, do mais recente para tras."""
    base = datetime.strptime(dia, "%Y-%m-%d")
    saida = []
    for recuo in range(1, janela + 1):
        d = (base - timedelta(days=recuo)).strftime("%Y-%m-%d")
        _, itens, existe = itens_do_dia(r, cfg, d)
        if existe and itens:
            saida.append((d, itens))
    return saida


def demanda_fechada(r, codigo):
    alvo = re.compile(r"^DEM_%s($|[_.-])" % re.escape(codigo), re.I)
    base = os.path.join(r, "demandas")
    for atual, pastas, arquivos in os.walk(base):
        pastas[:] = [p for p in pastas if not p.startswith(".")]
        if alvo.match(os.path.basename(atual)):
            return "fechamento.md" in arquivos or "documentacao.md" in arquivos
    return False


def seguidas(k, anteriores):
    """Quantos planos seguidos, do mais recente para tras, trazem a prioridade."""
    n = 0
    for _, itens in anteriores:
        if k in {chave(i) for i in itens}:
            n += 1
        else:
            break
    return n


def contar(r, cfg, dia):
    """O que a planejar-dia e o briefing precisam: o ultimo plano com o contador de cada item, e o
    plano de hoje, se ja existe, com o contador contando hoje."""
    p = parametros(cfg)
    anteriores = planos_anteriores(r, cfg, dia, p["janela"])
    ultimo = None
    if anteriores:
        data_ultimo, itens = anteriores[0]
        linhas = []
        for item in itens:
            k = chave(item)
            fechada = bool(fechar_dia.CODIGO.match(k)) and demanda_fechada(r, k)
            linhas.append({"item": item, "chave": k, "vezes": seguidas(k, anteriores),
                           "fechada": fechada})
        ultimo = {"data": data_ultimo, "itens": linhas}
    rel, itens_hoje, existe = itens_do_dia(r, cfg, dia)
    hoje = [{"item": i, "chave": chave(i), "vezes": 1 + seguidas(chave(i), anteriores)}
            for i in itens_hoje]
    return {"parametros": p, "ultimo": ultimo, "hoje": hoje, "plano_de_hoje": rel,
            "hoje_existe": existe and bool(itens_hoje)}


def escorregados(r, cfg, dia):
    """[(item, vezes)] do que esta escorregando: no plano de hoje com duas vezes ou mais, ou, sem
    plano de hoje, o que ficou aberto no ultimo plano e ja vinha repetido."""
    c = contar(r, cfg, dia)
    if c["hoje_existe"]:
        return [(x["item"], x["vezes"]) for x in c["hoje"] if x["vezes"] >= 2]
    if c["ultimo"]:
        return [(x["item"], x["vezes"]) for x in c["ultimo"]["itens"] if x["vezes"] >= 2 and not x["fechada"]]
    return []


def linha_da_grade(r, dia):
    """A linha do dia na grade da semana (planejar-semana), quando ela existe."""
    d = datetime.strptime(dia, "%Y-%m-%d")
    rel = "gerencial/semana/%s/plano-semana.md" % d.strftime("%G-W%V")
    texto = _diario.ler(os.path.join(r, *rel.split("/")))
    marca = d.strftime("%d/%m")
    for linha in texto.splitlines():
        if linha.startswith("|") and marca in linha:
            return rel, " ".join(linha.strip("| ").split())
    return rel, ""


def vezes_dito(n):
    return "%dª vez seguida" % n


def relatorio(r, dia):
    cfg = _config.carregar(r)
    c = contar(r, cfg, dia)
    p = c["parametros"]
    data = datetime.strptime(dia, "%Y-%m-%d").strftime("%d-%m-%Y")
    saida = ["# Insumos do plano de %s" % data, "",
             "Até %d prioridades. O plano é gravado em `%s`, na seção que a fechar-dia lê."
             % (p["prioridades_max"], c["plano_de_hoje"]), ""]

    if c["ultimo"]:
        saida += ["## Último plano (%s)" % datetime.strptime(c["ultimo"]["data"], "%Y-%m-%d").strftime("%d-%m-%Y"),
                  "", "| Prioridade | No plano | Se voltar hoje |", "|---|---|---|"]
        for x in c["ultimo"]["itens"]:
            if x["fechada"]:
                situacao = "demanda fechada, não volta"
            elif x["vezes"] + 1 >= p["pergunta"]:
                situacao = "%s: vira pergunta (corta, quebra menor ou muda de dono)" % vezes_dito(x["vezes"] + 1)
            else:
                situacao = vezes_dito(x["vezes"] + 1)
            saida.append("| %s | %s | %s |" % (x["item"].replace("|", "/"), vezes_dito(x["vezes"]), situacao))
        saida.append("")
    else:
        saida += ["Sem plano anterior nos últimos %d dias: nada para contar como escorregado." % p["janela"], ""]

    if c["hoje_existe"]:
        saida += ["## Plano de hoje, já gravado", "", "| Prioridade | Contador |", "|---|---|"]
        for x in c["hoje"]:
            marca = vezes_dito(x["vezes"])
            if x["vezes"] >= p["pergunta"]:
                marca += ", vira pergunta"
            elif x["vezes"] >= 2:
                marca += ", escorregou"
            saida.append("| %s | %s |" % (x["item"].replace("|", "/"), marca))
        if len(c["hoje"]) > p["prioridades_max"]:
            saida.append("")
            saida.append("O plano de hoje tem %d prioridades, acima do teto de %d."
                         % (len(c["hoje"]), p["prioridades_max"]))
        saida.append("")

    if p["grade_semanal"]:
        rel, linha = linha_da_grade(r, dia)
        saida += ["## Grade da semana", "",
                  ("Para hoje, a grade em `%s` traz: %s" % (rel, linha)) if linha
                  else "A grade semanal está ligada, mas não há linha para hoje em `%s`." % rel, ""]
    return "\n".join(saida)


def main(argv=None):
    a = argparse.ArgumentParser(description="Insumos do plano do dia.")
    a.add_argument("data", nargs="?", default=datetime.now().strftime("%Y-%m-%d"))
    args = a.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        datetime.strptime(args.data, "%Y-%m-%d")
    except ValueError:
        print("Data no formato AAAA-MM-DD, por exemplo 2026-03-09.")
        return 2
    print(relatorio(raiz(), args.data))
    return 0


if __name__ == "__main__":
    sys.exit(main())
