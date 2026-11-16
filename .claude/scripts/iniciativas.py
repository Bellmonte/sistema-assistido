#!/usr/bin/env python3
"""Iniciativas com limite de WIP: o indice IDEIAS.md e a pagina de quem foi idealizado.

Modulo opcional `iniciativas` (sistema/config.json, modulos.iniciativas). Iniciativa e o trabalho
que nasce de dentro (uma melhoria, uma ferramenta, um projeto paralelo), e nao de um chamado. O
funil e curto:

    ideia  ->  idealizada  ->  ativa  ->  concluida | pausada | arquivada

A ideia e uma linha no indice (modulos.iniciativas.indice, IDEIAS.md por padrao) e nao ganha
pasta nem pagina. A pagina propria nasce so na idealizacao, em modulos.iniciativas.pasta_paginas,
com problema, resultado esperado e definicao de pronto. Ativa ocupa vaga, e o limite e
modulos.iniciativas.limite_wip. Pedido para abrir sem vaga deixa a iniciativa no indice como
estava (ou cria a linha de ideia) e diz isso, com as ativas que ocupam a vaga.

O desfecho `pausada`, com motivo e condicao de volta, e o veredito do `qa` exigido para
`concluida` sao do modulo `fechamento_iniciativa`, que depende deste.

    python .claude/scripts/iniciativas.py                         lista e mostra a vaga
    python .claude/scripts/iniciativas.py ideia <slug> --titulo "..." [--passo "..."]
    python .claude/scripts/iniciativas.py idealizar <slug> [--titulo "..."]
    python .claude/scripts/iniciativas.py abrir <slug>            tambem retoma uma pausada
    python .claude/scripts/iniciativas.py fechar <slug> --desfecho concluida|pausada|arquivada
                                          [--motivo "..."] [--volta "..."]

Saida: 0 feito, 2 pedido recusado (o motivo vai na tela), 3 sem vaga no WIP, 4 falta idealizar.
Com o modulo desligado, diz isso e sai 0 sem criar nem ler arquivo.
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

MODULO = "iniciativas"
STATUS = ("ideia", "idealizada", "ativa", "pausada", "concluida", "arquivada")
FECHADOS = ("concluida", "arquivada")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
CABECALHO = ("| Iniciativa | Título | Status | Desde | Próximo passo | Página |",
             "|---|---|---|---|---|---|")
TOPO = ("# Ideias e iniciativas\n\n"
        "Uma linha por iniciativa, mantida pelo `.claude/scripts/iniciativas.py` (módulo iniciativas). "
        "A ideia fica só aqui; a página própria nasce quando ela é idealizada. Pode editar a mão, "
        "desde que a tabela continue com as mesmas colunas.\n\n")


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def hoje():
    """Data em texto, no formato da casa (DD-MM-AAAA)."""
    return datetime.now().strftime("%d-%m-%Y")


def parametros(cfg):
    p = _config.modulo(cfg, MODULO)
    try:
        p["limite_wip"] = max(1, int(p.get("limite_wip", 2)))
    except (TypeError, ValueError):
        p["limite_wip"] = 2
    p["indice"] = str(p.get("indice") or "IDEIAS.md").replace("\\", "/")
    p["pasta_paginas"] = str(p.get("pasta_paginas") or "gerencial/iniciativas").replace("\\", "/").strip("/")
    return p


def celula(texto):
    return str(texto or "").replace("|", "/").replace("\n", " ").strip() or "-"


# --- o indice -------------------------------------------------------------------------------

def ler_indice(caminho):
    """(texto antes da tabela, [linhas como dict], texto depois da tabela)."""
    if not os.path.isfile(caminho):
        return TOPO, [], ""
    with io.open(caminho, encoding="utf-8") as fh:
        linhas = fh.read().splitlines()
    antes, itens, depois, estado = [], [], [], "antes"
    for linha in linhas:
        e_tabela = linha.strip().startswith("|")
        if estado == "antes" and e_tabela:
            estado = "tabela"
        elif estado == "tabela" and not e_tabela:
            estado = "depois"
        if estado == "antes":
            antes.append(linha)
        elif estado == "depois":
            depois.append(linha)
        else:
            celulas = [c.strip() for c in linha.strip().strip("|").split("|")]
            if len(celulas) < 6 or celulas[0].lower() == "iniciativa" or set(celulas[0]) <= set("-: "):
                continue
            itens.append({"slug": celulas[0], "titulo": celulas[1], "status": celulas[2].lower(),
                          "desde": celulas[3], "passo": celulas[4], "pagina": celulas[5]})
    texto_antes = "\n".join(antes).rstrip() + "\n\n" if antes else TOPO
    return texto_antes, itens, ("\n" + "\n".join(depois).strip() + "\n") if any(d.strip() for d in depois) else ""


def gravar_indice(caminho, antes, itens, depois):
    os.makedirs(os.path.dirname(caminho) or ".", exist_ok=True)
    corpo = list(CABECALHO)
    for i in itens:
        corpo.append("| %s | %s | %s | %s | %s | %s |" % (
            i["slug"], celula(i["titulo"]), i["status"], celula(i["desde"]), celula(i["passo"]),
            celula(i["pagina"])))
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(antes + "\n".join(corpo) + "\n" + depois)


def achar(itens, slug):
    for i in itens:
        if i["slug"] == slug:
            return i
    return None


def ativas(itens):
    return [i for i in itens if i["status"] == "ativa"]


# --- a pagina -------------------------------------------------------------------------------

def caminho_pagina(r, p, slug):
    return os.path.join(r, *p["pasta_paginas"].split("/"), slug + ".md")


def nova_pagina(slug, titulo, indice):
    nome_indice = os.path.splitext(os.path.basename(indice))[0]
    return ("---\ntipo: iniciativa\nslug: %s\nstatus: idealizada\nidealizada: %s\n---\n\n# %s\n\n"
            "Índice: [[%s]]\n\n"
            "## Problema\n\nQual dor isto resolve, para quem, e o que acontece se nada for feito. "
            "O que não se sabe ainda fica escrito como não sabido.\n\n"
            "## Resultado esperado\n\nO que existe no fim que não existe hoje.\n\n"
            "## Definição de pronto\n\n- [ ] critério verificável, um por linha\n\n"
            "## Fora de escopo\n\n- o que esta versão não faz\n\n"
            "## Registro\n\n- %s idealizada\n" % (slug, datetime.now().strftime("%Y-%m-%d"), titulo,
                                                     nome_indice, hoje()))


def ler(caminho):
    try:
        with io.open(caminho, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return ""


def gravar(caminho, texto):
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)


def marcar_pagina(caminho, status, registro, secao=None):
    texto = ler(caminho)
    if not texto:
        return
    texto = re.sub(r"(?m)^status: .*$", "status: %s" % status, texto, count=1)
    if secao:
        texto = texto.rstrip() + "\n\n" + secao.rstrip() + "\n"
    if "## Registro" in texto:
        partes = texto.split("## Registro", 1)
        resto = partes[1]
        prox = re.search(r"(?m)^## ", resto)
        if prox:
            texto = partes[0] + "## Registro" + resto[:prox.start()].rstrip() + "\n- %s %s\n\n" % (
                hoje(), registro) + resto[prox.start():]
        else:
            texto = texto.rstrip() + "\n- %s %s\n" % (hoje(), registro)
    gravar(caminho, texto)


def veredito_do_qa(texto):
    """A frase do veredito na secao `## Veredito do qa`, ou ''."""
    m = re.search(r"(?ims)^## Veredito do qa\s*$(.*?)(?=^## |\Z)", texto)
    if not m:
        return ""
    for linha in m.group(1).splitlines():
        limpa = linha.strip().lstrip("-*> ").lower()
        if limpa.startswith(("passa com ressalva", "passa", "não passa", "nao passa")):
            return limpa
    return ""


# --- os comandos ----------------------------------------------------------------------------

def vaga(itens, p):
    return len(ativas(itens)) < p["limite_wip"]


def dizer_vaga(itens, p):
    nomes = ", ".join(i["slug"] for i in ativas(itens)) or "nenhuma"
    return "%d de %d ativa(s): %s" % (len(ativas(itens)), p["limite_wip"], nomes)


def cmd_listar(r, p, cfg):
    _, itens, _ = ler_indice(os.path.join(r, *p["indice"].split("/")))
    print("WIP: %s.%s" % (dizer_vaga(itens, p), "" if vaga(itens, p) else " Sem vaga."))
    for status in STATUS:
        grupo = [i["slug"] for i in itens if i["status"] == status]
        if grupo:
            print("- %s (%d): %s" % (status, len(grupo), ", ".join(grupo)))
    return 0


def cmd_ideia(r, p, cfg, a):
    caminho = os.path.join(r, *p["indice"].split("/"))
    antes, itens, depois = ler_indice(caminho)
    existente = achar(itens, a.slug)
    if existente:
        print("%s já está no %s, como %s. Nada foi duplicado." % (a.slug, p["indice"], existente["status"]))
        return 0
    itens.append({"slug": a.slug, "titulo": a.titulo or a.slug, "status": "ideia", "desde": hoje(),
                  "passo": a.passo or "idealizar quando houver tempo", "pagina": "-"})
    gravar_indice(caminho, antes, itens, depois)
    print("Ideia %s registrada no %s, sem página e sem pasta." % (a.slug, p["indice"]))
    return 0


def cmd_idealizar(r, p, cfg, a):
    caminho = os.path.join(r, *p["indice"].split("/"))
    antes, itens, depois = ler_indice(caminho)
    item = achar(itens, a.slug)
    if item is None:
        item = {"slug": a.slug, "titulo": a.titulo or a.slug, "status": "ideia", "desde": hoje(),
                "passo": "-", "pagina": "-"}
        itens.append(item)
    if item["status"] != "ideia":
        print("%s está como %s, e só ideia é idealizada." % (a.slug, item["status"]))
        return 2
    pagina = caminho_pagina(r, p, a.slug)
    if not os.path.isfile(pagina):
        gravar(pagina, nova_pagina(a.slug, a.titulo or item["titulo"], p["indice"]))
    item.update(status="idealizada", desde=hoje(), passo="preencher a definição de pronto e abrir quando houver vaga",
                pagina="[[%s]]" % a.slug)
    if a.titulo:
        item["titulo"] = a.titulo
    gravar_indice(caminho, antes, itens, depois)
    print("%s idealizada. Página em %s/%s.md, para preencher problema, resultado e definição de pronto."
          % (a.slug, p["pasta_paginas"], a.slug))
    return 0


def cmd_abrir(r, p, cfg, a):
    caminho = os.path.join(r, *p["indice"].split("/"))
    antes, itens, depois = ler_indice(caminho)
    item = achar(itens, a.slug)
    if item and item["status"] == "ativa":
        print("%s já está ativa. %s." % (a.slug, dizer_vaga(itens, p)))
        return 0
    if item and item["status"] in FECHADOS:
        print("%s foi fechada como %s. Para voltar a ela, registre uma ideia nova com o que mudou."
              % (a.slug, item["status"]))
        return 2
    if not vaga(itens, p):
        if item is None:
            itens.append({"slug": a.slug, "titulo": a.titulo or a.slug, "status": "ideia", "desde": hoje(),
                          "passo": "abrir quando houver vaga no WIP", "pagina": "-"})
            gravar_indice(caminho, antes, itens, depois)
            ficou = "entrou como ideia"
        else:
            ficou = "continua como %s" % item["status"]
        print("Sem vaga no WIP (%s). %s %s no %s. Para abrir, feche ou pause uma das ativas."
              % (dizer_vaga(itens, p), a.slug, ficou, p["indice"]))
        return 3
    if item is None or item["status"] == "ideia":
        if item is None:
            itens.append({"slug": a.slug, "titulo": a.titulo or a.slug, "status": "ideia", "desde": hoje(),
                          "passo": "idealizar antes de abrir", "pagina": "-"})
            gravar_indice(caminho, antes, itens, depois)
        print("Há vaga, mas %s ainda é ideia. Idealize antes de abrir: sem definição de pronto não há "
              "como fechar depois." % a.slug)
        return 4
    retomada = item["status"] == "pausada"
    item.update(status="ativa", desde=hoje(), passo=a.passo or "-")
    gravar_indice(caminho, antes, itens, depois)
    marcar_pagina(caminho_pagina(r, p, a.slug), "ativa", "retomada" if retomada else "aberta")
    print("%s %s. WIP agora: %s." % (a.slug, "retomada" if retomada else "aberta", dizer_vaga(itens, p)))
    return 0


def cmd_fechar(r, p, cfg, a):
    fechamento = _config.modulo(cfg, "fechamento_iniciativa")
    caminho = os.path.join(r, *p["indice"].split("/"))
    antes, itens, depois = ler_indice(caminho)
    item = achar(itens, a.slug)
    if item is None:
        print("%s não está no %s." % (a.slug, p["indice"]))
        return 2
    if item["status"] in FECHADOS:
        print("%s já foi fechada como %s." % (a.slug, item["status"]))
        return 2
    pagina = caminho_pagina(r, p, a.slug)
    texto = ler(pagina)
    veredito = ""
    if a.desfecho == "pausada":
        if not fechamento["ligado"]:
            print("O desfecho pausada é do módulo fechamento_iniciativa, desligado em sistema/config.json. "
                  "Ligue o módulo, ou feche como concluida ou arquivada.")
            return 2
        if not (a.motivo and a.volta):
            print("Pausa precisa de motivo (--motivo) e de condição de volta (--volta). Sem elas, a pausa "
                  "vira abandono silencioso.")
            return 2
    if a.desfecho == "arquivada" and not a.motivo:
        print("Arquivar precisa de motivo (--motivo), para a decisão ficar registrada.")
        return 2
    if a.desfecho == "concluida" and fechamento["ligado"]:
        veredito = veredito_do_qa(texto)
        if fechamento.get("exigir_veredito_qa", True) and not veredito.startswith("passa"):
            print("Falta o veredito do qa. Peça ao agente qa o veredito contra a definição de pronto e "
                  "grave na página, na seção `## Veredito do qa`, começando por passa, passa com ressalva "
                  "ou não passa. Concluída só com passa ou passa com ressalva.")
            return 2
    secao = ["## Fechamento", "", "- **Desfecho:** %s" % a.desfecho, "- **Data:** %s" % hoje()]
    if veredito:
        secao.append("- **Veredito do qa:** %s" % veredito)
    if a.motivo:
        secao.append("- **Motivo:** %s" % a.motivo)
    if a.volta:
        secao.append("- **Volta quando:** %s" % a.volta)
    marcar_pagina(pagina, a.desfecho, a.desfecho, "\n".join(secao) if texto else None)
    passo = "volta quando: %s" % a.volta if a.desfecho == "pausada" else (a.motivo or "-")
    item.update(status=a.desfecho, desde=hoje(), passo=passo)
    gravar_indice(caminho, antes, itens, depois)
    print("%s fechada como %s, e não ocupa vaga. WIP agora: %s." % (a.slug, a.desfecho, dizer_vaga(itens, p)))
    return 0


def avisos(r, agora, cfg):
    """Linha para a abertura da sessao, lida pelo hook avisos_modulos.py."""
    p = parametros(cfg)
    caminho = os.path.join(r, *p["indice"].split("/"))
    if not os.path.isfile(caminho):
        return []
    _, itens, _ = ler_indice(caminho)
    contagem = ", ".join("%d %s" % (len([i for i in itens if i["status"] == s]), s)
                         for s in ("ideia", "idealizada", "pausada") if any(i["status"] == s for i in itens))
    texto = "Iniciativas: WIP %s%s" % (dizer_vaga(itens, p), ", sem vaga" if not vaga(itens, p) else "")
    if not vaga(itens, p):
        texto += ". Pedido para abrir outra vira ideia no %s, e isso se diz na hora" % p["indice"]
    if contagem:
        texto += ". No funil: %s" % contagem
    return [texto + "."]


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Iniciativas com limite de WIP.")
    sub = a.add_subparsers(dest="comando")
    sub.add_parser("listar")
    for nome in ("ideia", "idealizar", "abrir"):
        s = sub.add_parser(nome)
        s.add_argument("slug")
        s.add_argument("--titulo", default="")
        s.add_argument("--passo", default="")
    s = sub.add_parser("fechar")
    s.add_argument("slug")
    s.add_argument("--desfecho", required=True, choices=("concluida", "pausada", "arquivada"))
    s.add_argument("--motivo", default="")
    s.add_argument("--volta", default="")
    args = a.parse_args(argv)

    r = raiz()
    cfg = _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        print("O módulo iniciativas está desligado (modulos.iniciativas.ligado em sistema/config.json). "
              "Nada foi lido nem gravado.")
        return 0
    p = parametros(cfg)
    if getattr(args, "slug", None) is not None and not SLUG.match(args.slug):
        print("O nome da iniciativa vai em kebab-case, sem acento: por exemplo painel-de-filas.")
        return 2
    if args.comando in (None, "listar"):
        return cmd_listar(r, p, cfg)
    return {"ideia": cmd_ideia, "idealizar": cmd_idealizar, "abrir": cmd_abrir,
            "fechar": cmd_fechar}[args.comando](r, p, cfg, args)


if __name__ == "__main__":
    sys.exit(main())
