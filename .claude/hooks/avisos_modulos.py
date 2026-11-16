#!/usr/bin/env python3
"""Avisos dos modulos opcionais na abertura da sessao (SessionStart).

Cada modulo ligado em sistema/config.json (secao `modulos`) que tem o que dizer na abertura
expoe uma funcao `avisos(raiz, agora, cfg)` no proprio script, em .claude/scripts/. Este hook so
chama quem esta ligado e quem existe no disco, junta as linhas e entrega como contexto. Modulo
desligado nao e importado nem lido, e com todos desligados o hook sai calado.

Hoje respondem aqui:
- `prazos` (.claude/scripts/prazos.py): demanda com prazo dentro da antecedencia ou vencido;
- `iniciativas` (.claude/scripts/iniciativas.py): a vaga do limite de WIP e as ativas.

Falha em silencio, como todo hook: um modulo com defeito nao derruba a abertura, e o erro fica
em local/.log/erros-hooks.log para o verificar apontar.
"""
import importlib
import io
import json
import os
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import _comum  # noqa: E402
import _config  # noqa: E402

# modulo -> nome do script em .claude/scripts/ que expoe avisos()
COM_AVISO = (("prazos", "prazos"), ("iniciativas", "iniciativas"))


SCRIPTS = os.path.abspath(os.path.join(AQUI, "..", "scripts"))


def anotar_erro(raiz, modulo, erro):
    try:
        destino = os.path.join(_comum.dir_log(raiz), "erros-hooks.log")
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with io.open(destino, "a", encoding="utf-8") as fh:
            fh.write("%s avisos_modulos.py %s %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                                         modulo, type(erro).__name__))
    except Exception:
        pass


def coletar(raiz, agora, cfg):
    """O codigo dos modulos vem desta ferramenta; o dado vem do caderno em `raiz`."""
    scripts = SCRIPTS
    linhas = []
    for modulo, nome in COM_AVISO:
        if not _config.modulo_ligado(cfg, modulo):
            continue
        if not os.path.isfile(os.path.join(scripts, nome + ".py")):
            continue
        if scripts not in sys.path:
            sys.path.insert(0, scripts)
        try:
            linhas.extend(importlib.import_module(nome).avisos(raiz, agora, cfg) or [])
        except Exception as erro:  # um modulo quebrado nao cala os outros
            _comum.anotar_erro(raiz, "avisos_modulos", "%s: %r" % (modulo, erro)) \
                if hasattr(_comum, "anotar_erro") else None
    return linhas


def main():
    payload = _comum.ler_entrada()
    raiz = _comum.raiz_do_projeto(payload)
    cfg = _config.carregar(raiz)
    linhas = coletar(raiz, datetime.now(), cfg)
    if not linhas:
        return 0
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": "SessionStart",
            "additionalContext": "Modulos opcionais:\n%s" % "\n".join("- " + x for x in linhas),
        }
    }, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    _comum.executar(main)
