#!/usr/bin/env python3
"""Leitura do sistema/ferramenta.json, a fronteira entre ferramenta e conteudo.

Usado pelo verificar.py e pelo atualizar.py. A regra de seguranca mora aqui, num lugar so: todo
caminho do manifesto precisa ser relativo, ficar dentro da raiz e nao cair em `.git` nem numa
pasta de conteudo. Um manifesto que viole isso e recusado inteiro, porque o atualizador apaga e
recria o que esta na lista de ferramenta, e um caminho errado ali apagaria trabalho.
"""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
sys.path.insert(0, os.path.join(RAIZ, ".claude", "hooks"))
import _config  # noqa: E402

CAMINHO = os.path.join("sistema", "ferramenta.json")
GRUPOS_DE_FRENTE = ("powerbi", "aplicacao")
# modulo opcional: grupo de mesmo nome no manifesto, ligado em modulos.<nome>.ligado do config
GRUPOS_DE_MODULO = tuple(_config.PADRAO["modulos"])


class ManifestoInvalido(Exception):
    pass


def _lista(bloco, chave=None):
    valor = bloco.get(chave) if chave else bloco
    if not isinstance(valor, list):
        return []
    return [str(v).strip().replace("\\", "/").rstrip("/") for v in valor if str(v).strip()]


def _seguro(rel, conteudo):
    if not rel or rel.startswith("/") or ":" in rel or rel.startswith("~"):
        return "caminho absoluto"
    partes = rel.split("/")
    if ".." in partes or "." in partes:
        return "caminho com . ou .."
    if partes[0] == ".git":
        return "caminho dentro de .git"
    for pasta in conteudo:
        if rel == pasta or rel.startswith(pasta + "/"):
            return "caminho dentro da pasta de conteúdo %s" % pasta
    return ""


def carregar(raiz=RAIZ):
    """Le e valida o manifesto. Devolve um dict com as listas ja normalizadas."""
    caminho = os.path.join(raiz, CAMINHO)
    try:
        with open(caminho, encoding="utf-8-sig") as fh:
            dados = json.load(fh)
    except FileNotFoundError:
        raise ManifestoInvalido("não achei o %s" % CAMINHO.replace("\\", "/"))
    except ValueError as erro:
        raise ManifestoInvalido("o %s está com erro de formato (%s)" % (CAMINHO.replace("\\", "/"), erro))

    ferramenta = dados.get("ferramenta") or {}
    preservar = dados.get("preservar") or {}
    conteudo = _lista(dados.get("conteudo") or {}, "pastas")
    grupos = {g: _lista(ferramenta, g) for g in ferramenta if not g.startswith("_")}
    if not grupos.get("nucleo"):
        raise ManifestoInvalido("o manifesto não tem o grupo ferramenta.nucleo")

    erros = []
    for grupo, itens in grupos.items():
        for rel in itens:
            motivo = _seguro(rel, conteudo)
            if motivo:
                erros.append("%s (%s): %s" % (rel, grupo, motivo))
    semear = _lista(dados.get("semear") or {}, "pastas")
    for rel in _lista(preservar, "arquivos") + _lista(preservar, "pastas") + semear:
        motivo = _seguro(rel, [])
        if motivo:
            erros.append("%s (preservar): %s" % (rel, motivo))
    if erros:
        raise ManifestoInvalido("caminho recusado no manifesto: " + "; ".join(erros))

    return {
        "versao": str(dados.get("versao") or "?"),
        "grupos": grupos,
        "preservar_arquivos": _lista(preservar, "arquivos"),
        "preservar_pastas": _lista(preservar, "pastas"),
        "semear_pastas": semear,
        "conteudo": conteudo,
    }


def frentes_ligadas(raiz=RAIZ):
    frentes = _config.carregar(raiz).get("frentes") or {}
    return {g: bool(frentes.get(g, True)) for g in GRUPOS_DE_FRENTE}


def modulos_ligados(raiz=RAIZ):
    cfg = _config.carregar(raiz)
    return {g: _config.modulo_ligado(cfg, g) for g in GRUPOS_DE_MODULO}


def grupos_ligados(raiz=RAIZ):
    """Frentes e modulos, cada um com True ou False. Grupo fora dos dois (o nucleo) sempre vale."""
    saida = frentes_ligadas(raiz)
    saida.update(modulos_ligados(raiz))
    return saida


def itens_ativos(manifesto, raiz=RAIZ):
    """Os caminhos de ferramenta que valem nesta maquina: o nucleo, as frentes e os modulos ligados."""
    ligadas = grupos_ligados(raiz)
    saida = []
    for grupo, itens in manifesto["grupos"].items():
        if grupo in ligadas and not ligadas[grupo]:
            continue
        saida.extend(itens)
    return saida


def todos_os_itens(manifesto):
    saida = []
    for itens in manifesto["grupos"].values():
        saida.extend(itens)
    return saida
