#!/usr/bin/env python3
"""Hook Stop: o diario do dia se escreve sozinho, a partir do log bruto.

Toda vez que uma resposta termina, refaz a secao "Registro automatico" de diario/AAAA-MM-DD.md:
quantos pedidos, das tantas as tantas, e o que foi tocado, agrupado por demanda ou por area, com a
faixa de horario de cada grupo e as entregas declaradas no dia. Nao precisa de ninguem lembrar,
e sobrevive a sessao que morre no meio, porque a proxima resposta refaz tudo do log.

A secao mora entre dois marcadores de comentario (ver _diario.py) e e a unica parte do arquivo
que o hook toca. O que estiver fora dela e da pessoa e fica como esta: o hook nunca apaga nem
reescreve narrativa. A narrativa continua sendo cobrada pelo cobrar_diario.py, porque lista de
arquivo conta o que foi tocado, e so quem trabalhou conta o que foi decidido.

Dia fechado (`fechado: true` no frontmatter) nao e mais tocado. registro.diario_automatico em
false desliga. O conteudo passa pela mascara de segredo e de dado pessoal antes de gravar, porque
o diario e versionado.
"""
import io
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _comum  # noqa: E402
import _config  # noqa: E402
import _dados_pessoais  # noqa: E402
import _diario  # noqa: E402


def grupo_de(linha):
    if linha.get("demanda"):
        return linha["demanda"]
    if linha.get("repo") == "dashboards":
        return "repositório de código" + (" · " + linha["objeto"] if linha.get("objeto") else "")
    return linha.get("area") or "raiz"


def nome_curto(linha):
    arq = linha.get("arquivo") or ""
    demanda = linha.get("demanda")
    if demanda and "/%s/" % demanda in "/" + arq:
        return arq.split(demanda + "/", 1)[1]
    area = linha.get("area")
    if area and arq.startswith(area + "/"):
        return arq[len(area) + 1:]
    return arq


def montar(dia, escritas, pedidos, teto):
    data = datetime.strptime(dia, "%Y-%m-%d").strftime("%d-%m-%Y")
    partes = [_diario.TITULO, "",
              "Escrita sozinha a partir do log bruto em `local/.log/`, e refeita a cada resposta. "
              "O que estiver fora desta seção é seu e nunca é tocado. Dia %s." % data, ""]

    if pedidos:
        horas = sorted(p.get("hora", "") for p in pedidos if p.get("hora"))
        faixa = (" das %s às %s" % (horas[0], horas[-1])) if horas else ""
        partes.append("- Pedidos: %d%s." % (len(pedidos), faixa))
    horas = sorted(e.get("hora", "") for e in escritas if e.get("hora"))
    unicos = {e.get("arquivo") for e in escritas}
    partes.append("- Arquivos tocados: %d%s." % (
        len(unicos), (" das %s às %s" % (horas[0], horas[-1])) if horas else ""))

    entregas = sorted({e["demanda"] for e in escritas
                       if e.get("demanda") and e.get("entrega_declarada") and not e.get("retroativo")})
    if entregas:
        partes.append("- Entrega declarada hoje: %s." % ", ".join(entregas))
    retro = sorted({e["demanda"] for e in escritas if e.get("demanda") and e.get("retroativo")})
    if retro:
        partes.append("- Fechamento versionado hoje de trabalho entregue antes: %s." % ", ".join(retro))
    partes.append("")

    grupos = {}
    for e in escritas:
        g = grupos.setdefault(grupo_de(e), {"horas": [], "arquivos": []})
        if e.get("hora"):
            g["horas"].append(e["hora"])
        curto = nome_curto(e)
        if curto not in g["arquivos"]:
            g["arquivos"].append(curto)
    for nome in sorted(grupos):
        g = grupos[nome]
        faixa = ""
        if g["horas"]:
            ini, fim = min(g["horas"]), max(g["horas"])
            faixa = " (%s)" % ini if ini == fim else " (%s a %s)" % (ini, fim)
        arquivos = ["`%s`" % a for a in g["arquivos"][:teto]]
        if len(g["arquivos"]) > teto:
            arquivos.append("e mais %d" % (len(g["arquivos"]) - teto))
        partes.append("- **%s**%s: %s" % (nome, faixa, ", ".join(arquivos)))
    return "\n".join(partes).rstrip() + "\n"


def main():
    entrada = _comum.ler_entrada()
    raiz = _comum.raiz_do_projeto(entrada)
    cfg = _config.carregar(raiz)
    registro = cfg.get("registro") or {}
    if not registro.get("diario_automatico", True):
        return 0
    try:
        teto = max(1, int(registro.get("diario_teto_arquivos", 12)))
    except (TypeError, ValueError):
        teto = 12

    dia = datetime.now().strftime("%Y-%m-%d")
    caminho = _diario.caminho(raiz, dia)
    if os.path.isfile(caminho) and _comum.dia_fechado(caminho):
        return 0

    proprio = "diario/%s.md" % dia
    barreira = _config.secao(cfg, "barreira")
    # o que mora fora do git (local/, espelho/) nao e citado no diario, que e versionado: ate o
    # nome de um arquivo bruto pode dizer mais do que devia
    escritas = [l for l in _comum.ler_log(raiz, dia)
                if l.get("arquivo") and l.get("arquivo") != proprio
                and not (l.get("repo") == "caderno"
                         and _comum.fora_do_git_por_config(l["arquivo"], barreira))]
    if not escritas:
        return 0
    pedidos = [l for l in _comum.ler_log(raiz, dia, _comum.arquivo_de_pedidos(dia))
               if l.get("evento") == "pedido"]

    bloco = montar(dia, escritas, pedidos, teto)
    bloco, _ = _comum.mascarar_segredos(bloco)
    pessoais = barreira.get("dados_pessoais")
    bloco, _ = _dados_pessoais.mascarar(bloco, _dados_pessoais.regras(pessoais))

    atual = _diario.ler(caminho) if os.path.isfile(caminho) else ""
    novo = _diario.aplicar_bloco(atual, bloco)
    if novo == atual:
        return 0
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(novo)
    return 0


if __name__ == "__main__":
    _comum.executar(main)
