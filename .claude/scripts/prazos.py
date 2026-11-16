#!/usr/bin/env python3
"""Alerta de prazo: demanda aberta cujo prazo cai dentro da antecedencia, ou ja venceu.

Modulo opcional `prazos` (sistema/config.json, modulos.prazos). O prazo e o mesmo que o briefing
le: o campo **Prazo:** da solicitacao, ou o fim da sprint pelo PADRAO_SLA. Quem chama:

- o hook avisos_modulos.py, na abertura da sessao;
- a skill abrir-demanda, logo depois de criar a pasta, com o codigo da demanda;
- o briefing.py, que poe o alerta no topo do briefing do dia.

    python .claude/scripts/prazos.py            todas as demandas abertas dentro da antecedencia
    python .claude/scripts/prazos.py TSK-1042   so a demanda pedida, dentro ou fora da janela

So le. Com o modulo desligado, diz isso e sai sem olhar nada.
"""
import os
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
sys.path.insert(0, AQUI)
import _config  # noqa: E402

MODULO = "prazos"


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def antecedencia(cfg):
    try:
        return max(0, int(_config.modulo(cfg, MODULO).get("antecedencia_dias", 3)))
    except (TypeError, ValueError):
        return 3


def situacao(faltam):
    import abrir_dia
    if faltam < 0:
        return "vencido há %s" % abrir_dia.dito_em_dias(-faltam)
    if faltam == 0:
        return "vence hoje"
    return "faltam %s" % abrir_dia.dito_em_dias(faltam)


def prazos_abertos(r, agora):
    """[(faltam, demanda, data, fonte)] de toda demanda aberta que tem prazo, do mais urgente."""
    import abrir_dia
    import briefing
    hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    saida = []
    abertas, _ = abrir_dia.demandas_abertas(r, agora)
    for d in abertas:
        quando, fonte = briefing.prazo_da_demanda(os.path.join(r, *d["caminho"].split("/")))
        if quando is not None:
            saida.append(((quando - hoje).days, d, quando, fonte))
    saida.sort(key=lambda x: x[0])
    return saida


def alertas(r, agora, cfg=None):
    """Os prazos dentro da antecedencia ou vencidos. Lista vazia com o modulo desligado."""
    cfg = cfg or _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        return []
    janela = antecedencia(cfg)
    return [p for p in prazos_abertos(r, agora) if p[0] <= janela]


def linha(p):
    faltam, d, quando, fonte = p
    return "%s %s (%s, %s)" % (d["codigo"], situacao(faltam), quando.strftime("%d-%m-%Y"), fonte)


def avisos(r, agora, cfg):
    """Linhas para a abertura da sessao, lidas pelo hook avisos_modulos.py."""
    achados = alertas(r, agora, cfg)
    if not achados:
        return []
    return ["Prazo dentro da antecedencia de %d dia(s) ou vencido (%d): %s. Diga isso ao usuario "
            "antes de qualquer outra coisa." % (antecedencia(cfg), len(achados),
                                               "; ".join(linha(p) for p in achados[:8]))]


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    r = raiz()
    cfg = _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        print("O módulo prazos está desligado (modulos.prazos.ligado em sistema/config.json). Nada foi lido.")
        return 0
    agora = datetime.now()
    janela = antecedencia(cfg)
    if argv:
        codigo = argv[0].strip().upper()
        achados = [p for p in prazos_abertos(r, agora) if p[1]["codigo"].upper() == codigo]
        if not achados:
            print("%s não tem prazo registrado na solicitação, ou não está aberta." % codigo)
            return 0
        p = achados[0]
        dentro = p[0] <= janela
        print("%s: %s.%s" % (codigo, linha(p)[len(codigo) + 1:],
                             " Dentro da antecedência de %d dia(s): avise na resposta." % janela if dentro
                             else " Fora da antecedência de %d dia(s)." % janela))
        return 0
    achados = [p for p in prazos_abertos(r, agora) if p[0] <= janela]
    if not achados:
        print("Nenhum prazo nos próximos %d dia(s), nem vencido." % janela)
        return 0
    print("Prazo dentro da antecedência de %d dia(s) ou vencido (%d):" % (janela, len(achados)))
    for p in achados:
        print("- " + linha(p))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
