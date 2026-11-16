#!/usr/bin/env python3
"""Contagem dos achados do curador de uma revisao para a outra. Usado pela skill revisar-sistema.

    python .claude/scripts/achados_curador.py registrar [AAAA-MM-DD] < parecer.md
    python .claude/scripts/achados_curador.py listar

`registrar` le da entrada padrao a tabela de achados que o curador devolveu, com as colunas
Achado, Onde e Classe (Gravidade e Correcao sao opcionais), e atualiza a contagem em
.claude/agent-memory/curador/achados-recorrentes.md. A identidade de um achado e a classe mais o
caminho, sem o numero da linha. Achado que volta na revisao seguinte soma uma vez; achado que nao
aparece saiu da lista porque foi corrigido, e o contador dele zera. Ao chegar em
revisao.repeticoes_para_decisao revisoes seguidas, o achado deixa de ser fila e vira proposta de
decisao em conhecimento/decisoes/: ou se corrige, ou a regra muda.

As classes sao poucas de proposito, e a tabela com classe fora da lista e recusada sem gravar nada:

- estrutura: arquivo ou pasta fora da gaveta, LEIA-ME faltando, ferramenta fora do manifesto ou sem trava;
- vinculo: wikilink ou caminho quebrado, nota orfa, nota fora do indice;
- nome: nome de arquivo ou pasta fora do padrao, data no formato errado;
- duplicidade: duas notas, skills ou registros dizendo a mesma coisa;
- desatualizado: registro incompleto ou velho, como fechamento sem data, espera sem quem, nota pendente esquecida.

So escreve o arquivo de contagem, que e memoria do curador e viaja com o git.
"""
import argparse
import io
import os
import re
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _config  # noqa: E402

CLASSES = ("estrutura", "vinculo", "nome", "duplicidade", "desatualizado")
ARQUIVO = ".claude/agent-memory/curador/achados-recorrentes.md"
CABECALHO = ["Classe", "Onde", "Achado", "Vezes seguidas", "Primeira", "Última"]


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def sem_acento(texto):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", texto or "")
                   if unicodedata.category(c) != "Mn").lower().strip()


def celulas(linha):
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def onde_sem_linha(onde):
    onde = onde.strip().strip("`").strip()
    return re.sub(r":\d+(?:-\d+)?$", "", onde)


def ler_parecer(texto):
    """[(classe, onde, achado)] da primeira tabela que tem as colunas Achado, Onde e Classe."""
    linhas = texto.splitlines()
    for i, linha in enumerate(linhas):
        if not linha.strip().startswith("|"):
            continue
        nomes = [sem_acento(c) for c in celulas(linha)]
        if not {"achado", "onde", "classe"} <= set(nomes):
            continue
        ia, io_, ic = nomes.index("achado"), nomes.index("onde"), nomes.index("classe")
        achados = []
        for corpo in linhas[i + 1:]:
            if not corpo.strip().startswith("|"):
                break
            if set(corpo.strip()) <= set("|-: "):
                continue
            c = celulas(corpo)
            if len(c) <= max(ia, io_, ic):
                continue
            achados.append((sem_acento(c[ic]), onde_sem_linha(c[io_]), c[ia].strip()))
        return achados
    return []


def ler_contagem(r):
    """{(classe, onde): {...}} do arquivo de contagem."""
    caminho = os.path.join(r, *ARQUIVO.split("/"))
    linhas = {}
    try:
        texto = io.open(caminho, encoding="utf-8").read()
    except OSError:
        return linhas
    for linha in texto.splitlines():
        if not linha.startswith("| ") or linha.startswith("| Classe"):
            continue
        c = celulas(linha)
        if len(c) < 6 or c[0] not in CLASSES:
            continue
        try:
            vezes = int(c[3])
        except ValueError:
            continue
        linhas[(c[0], onde_sem_linha(c[1]))] = {"achado": c[2], "vezes": vezes, "primeira": c[4], "ultima": c[5]}
    return linhas


def gravar_contagem(r, contagem):
    caminho = os.path.join(r, *ARQUIVO.split("/"))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    saida = ["# Achados recorrentes do curador", "",
             "Contagem de revisões seguidas de cada achado, mantida pelo `.claude/scripts/achados_curador.py` "
             "a cada `revisar-sistema`. Não editar à mão: achado corrigido sai sozinho na revisão seguinte.", "",
             "| " + " | ".join(CABECALHO) + " |", "|" + "---|" * len(CABECALHO)]
    for (classe, onde), d in sorted(contagem.items(), key=lambda kv: (-kv[1]["vezes"], kv[0])):
        # caminho sem crase: achado de caminho quebrado nao pode virar caminho quebrado aqui
        saida.append("| %s | %s | %s | %d | %s | %s |" % (
            classe, onde, d["achado"].replace("|", "/"), d["vezes"], d["primeira"], d["ultima"]))
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(saida) + "\n")


def limite(r):
    try:
        return int(_config.secao(_config.carregar(r), "revisao").get(
            "repeticoes_para_decisao", _config.PADRAO["revisao"]["repeticoes_para_decisao"]))
    except (TypeError, ValueError):
        return _config.PADRAO["revisao"]["repeticoes_para_decisao"]


def registrar(r, dia, texto):
    achados = ler_parecer(texto)
    fora = sorted({a[0] for a in achados if a[0] not in CLASSES})
    if fora:
        print("Classe fora da lista: %s. As classes são: %s. Nada foi gravado."
              % (", ".join(fora), ", ".join(CLASSES)))
        return 2
    antes = ler_contagem(r)
    depois, saiu = {}, []
    for classe, onde, achado in achados:
        k = (classe, onde)
        if k in depois:
            continue
        velho = antes.get(k)
        if velho and velho["ultima"] == dia:
            depois[k] = dict(velho, achado=achado)  # mesma revisao registrada de novo: nao soma
        elif velho:
            depois[k] = {"achado": achado, "vezes": velho["vezes"] + 1, "primeira": velho["primeira"], "ultima": dia}
        else:
            depois[k] = {"achado": achado, "vezes": 1, "primeira": dia, "ultima": dia}
    for k, velho in antes.items():
        if k not in depois:
            saiu.append((k, velho))
    gravar_contagem(r, depois)

    teto = limite(r)
    print("# Contagem dos achados em %s" % datetime.strptime(dia, "%Y-%m-%d").strftime("%d-%m-%Y"))
    print("")
    print("%d achado(s) nesta revisão, %d saíram desde a anterior." % (len(depois), len(saiu)))
    print("")
    if depois:
        print("| Classe | Onde | Achado | Vezes seguidas |")
        print("|---|---|---|---|")
        for (classe, onde), d in sorted(depois.items(), key=lambda kv: (-kv[1]["vezes"], kv[0])):
            print("| %s | `%s` | %s | %d |" % (classe, onde, d["achado"].replace("|", "/"), d["vezes"]))
        print("")
    decisao = [(k, d) for k, d in depois.items() if d["vezes"] >= teto]
    if decisao:
        print("## Viram decisão (%d revisões seguidas ou mais)" % teto)
        print("")
        for (classe, onde), d in sorted(decisao):
            print("- %s em `%s`: %s. Propor em conhecimento/decisoes/ corrigir agora ou mudar a regra."
                  % (classe, onde, d["achado"]))
        print("")
    if saiu:
        print("## Saíram (corrigidos desde a revisão anterior)")
        print("")
        for (classe, onde), d in sorted(saiu):
            print("- %s em `%s`" % (classe, onde))
    return 0


def main(argv=None):
    a = argparse.ArgumentParser(description="Contagem dos achados do curador.")
    a.add_argument("acao", choices=("registrar", "listar"))
    a.add_argument("data", nargs="?", default=datetime.now().strftime("%Y-%m-%d"))
    args = a.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    try:
        datetime.strptime(args.data, "%Y-%m-%d")
    except ValueError:
        print("Data no formato AAAA-MM-DD, por exemplo 2026-03-09.")
        return 2
    r = raiz()
    if args.acao == "listar":
        contagem = ler_contagem(r)
        if not contagem:
            print("Nenhum achado em contagem.")
        for (classe, onde), d in sorted(contagem.items(), key=lambda kv: -kv[1]["vezes"]):
            print("%d  %s  %s  %s" % (d["vezes"], classe, onde, d["achado"]))
        return 0
    return registrar(r, args.data, sys.stdin.read())


if __name__ == "__main__":
    sys.exit(main())
