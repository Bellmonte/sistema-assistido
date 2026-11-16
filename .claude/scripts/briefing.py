#!/usr/bin/env python3
"""O briefing do dia: contexto derivado das fontes, sem priorizar. Usado pela skill briefing.

    python .claude/scripts/briefing.py [AAAA-MM-DD]            mostra o briefing, so le
    python .claude/scripts/briefing.py [AAAA-MM-DD] --gravar   grava em ritmo.pasta_briefing

Tudo o que entra ja esta escrito em algum lugar do caderno: o prazo duro (campo **Prazo:** da
solicitacao ou o fim da sprint, pelo PADRAO_SLA, com o alerta do modulo prazos no topo quando
ligado), o proximo passo deixado no ultimo fechamento do
dia, as demandas abertas com a etapa e os dias sem escrita, o que a sonda achou parado, o que
escorregou de plano em plano, a fila de validacao do bau e o que esta sem commit. Fonte vazia sai
em silencio. A unica ordem e a de urgencia objetiva: prazo vem antes do resto. Ordenar o que
fazer primeiro e a planejar-dia, com o OK do usuario.

Gravar escreve so o arquivo do briefing do dia, e regravar no mesmo dia substitui o mesmo arquivo.
"""
import argparse
import calendar
import io
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(AQUI, "..", "hooks")
sys.path.insert(0, HOOKS)
sys.path.insert(0, AQUI)
import _config  # noqa: E402
import _diario  # noqa: E402
import _ritmo  # noqa: E402
import abrir_dia  # noqa: E402
import estado_demanda  # noqa: E402
import plano_dia  # noqa: E402

MESES = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6, "JUL": 7, "AGO": 8,
         "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
PRAZO = re.compile(r"\*\*Prazo:\*\*\s*(\d{2})[-/](\d{2})[-/](\d{4})")
SPRINT = re.compile(r"\*\*Sprint:\*\*\s*SPRINT_([12])\s*-\s*([A-Z]{3})/(\d{2})")
TETO_DEMANDAS = 15


def raiz():
    return plano_dia.raiz()


def ultimo_dia_util(ano, mes):
    d = datetime(ano, mes, calendar.monthrange(ano, mes)[1])
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def prazo_da_demanda(caminho_solicitacao):
    """(data, de onde veio) do prazo duro da demanda, ou (None, '')."""
    texto = estado_demanda.ler(caminho_solicitacao, 6000)
    m = PRAZO.search(texto)
    if m:
        dia, mes, ano = (int(x) for x in m.groups())
        try:
            return datetime(ano, mes, dia), "prazo da solicitação"
        except ValueError:
            return None, ""
    m = SPRINT.search(texto)
    if m and m.group(2) in MESES:
        mes, ano = MESES[m.group(2)], 2000 + int(m.group(3))
        if m.group(1) == "1":
            return datetime(ano, mes, 15), "fim da SPRINT_1"
        return ultimo_dia_util(ano, mes), "fim da SPRINT_2"
    return None, ""


def onde_paramos(r, dia):
    """(data, linhas) do proximo passo deixado no ultimo fechamento, em `### Amanhã`."""
    pasta = os.path.join(r, "diario")
    if not os.path.isdir(pasta):
        return None, []
    nomes = sorted((n for n in os.listdir(pasta) if re.match(r"^\d{4}-\d{2}-\d{2}\.md$", n) and n[:10] <= dia),
                   reverse=True)
    for nome in nomes[:30]:
        texto = _diario.narrativa(_diario.ler(os.path.join(pasta, nome)))
        linhas, dentro = [], False
        for linha in texto.splitlines():
            if linha.lstrip().startswith("#"):
                if dentro:
                    break
                dentro = plano_dia.fechar_dia.sem_acento(linha.lstrip("# ").strip()).startswith("amanha")
                continue
            if dentro and linha.strip():
                linhas.append(linha.strip())
        if linhas:
            return nome[:10], linhas[:3]
    return None, []


def sem_commit(r):
    """(total, {pasta: n}) do que esta sem commit, ou None fora de um repositorio git."""
    if not os.path.isdir(os.path.join(r, ".git")):
        return None
    try:
        saida = subprocess.run(["git", "-C", r, "status", "--porcelain"], capture_output=True, text=True,
                               timeout=8, stdin=subprocess.DEVNULL,
                               env=dict(os.environ, GIT_TERMINAL_PROMPT="0")).stdout
    except Exception:
        return None
    por_pasta = {}
    for linha in saida.splitlines():
        caminho = linha[3:].strip().strip('"').split(" -> ")[-1]
        topo = caminho.split("/", 1)[0] if "/" in caminho else "raiz"
        por_pasta[topo] = por_pasta.get(topo, 0) + 1
    return sum(por_pasta.values()), por_pasta


def dito(dias):
    return abrir_dia.dito_em_dias(dias)


def montar(r, dia):
    cfg = _config.carregar(r)
    agora = datetime.strptime(dia, "%Y-%m-%d").replace(hour=23, minute=59)
    if dia == datetime.now().strftime("%Y-%m-%d"):
        agora = datetime.now()
    abertura = _config.secao(cfg, "abertura")
    ritmo = _config.secao(cfg, "ritmo")
    try:
        limite_parada = int(abertura.get("dias_para_parada", _config.PADRAO["abertura"]["dias_para_parada"]))
        janela_prazo = int(ritmo.get("janela_prazo_dias", _config.PADRAO["ritmo"]["janela_prazo_dias"]))
    except (TypeError, ValueError):
        limite_parada, janela_prazo = 5, 7

    abertas, arquivadas = abrir_dia.demandas_abertas(r, agora)
    idades = _ritmo.idade_por_demanda(r, abertas, agora, max(limite_parada, 14))
    paradas = _ritmo.demandas_paradas(r, abertas, agora, limite_parada)
    fila = _ritmo.fila_de_captura(r)
    escorregou = plano_dia.escorregados(r, cfg, dia)
    contagem = plano_dia.contar(r, cfg, dia)
    data_passo, passo = onde_paramos(r, dia)
    commit = sem_commit(r)

    data = agora.strftime("%d-%m-%Y")
    hoje = agora.replace(hour=0, minute=0, second=0, microsecond=0)
    prazos = []
    for d in abertas:
        quando, fonte = prazo_da_demanda(os.path.join(r, *d["caminho"].split("/")))
        if quando is None:
            continue
        faltam = (quando - hoje).days
        if faltam <= janela_prazo:
            prazos.append((faltam, d, quando, fonte))
    prazos.sort(key=lambda x: x[0])

    p = ["---", "tipo: briefing", "data: %s" % dia, "---", "", "# Briefing de %s" % data, ""]
    resumo = ["%d demanda(s) aberta(s)" % len(abertas)]
    if prazos:
        resumo.append("%d com prazo nos próximos %d dias ou vencido" % (len(prazos), janela_prazo))
    if paradas:
        resumo.append("%d parada(s) há %d dias ou mais" % (len(paradas), limite_parada))
    if fila:
        resumo.append("%d nota(s) do baú esperando validação" % len(fila))
    p += [", ".join(resumo) + ". Este briefing só descreve; a ordem do dia é da planejar-dia.", ""]

    # modulo opcional prazos: o alerta vem antes de tudo, com a antecedencia do config
    if _config.modulo_ligado(cfg, "prazos"):
        try:
            import prazos as _prazos
            alerta = _prazos.alertas(r, agora, cfg)
        except Exception:
            alerta = []
        if alerta:
            p += ["> **Alerta de prazo** (antecedência de %d dia(s)): %s." % (
                _prazos.antecedencia(cfg), "; ".join(_prazos.linha(x) for x in alerta)), ""]

    if prazos:
        p += ["## Prazo", "", "| Demanda | Prazo | Situação | Fonte |", "|---|---|---|---|"]
        for faltam, d, quando, fonte in prazos:
            if faltam < 0:
                situacao = "vencido há %s" % dito(-faltam)
            elif faltam == 0:
                situacao = "vence hoje"
            else:
                situacao = "faltam %s" % dito(faltam)
            p.append("| %s | %s | %s | %s |" % (d["codigo"], quando.strftime("%d-%m-%Y"), situacao, fonte))
        p.append("")

    if passo:
        p += ["## Onde paramos", "",
              "O fechamento de %s deixou como próximo passo:" % datetime.strptime(data_passo, "%Y-%m-%d").strftime("%d-%m-%Y"),
              ""] + ["> %s" % l for l in passo] + [""]

    if abertas:
        p += ["## Demandas abertas", "", "| Demanda | Etapa | Sem escrita | Espera |", "|---|---|---|---|"]
        ordenadas = sorted(abertas, key=lambda d: (d["prefixo"], d["codigo"]))
        for d in ordenadas[:TETO_DEMANDAS]:
            pasta = os.path.join(r, *d["caminho"].split("/")[:-1])
            etapa = estado_demanda.estagio(pasta)[1]
            espera = "%s desde %s" % (d["espera"]["quem"], d["espera"]["desde"] or "?") if d.get("espera") else "-"
            p.append("| %s | %s | %s | %s |" % (d["codigo"], etapa, dito(idades.get(d["nome"])),
                                                 abrir_dia.celula(espera, 50)))
        if len(ordenadas) > TETO_DEMANDAS:
            p.append("")
            p.append("E mais %d, no `PAINEL.md`." % (len(ordenadas) - TETO_DEMANDAS))
        p.append("")
    if arquivadas:
        p += ["%d arquivada(s), fora da cobrança." % len(arquivadas), ""]

    if paradas:
        p += ["## Paradas", "",
              "Sem escrita há %d dias ou mais, pelo log e pela data dos arquivos: %s." % (
                  limite_parada, ", ".join("%s (%s)" % (d["codigo"], dito(d["sem_escrita"])) for d in paradas)), ""]

    if escorregou:
        pergunta = contagem["parametros"]["pergunta"]
        p += ["## Escorregou", ""]
        for item, vezes in escorregou:
            extra = ": vira pergunta (corta, quebra menor ou muda de dono)" if vezes >= pergunta else ""
            p.append("- %s, %s%s" % (item, plano_dia.vezes_dito(vezes), extra))
        p.append("")

    if fila:
        p += ["## Fila do baú", "", "| Nota | Capturada | Contradiz |", "|---|---|---|"]
        for n in fila:
            p.append("| `%s` | %s | %s |" % (n["caminho"], n["capturado"] or "-", n["contradiz"] or "-"))
        p.append("")

    p += ["## Plano de hoje", "",
          ("Já existe, em `%s`." % contagem["plano_de_hoje"]) if contagem["hoje_existe"]
          else "Ainda não existe. A planejar-dia propõe até %d prioridades e espera o OK."
               % contagem["parametros"]["prioridades_max"], ""]

    if commit and commit[0]:
        total, por_pasta = commit
        p += ["## Sem commit", "",
              "%d arquivo(s): %s." % (total, ", ".join("%s %d" % (k, v) for k, v in
                                                         sorted(por_pasta.items(), key=lambda kv: -kv[1]))), ""]
    return "\n".join(p).rstrip() + "\n"


def destino(r, dia):
    cfg = _config.carregar(r)
    pasta = _config.secao(cfg, "ritmo").get("pasta_briefing") or _config.PADRAO["ritmo"]["pasta_briefing"]
    return "%s/%s.md" % (pasta.strip("/"), dia)


def main(argv=None):
    a = argparse.ArgumentParser(description="Briefing do dia.")
    a.add_argument("data", nargs="?", default=datetime.now().strftime("%Y-%m-%d"))
    a.add_argument("--gravar", action="store_true")
    args = a.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        datetime.strptime(args.data, "%Y-%m-%d")
    except ValueError:
        print("Data no formato AAAA-MM-DD, por exemplo 2026-03-09.")
        return 2
    r = raiz()
    texto = montar(r, args.data)
    print(texto)
    if args.gravar:
        rel = destino(r, args.data)
        caminho = os.path.join(r, *rel.split("/"))
        os.makedirs(os.path.dirname(caminho), exist_ok=True)
        with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(texto)
        print("Gravado em %s." % rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
