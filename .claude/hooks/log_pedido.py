#!/usr/bin/env python3
"""Hook UserPromptSubmit: cada pedido vira uma linha com hora no log do dia.

O log de escrita diz o que foi tocado. Ele nao diz quando o trabalho comecou nem o que foi
conversa sem arquivo, e e isso que este hook acrescenta: a hora de cada pedido, a sessao, a
demanda quando o pedido cita uma so, e um trecho curto do texto para o fechamento do dia saber
do que se tratava.

O texto inteiro nunca vai para o log. O trecho tem no maximo registro.trecho_do_pedido_caracteres
caracteres e passa antes pela mascara de segredo e de dado pessoal, a mesma do mascarar.py. O log
fica em local/.log/AAAA-MM-DD-pedidos.jsonl, fora do git, separado do log de escrita para quem le
um nao tropecar no formato do outro.

Nunca imprime nada: no UserPromptSubmit, o que o hook escreve na saida vira contexto da conversa.
registro.log_interacao em false desliga.
"""
import glob
import os
import re
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _comum  # noqa: E402
import _config  # noqa: E402
import _dados_pessoais  # noqa: E402

# codigo de demanda citado no texto: prefixo de gaveta, hifen e numero (TSK-1042, BI-7)
CODIGO = re.compile(r"\b([A-Z]{2,6}-\d{1,6})\b")


def trecho(texto, limite, regras_pessoais):
    texto, _ = _comum.mascarar_segredos(texto or "")
    texto, _ = _dados_pessoais.mascarar(texto, regras_pessoais)
    texto = " ".join(texto.split())
    return texto if len(texto) <= limite else texto[:max(limite - 3, 1)].rstrip() + "..."


def demanda_citada(texto, raiz):
    """A pasta da demanda quando o pedido cita UM codigo que existe no caderno."""
    codigos = set(CODIGO.findall(texto or ""))
    if len(codigos) != 1:
        return ""
    codigo = codigos.pop()
    for padrao in ("DEM_%s_*" % codigo, "DEM_%s" % codigo):
        achados = glob.glob(os.path.join(raiz, "demandas", "*", padrao))
        if len(achados) == 1:
            return os.path.basename(achados[0])
    return ""


def main():
    entrada = _comum.ler_entrada()
    raiz = _comum.raiz_do_projeto(entrada)
    cfg = _config.carregar(raiz)
    registro = cfg.get("registro") or {}
    if not registro.get("log_interacao", True):
        return 0
    try:
        limite = max(10, int(registro.get("trecho_do_pedido_caracteres", 90)))
    except (TypeError, ValueError):
        limite = 90

    texto = entrada.get("prompt") or ""
    if not isinstance(texto, str):
        return 0
    barreira = _config.secao(cfg, "barreira")
    regras = dict(_dados_pessoais.TUDO,
                  emails_permitidos=(barreira.get("dados_pessoais") or {}).get(
                      "emails_permitidos", _dados_pessoais.PADRAO_REGRAS["emails_permitidos"]),
                  padroes_extras=(barreira.get("dados_pessoais") or {}).get("padroes_extras") or [])

    agora = datetime.now()
    linha = {
        "hora": agora.strftime("%H:%M"),
        "evento": "pedido",
        "sessao": (entrada.get("session_id") or "")[:8],
        "caracteres": len(texto),
        "trecho": trecho(texto, limite, regras),
    }
    demanda = demanda_citada(texto, raiz)
    if demanda:
        linha["demanda"] = demanda
    _comum.gravar_no_log(raiz, [linha], _comum.arquivo_de_pedidos(agora.strftime("%Y-%m-%d")))
    return 0


if __name__ == "__main__":
    _comum.executar(main)
