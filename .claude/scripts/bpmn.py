#!/usr/bin/env python3
"""Gerador de BPMN: descricao estruturada de um processo (JSON) para um arquivo .bpmn valido.

Modulo opcional `bpmn` (sistema/config.json, modulos.bpmn). O arquivo sai no padrao BPMN 2.0 da
OMG, com o modelo do processo e o desenho (BPMNDI) posicionado sozinho, e abre em qualquer
modelador que leia BPMN. Ninguem posiciona caixa a mao.

A descricao, em JSON (o exemplo ficticio mora em .claude/skills/processo-bpmn/):

    {
      "id": "pedido-de-compra",
      "nome": "Pedido de compra",
      "raias": ["Solicitante", "Compras"],                     opcional
      "elementos": [
        {"id": "inicio", "tipo": "inicio", "nome": "Necessidade identificada", "raia": "Solicitante"},
        {"id": "aprovar", "tipo": "decisao", "nome": "Dentro do limite?", "raia": "Compras"},
        ...
      ],
      "fluxos": [
        {"de": "inicio", "para": "aprovar"},
        {"de": "aprovar", "para": "comprar", "nome": "sim"},
        ...
      ]
    }

Tipos: inicio, fim, tarefa, tarefa_usuario, tarefa_servico, tarefa_manual, decisao (exclusivo),
paralelo e espera (evento intermediario de tempo). A conferencia antes de gerar recusa id
repetido, fluxo para elemento que nao existe, processo sem inicio ou sem fim, elemento solto, e
decisao com menos de duas saidas, e diz cada problema em portugues.

    python .claude/scripts/bpmn.py <descricao.json> [--saida <arquivo.bpmn>]

Sem --saida, grava em modulos.bpmn.pasta_saida/<id>.bpmn. Arquivo que ja existe nunca e
sobrescrito: a versao nova vira <id>-v2.bpmn, <id>-v3.bpmn e assim por diante.
Saida: 0 gerado, 2 descricao com problema. Com o modulo desligado, diz isso e sai 0.
"""
import argparse
import io
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _config  # noqa: E402

MODULO = "bpmn"
NS = {
    "bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL",
    "bpmndi": "http://www.omg.org/spec/BPMN/20100524/DI",
    "dc": "http://www.omg.org/spec/DD/20100524/DC",
    "di": "http://www.omg.org/spec/DD/20100524/DI",
}
TIPOS = {
    "inicio": "startEvent", "fim": "endEvent", "tarefa": "task", "tarefa_usuario": "userTask",
    "tarefa_servico": "serviceTask", "tarefa_manual": "manualTask", "decisao": "exclusiveGateway",
    "paralelo": "parallelGateway", "espera": "intermediateCatchEvent",
}
TAMANHO = {"evento": (36, 36), "gateway": (50, 50), "tarefa": (110, 80)}
ID_VALIDO = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
PASSO_X, ALTURA_RAIA, MARGEM_X, CABECA_RAIA = 170, 150, 60, 30


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def forma(tipo):
    if tipo in ("inicio", "fim", "espera"):
        return "evento"
    if tipo in ("decisao", "paralelo"):
        return "gateway"
    return "tarefa"


def q(prefixo, nome):
    return "{%s}%s" % (NS[prefixo], nome)


# --- conferencia ----------------------------------------------------------------------------

def conferir(desc):
    problemas = []
    if not isinstance(desc, dict):
        return ["a descrição precisa ser um objeto JSON, entre chaves"]
    elementos = desc.get("elementos") or []
    fluxos = desc.get("fluxos") or []
    raias = desc.get("raias") or []
    if not elementos:
        problemas.append("a descrição não tem elementos")
    ids = []
    for n, e in enumerate(elementos, 1):
        if not isinstance(e, dict):
            problemas.append("o elemento %d não é um objeto" % n)
            continue
        eid = str(e.get("id") or "")
        if not ID_VALIDO.match(eid):
            problemas.append("o elemento %d tem id vazio ou inválido (%r): use letra, número, - ou _, "
                             "começando por letra" % (n, eid))
        elif eid in ids:
            problemas.append("o id %s aparece duas vezes" % eid)
        ids.append(eid)
        if e.get("tipo") not in TIPOS:
            problemas.append("o elemento %s tem tipo %r, e os tipos são: %s" % (eid, e.get("tipo"), ", ".join(TIPOS)))
        if raias and e.get("raia") not in raias:
            problemas.append("o elemento %s está na raia %r, que não está em raias" % (eid, e.get("raia")))
    tipos = {str(e.get("id")): e.get("tipo") for e in elementos if isinstance(e, dict)}
    if "inicio" not in tipos.values():
        problemas.append("o processo não tem evento de início (tipo inicio)")
    if "fim" not in tipos.values():
        problemas.append("o processo não tem evento de fim (tipo fim)")
    entra, sai = {}, {}
    for n, f in enumerate(fluxos, 1):
        de, para = str((f or {}).get("de") or ""), str((f or {}).get("para") or "")
        for ponta, nome in ((de, "de"), (para, "para")):
            if ponta not in tipos:
                problemas.append("o fluxo %d aponta %s %r, que não é elemento" % (n, nome, ponta))
        sai[de] = sai.get(de, 0) + 1
        entra[para] = entra.get(para, 0) + 1
    for eid, tipo in tipos.items():
        if tipo != "inicio" and not entra.get(eid):
            problemas.append("%s não tem fluxo chegando" % eid)
        if tipo != "fim" and not sai.get(eid):
            problemas.append("%s não tem fluxo saindo" % eid)
        if tipo == "inicio" and entra.get(eid):
            problemas.append("o início %s não pode receber fluxo" % eid)
        if tipo == "fim" and sai.get(eid):
            problemas.append("o fim %s não pode ter fluxo saindo" % eid)
        if tipo == "decisao" and sai.get(eid, 0) < 2:
            problemas.append("a decisão %s precisa de pelo menos duas saídas" % eid)
    return problemas


# --- desenho --------------------------------------------------------------------------------

def camadas(elementos, fluxos):
    """Coluna de cada elemento pelo caminho mais longo a partir do inicio, ignorando retorno."""
    saidas = {}
    for f in fluxos:
        saidas.setdefault(f["de"], []).append(f["para"])
    ordem = [e["id"] for e in elementos]
    retorno, estado = set(), {}

    def visitar(no):
        estado[no] = 1
        for alvo in saidas.get(no, []):
            if estado.get(alvo) == 1:
                retorno.add((no, alvo))
            elif not estado.get(alvo):
                visitar(alvo)
        estado[no] = 2

    for e in elementos:
        if e["tipo"] == "inicio" and not estado.get(e["id"]):
            visitar(e["id"])
    for eid in ordem:
        if not estado.get(eid):
            visitar(eid)
    coluna = {eid: 0 for eid in ordem}
    for _ in range(len(ordem)):
        mudou = False
        for f in fluxos:
            if (f["de"], f["para"]) in retorno:
                continue
            if coluna[f["para"]] < coluna[f["de"]] + 1:
                coluna[f["para"]] = coluna[f["de"]] + 1
                mudou = True
        if not mudou:
            break
    return coluna, retorno


def posicionar(desc):
    elementos, fluxos = desc["elementos"], desc["fluxos"]
    raias = desc.get("raias") or []
    coluna, retorno = camadas(elementos, fluxos)
    ocupado = {}
    caixa = {}
    for e in elementos:
        faixa = raias.index(e["raia"]) if raias else 0
        chave = (faixa, coluna[e["id"]])
        linha = ocupado.get(chave, 0)
        ocupado[chave] = linha + 1
        caixa[e["id"]] = (faixa, coluna[e["id"]], linha)
    linhas_por_faixa = {}
    for faixa, _, linha in caixa.values():
        linhas_por_faixa[faixa] = max(linhas_por_faixa.get(faixa, 1), linha + 1)
    topo_faixa, y = {}, 40
    for faixa in range(max(len(raias), 1)):
        topo_faixa[faixa] = y
        y += ALTURA_RAIA * linhas_por_faixa.get(faixa, 1)
    altura_total = y - 40
    pos = {}
    inicio_x = MARGEM_X + (CABECA_RAIA if raias else 0)
    for e in elementos:
        faixa, col, linha = caixa[e["id"]]
        w, h = TAMANHO[forma(e["tipo"])]
        cx = inicio_x + 60 + col * PASSO_X
        cy = topo_faixa[faixa] + ALTURA_RAIA * linha + ALTURA_RAIA // 2
        pos[e["id"]] = (cx - w // 2, cy - h // 2, w, h)
    largura = inicio_x + 60 + (max(coluna.values()) + 1) * PASSO_X - MARGEM_X
    return pos, retorno, topo_faixa, linhas_por_faixa, altura_total, largura


def caminho_da_seta(a, b, de_volta, fundo):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    if de_volta:
        baixo = fundo + 20
        return [(ax + aw // 2, ay + ah), (ax + aw // 2, baixo), (bx + bw // 2, baixo), (bx + bw // 2, by + bh)]
    sx, sy = ax + aw, ay + ah // 2
    tx, ty = bx, by + bh // 2
    if sy == ty:
        return [(sx, sy), (tx, ty)]
    meio = (sx + tx) // 2
    return [(sx, sy), (meio, sy), (meio, ty), (tx, ty)]


# --- XML ------------------------------------------------------------------------------------

def gerar(desc):
    for prefixo, uri in NS.items():
        ET.register_namespace(prefixo, uri)
    base = re.sub(r"[^A-Za-z0-9_-]", "_", str(desc.get("id") or "processo"))
    if not re.match(r"^[A-Za-z_]", base):
        base = "p_" + base
    elementos, fluxos = desc["elementos"], desc["fluxos"]
    raias = desc.get("raias") or []
    for n, f in enumerate(fluxos, 1):
        f.setdefault("id", "Fluxo_%d" % n)

    defs = ET.Element(q("bpmn", "definitions"), {"id": "Definicoes_" + base,
                                                  "targetNamespace": "urn:sistema-assistido:processos"})
    id_processo = "Processo_" + base
    if raias:
        colab = ET.SubElement(defs, q("bpmn", "collaboration"), {"id": "Colaboracao_" + base})
        ET.SubElement(colab, q("bpmn", "participant"), {"id": "Participante_" + base,
                                                         "name": desc.get("nome", base), "processRef": id_processo})
    proc = ET.SubElement(defs, q("bpmn", "process"), {"id": id_processo, "name": desc.get("nome", base),
                                                       "isExecutable": "false"})
    if raias:
        conjunto = ET.SubElement(proc, q("bpmn", "laneSet"), {"id": "Raias_" + base})
        for n, nome in enumerate(raias, 1):
            raia = ET.SubElement(conjunto, q("bpmn", "lane"), {"id": "Raia_%d" % n, "name": nome})
            for e in elementos:
                if e.get("raia") == nome:
                    ET.SubElement(raia, q("bpmn", "flowNodeRef")).text = e["id"]
    for e in elementos:
        no = ET.SubElement(proc, q("bpmn", TIPOS[e["tipo"]]), {"id": e["id"], "name": e.get("nome", "")})
        for f in fluxos:
            if f["para"] == e["id"]:
                ET.SubElement(no, q("bpmn", "incoming")).text = f["id"]
        for f in fluxos:
            if f["de"] == e["id"]:
                ET.SubElement(no, q("bpmn", "outgoing")).text = f["id"]
        if e["tipo"] == "espera":
            tempo = ET.SubElement(no, q("bpmn", "timerEventDefinition"), {"id": "Tempo_" + e["id"]})
            if e.get("duracao"):
                ET.SubElement(tempo, q("bpmn", "timeDuration")).text = str(e["duracao"])
    for f in fluxos:
        atributos = {"id": f["id"], "sourceRef": f["de"], "targetRef": f["para"]}
        if f.get("nome"):
            atributos["name"] = f["nome"]
        ET.SubElement(proc, q("bpmn", "sequenceFlow"), atributos)

    pos, retorno, topo_faixa, linhas_por_faixa, altura, largura = posicionar(desc)
    diagrama = ET.SubElement(defs, q("bpmndi", "BPMNDiagram"), {"id": "Diagrama_" + base})
    plano = ET.SubElement(diagrama, q("bpmndi", "BPMNPlane"), {
        "id": "Plano_" + base, "bpmnElement": ("Colaboracao_" + base) if raias else id_processo})

    def retangulo(pai, x, y, w, h):
        ET.SubElement(pai, q("dc", "Bounds"), {"x": str(x), "y": str(y), "width": str(w), "height": str(h)})

    if raias:
        forma_part = ET.SubElement(plano, q("bpmndi", "BPMNShape"), {
            "id": "Participante_%s_di" % base, "bpmnElement": "Participante_" + base, "isHorizontal": "true"})
        retangulo(forma_part, MARGEM_X, 40, largura, altura)
        for n, nome in enumerate(raias, 1):
            faixa = n - 1
            forma_raia = ET.SubElement(plano, q("bpmndi", "BPMNShape"), {
                "id": "Raia_%d_di" % n, "bpmnElement": "Raia_%d" % n, "isHorizontal": "true"})
            retangulo(forma_raia, MARGEM_X + CABECA_RAIA, topo_faixa[faixa], largura - CABECA_RAIA,
                      ALTURA_RAIA * linhas_por_faixa.get(faixa, 1))
    for e in elementos:
        atributos = {"id": e["id"] + "_di", "bpmnElement": e["id"]}
        if e["tipo"] == "decisao":
            atributos["isMarkerVisible"] = "true"
        forma_no = ET.SubElement(plano, q("bpmndi", "BPMNShape"), atributos)
        retangulo(forma_no, *pos[e["id"]])
    fundo = 40 + altura
    for f in fluxos:
        aresta = ET.SubElement(plano, q("bpmndi", "BPMNEdge"), {"id": f["id"] + "_di", "bpmnElement": f["id"]})
        for x, y in caminho_da_seta(pos[f["de"]], pos[f["para"]], (f["de"], f["para"]) in retorno, fundo - 20):
            ET.SubElement(aresta, q("di", "waypoint"), {"x": str(x), "y": str(y)})
    if hasattr(ET, "indent"):  # Python 3.9 ou mais novo; sem ele o XML sai numa linha, igualmente valido
        ET.indent(defs)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(defs, encoding="unicode") + "\n"


def destino_livre(caminho):
    if not os.path.exists(caminho):
        return caminho
    base, ext = os.path.splitext(caminho)
    n = 2
    while os.path.exists("%s-v%d%s" % (base, n, ext)):
        n += 1
    return "%s-v%d%s" % (base, n, ext)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Gera um .bpmn a partir da descrição em JSON.")
    a.add_argument("descricao")
    a.add_argument("--saida", default="")
    args = a.parse_args(argv)
    r = raiz()
    cfg = _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        print("O módulo bpmn está desligado (modulos.bpmn.ligado em sistema/config.json). Nada foi gerado.")
        return 0
    try:
        with io.open(args.descricao, encoding="utf-8-sig") as fh:
            desc = json.load(fh)
    except (OSError, ValueError) as erro:
        print("Não consegui ler a descrição %s (%s)." % (args.descricao, erro))
        return 2
    problemas = conferir(desc)
    if problemas:
        print("A descrição tem %d problema(s), e nada foi gerado:" % len(problemas))
        for p in problemas:
            print("- " + p)
        return 2
    xml = gerar(desc)
    if args.saida:
        caminho = os.path.abspath(args.saida)
    else:
        pasta = str(_config.modulo(cfg, MODULO).get("pasta_saida") or "gerencial/processos").strip("/")
        caminho = os.path.join(r, *pasta.split("/"), "%s.bpmn" % desc.get("id", "processo"))
    caminho = destino_livre(caminho)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(xml)
    print("Gerado %s, com %d elemento(s) e %d fluxo(s)." % (
        os.path.relpath(caminho, r).replace("\\", "/") if caminho.startswith(r) else caminho,
        len(desc["elementos"]), len(desc["fluxos"])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
