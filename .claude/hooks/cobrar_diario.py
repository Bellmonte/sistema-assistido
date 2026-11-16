#!/usr/bin/env python3
"""Hook Stop: nao deixa a sessao terminar com trabalho feito e nada narrado.

Compara o log bruto do dia com o diario do dia. A secao "Registro automatico", que o
registrar_dia.py escreve sozinho, conta o que foi tocado; ela nao conta como narrativa, porque
lista de arquivo nao diz o que foi decidido. Se houve trabalho de verdade e a narrativa nao foi
escrita, devolve a instrucao para o Claude escrever antes de encerrar. Cobra UMA vez por sessao:
lembrete, nao carcereiro. Dia fechado nao e cobrado.
"""
import io
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _comum  # noqa: E402
import _config  # noqa: E402  (limiar e areas vem de sistema/config.json)
import _diario  # noqa: E402


def main():
    payload = _comum.ler_entrada()

    # ja estamos num ciclo disparado por este hook: nao insiste
    if payload.get("stop_hook_active"):
        return 0

    raiz = _comum.raiz_do_projeto(payload)
    regra = _config.carregar(raiz).get("cobranca_diario") or {}
    if not regra.get("ligada", True):
        return 0
    try:
        minimo = int(regra.get("minimo_de_escritas", 3))
    except (TypeError, ValueError):
        minimo = 3
    areas = tuple(regra.get("areas") or ("demandas", "conhecimento", "gerencial", ".claude"))
    hoje = datetime.now().strftime("%Y-%m-%d")
    linhas = _comum.ler_log(raiz, hoje)
    if not linhas:
        return 0

    sessao = (payload.get("session_id") or "")[:8]
    flag = os.path.join(_comum.dir_log(raiz), ".cobrado-%s-%s" % (hoje, sessao))
    if os.path.exists(flag):
        return 0

    # A verdade sobre "o diario foi narrado" e o proprio arquivo: texto fora da secao gerada.
    # Nao depende de por onde a escrita veio.
    caminho_diario = _diario.caminho(raiz, hoje)
    if os.path.isfile(caminho_diario) and (_comum.dia_fechado(caminho_diario)
                                           or _diario.tem_narrativa(caminho_diario)):
        return 0

    acoes, demandas = 0, set()
    for ev in linhas:
        if ev.get("sessao") and sessao and ev["sessao"] != sessao:
            continue
        if ev.get("arquivo", "") == "diario/%s.md" % hoje:
            continue
        if ev.get("area") in areas:
            acoes += 1
            if ev.get("demanda"):
                demandas.add(ev["demanda"])

    if acoes < minimo:
        return 0

    try:
        os.makedirs(os.path.dirname(flag), exist_ok=True)
        with io.open(flag, "w", encoding="utf-8") as fh:
            fh.write("cobrado")
    except Exception:
        pass

    alvos = ", ".join(sorted(demandas)) if demandas else "sem demanda vinculada"
    sys.stderr.write(
        "REGISTRO PENDENTE. Esta sessao gravou %d alteracoes (%s) e diario/%s.md ainda nao tem "
        "narrativa.\n\nA secao 'Registro automatico' do arquivo ja lista o que foi tocado. Antes "
        "de encerrar, escreva FORA dela a narrativa do dia: o que foi feito, a decisao que foi "
        "tomada e o que ficou aberto. Se ja existe texto seu, ANEXE sem reescrever, e nunca edite "
        "a secao entre os marcadores registro-automatico. Siga a regua de escrita do CLAUDE.md."
        "\n\nSe o trabalho desta sessao nao merece registro (ajuste trivial, exploracao sem "
        "resultado), diga isso em uma linha e encerre.\n" % (acoes, alvos, hoje)
    )
    return 2


if __name__ == "__main__":
    _comum.executar(main)
