#!/usr/bin/env python3
"""Revisao semanal agendada: confere o caderno, compara com a semana anterior e grava um relatorio.

    python .claude/scripts/revisao_semanal.py [AAAA-MM-DD]

Feita para rodar sozinha, pelo Agendador de Tarefas do Windows ou pelo cron (o GUIA.md mostra
como), fora de qualquer sessao do Claude. Ela so le: roda as conferencias de caminho e de metodo,
conta o que a abertura conta (demandas abertas, paradas, fila do bau, dias sem narrativa, o que
escorregou, o que esta sem commit e os achados recorrentes do curador), compara com o relatorio
anterior e grava um unico arquivo, `<revisao.pasta>/AAAA-MM-DD-semanal.md`. Nunca move, apaga,
corrige, commita nem faz pull. O que pede acao vira decisao no relatorio, com opcao e
recomendacao, para o usuario levar a `revisar-sistema` quando quiser.

Sai com 0 mesmo quando acha problema: achado e conteudo do relatorio, e nao falha da rotina.
"""
import io
import json
import os
import re
import subprocess
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
HOOKS = os.path.join(AQUI, "..", "hooks")
sys.path.insert(0, HOOKS)
sys.path.insert(0, AQUI)
import _config  # noqa: E402
import _ritmo  # noqa: E402
import abrir_dia  # noqa: E402
import achados_curador  # noqa: E402
import briefing  # noqa: E402
import plano_dia  # noqa: E402

NUMEROS = re.compile(r"<!-- numeros: (\{.*?\}) -->")
ROTULOS = [
    ("caminhos", "Caminhos e wikilinks sem destino"),
    ("metodo", "Achados da conferência do método"),
    ("abertas", "Demandas abertas"),
    ("paradas", "Paradas pela sonda"),
    ("fila", "Notas do baú esperando validação"),
    ("sem_narrativa", "Dias com trabalho e sem narrativa"),
    ("escorregou", "Prioridades escorregando"),
    ("sem_commit", "Arquivos sem commit"),
    ("recorrentes", "Achados do curador que viraram decisão"),
]


def conferencia(r, script, args):
    """(quantos achados, linhas) de um script de conferencia que so le."""
    try:
        p = subprocess.run([sys.executable, "-B", os.path.join(AQUI, script)] + args, capture_output=True,
                           timeout=120, cwd=r, stdin=subprocess.DEVNULL,
                           env=dict(os.environ, CADERNO_RAIZ=r, PYTHONIOENCODING="utf-8"))
        saida = p.stdout.decode("utf-8", "replace").splitlines()
    except Exception as erro:
        return None, ["não rodou: %s" % erro]
    m = re.search(r"(\d+) achado\(s\)", saida[-1]) if saida else None
    return (int(m.group(1)) if m else None), [l for l in saida[:-1] if l.strip()]


def anterior(pasta_abs, dia):
    """(data, numeros) do ultimo relatorio semanal antes de `dia`."""
    if not os.path.isdir(pasta_abs):
        return None, {}
    nomes = sorted((n for n in os.listdir(pasta_abs) if re.match(r"^\d{4}-\d{2}-\d{2}-semanal\.md$", n)
                    and n[:10] < dia), reverse=True)
    for nome in nomes:
        try:
            m = NUMEROS.search(io.open(os.path.join(pasta_abs, nome), encoding="utf-8").read())
            if m:
                return nome[:10], json.loads(m.group(1))
        except (OSError, ValueError):
            continue
    return None, {}


def montar(r, dia):
    cfg = _config.carregar(r)
    revisao = _config.secao(cfg, "revisao")
    pasta = (revisao.get("pasta") or _config.PADRAO["revisao"]["pasta"]).strip("/")
    agora = datetime.strptime(dia, "%Y-%m-%d").replace(hour=23, minute=59)
    if dia == datetime.now().strftime("%Y-%m-%d"):
        agora = datetime.now()
    try:
        limite_parada = int(_config.secao(cfg, "abertura").get("dias_para_parada", 5))
    except (TypeError, ValueError):
        limite_parada = 5

    n_caminhos, l_caminhos = conferencia(r, "checar_caminhos.py",
                                         ["--tudo"] if revisao.get("incluir_notas", True) else [])
    n_metodo, l_metodo = conferencia(r, "checar_metodo.py", [])
    abertas, _ = abrir_dia.demandas_abertas(r, agora)
    paradas = _ritmo.demandas_paradas(r, abertas, agora, limite_parada)
    fila = _ritmo.fila_de_captura(r)
    sem_narrativa = abrir_dia.dias_sem_narrativa(r, agora, janela=7)
    escorregou = plano_dia.escorregados(r, cfg, dia)
    commit = briefing.sem_commit(r)
    teto = achados_curador.limite(r)
    recorrentes = [(k, d) for k, d in achados_curador.ler_contagem(r).items() if d["vezes"] >= teto]

    numeros = {"caminhos": n_caminhos, "metodo": n_metodo, "abertas": len(abertas), "paradas": len(paradas),
               "fila": len(fila), "sem_narrativa": len(sem_narrativa), "escorregou": len(escorregou),
               "sem_commit": commit[0] if commit else None, "recorrentes": len(recorrentes)}
    data_antes, antes = anterior(os.path.join(r, *pasta.split("/")), dia)

    data = agora.strftime("%d-%m-%Y")
    p = ["---", "tipo: revisao-semanal", "data: %s" % dia, "---", "",
         "# Revisão semanal de %s" % data, "",
         "Relatório gravado pela rotina agendada, que só lê o caderno e escreve apenas este arquivo: nada "
         "foi movido, apagado, corrigido nem commitado. As correções saem da `revisar-sistema`, com o OK do usuário.", "",
         "## Números", "",
         "| Item | Agora | %s |" % ("Em %s" % datetime.strptime(data_antes, "%Y-%m-%d").strftime("%d-%m-%Y")
                                   if data_antes else "Antes"), "|---|---|---|"]
    for chave, rotulo in ROTULOS:
        agora_v = numeros.get(chave)
        antes_v = antes.get(chave) if data_antes else None
        p.append("| %s | %s | %s |" % (rotulo, "-" if agora_v is None else agora_v,
                                       "-" if antes_v is None else antes_v))
    p.append("")
    if not data_antes:
        p += ["Primeira revisão: sem relatório anterior para comparar.", ""]

    if l_caminhos:
        p += ["## Caminhos sem destino", ""] + ["- %s" % l for l in l_caminhos[:30]] + [""]
    if l_metodo:
        p += ["## Conferência do método", ""] + ["- %s" % l for l in l_metodo[:30]] + [""]

    decisoes = []
    if n_caminhos or n_metodo:
        decisoes.append("**Referência quebrada ou método fora da régua.** Opções: corrigir na próxima "
                        "`revisar-sistema`, ou deixar para quando mexer na área. Recomendação: corrigir, "
                        "porque skill que aponta para o nada falha em silêncio.")
    if paradas:
        decisoes.append("**%d demanda(s) parada(s)** (%s). Opções: voltar a ela, marcar espera com "
                        "`AGUARDANDO.md` ou arquivar com `ARQUIVADO.md`. Recomendação: decidir uma a uma, "
                        "começando pela mais antiga." % (len(paradas), ", ".join(d["codigo"] for d in paradas[:8])))
    if fila:
        decisoes.append("**%d nota(s) do baú pendente(s)**. Opções: validar agora, ou deixar para a próxima "
                        "semana. Recomendação: validar as com contradição primeiro, porque são as que podem "
                        "estar ensinando errado." % len(fila))
    if escorregou:
        decisoes.append("**%d prioridade(s) escorregando.** Opções: cortar, quebrar menor ou mudar de dono. "
                        "Recomendação: decidir no próximo plano do dia." % len(escorregou))
    if recorrentes:
        decisoes.append("**%d achado(s) do curador repetido(s) %d vezes ou mais.** Opções: corrigir, ou "
                        "registrar em `conhecimento/decisoes/` que a regra muda. Recomendação: levar à "
                        "`revisar-sistema`." % (len(recorrentes), teto))
    p += ["## Decisões para o usuário", ""]
    p += ["- %s" % d for d in decisoes] if decisoes else ["Nenhuma decisão pendente nesta semana."]
    p += ["", "<!-- numeros: %s -->" % json.dumps(numeros, sort_keys=True)]
    return pasta, "\n".join(p) + "\n"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    dia = argv[0] if argv else datetime.now().strftime("%Y-%m-%d")
    try:
        datetime.strptime(dia, "%Y-%m-%d")
    except ValueError:
        print("Data no formato AAAA-MM-DD, por exemplo 2026-03-09.")
        return 2
    r = plano_dia.raiz()
    pasta, texto = montar(r, dia)
    rel = "%s/%s-semanal.md" % (pasta, dia)
    caminho = os.path.join(r, *rel.split("/"))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)
    print("Revisão semanal gravada em %s." % rel)
    return 0


if __name__ == "__main__":
    sys.exit(main())
