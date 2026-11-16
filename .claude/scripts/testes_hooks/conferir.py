#!/usr/bin/env python3
"""Bateria de teste dos hooks: prova que cada um bloqueia o que deve e libera o que deve.

Chama cada hook do jeito que o Claude Code chama, com o JSON do evento pela entrada padrao e o
CLAUDE_PROJECT_DIR apontando para um caderno de mentira numa pasta temporaria. Nada no caderno
de verdade e lido nem escrito, entao a bateria pode rodar a qualquer hora, inclusive pelo
verificar.cmd, que so le.

    python .claude/scripts/testes_hooks/conferir.py          todos os casos
    python .claude/scripts/testes_hooks/conferir.py -v       mostra a saida de quem falhar

O que fica de fora de proposito: a permissao do settings.json e aplicada pelo proprio Claude
Code, e nao por script, entao a bateria confere que as regras estao escritas, e nao que elas
seguram. E o pre-commit precisa do git; sem ele, os casos dele aparecem como PULOU.

Sai com 1 se algum caso falhar.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", "..", ".."))
HOOKS = os.path.join(RAIZ, ".claude", "hooks")
VERBOSO = "-v" in sys.argv

HOJE = datetime.now().strftime("%Y-%m-%d")
RESULTADOS = []


# --- apoio ----------------------------------------------------------------------------------

def ambiente(raiz):
    env = dict(os.environ)
    env["CLAUDE_PROJECT_DIR"] = raiz
    env["PYTHONDONTWRITEBYTECODE"] = "1"  # nao deixar __pycache__ na pasta dos hooks
    env["PYTHONIOENCODING"] = "utf-8"
    env.pop("CADERNO_REPO_TRABALHO", None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def hook(nome, payload, raiz, bruto=None):
    entrada = bruto if bruto is not None else json.dumps(payload)
    r = subprocess.run([sys.executable, "-B", os.path.join(HOOKS, nome)], input=entrada.encode("utf-8"),
                       capture_output=True, env=ambiente(raiz), timeout=60, cwd=raiz)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def caso(nome, ok, detalhe=""):
    RESULTADOS.append((nome, "OK" if ok else "FALHOU", detalhe))


def pulou(nome, motivo):
    RESULTADOS.append((nome, "PULOU", motivo))


def escrever(raiz, rel, texto=""):
    caminho = os.path.join(raiz, rel.replace("/", os.sep))
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with io.open(caminho, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(texto)
    return caminho


def config(raiz, dados, local=False):
    escrever(raiz, "sistema/%s" % ("config.local.json" if local else "config.json"),
             json.dumps(dados, ensure_ascii=False))


def log_do_dia(raiz):
    caminho = os.path.join(raiz, "local", ".log", HOJE + ".jsonl")
    if not os.path.exists(caminho):
        return []
    with io.open(caminho, encoding="utf-8") as fh:
        return [json.loads(l) for l in fh if l.strip()]


def caderno():
    raiz = tempfile.mkdtemp(prefix="teste-hooks-")
    for pasta in ("demandas/TSK_tasks-sprint", "diario", "conhecimento", "gerencial"):
        os.makedirs(os.path.join(raiz, pasta.replace("/", os.sep)), exist_ok=True)
    return raiz


def tem_git():
    try:
        return subprocess.run(["git", "--version"], capture_output=True, timeout=10).returncode == 0
    except Exception:
        return False


def git(cwd, *args, check=True):
    r = subprocess.run(["git"] + list(args), cwd=cwd, capture_output=True, text=True, timeout=60,
                       env=dict(os.environ, GIT_TERMINAL_PROMPT="0"))
    if check and r.returncode != 0:
        raise RuntimeError("git %s: %s" % (" ".join(args), r.stderr.strip()))
    return r


def git_identidade(cwd):
    git(cwd, "config", "user.email", "teste@exemplo.com")
    git(cwd, "config", "user.name", "Teste")
    git(cwd, "config", "commit.gpgsign", "false")


# --- log_acao.py -----------------------------------------------------------------------------

def testes_log_acao():
    raiz = caderno()
    try:
        alvo = escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-1_exemplo/contexto.md", "# x\n")
        hook("log_acao.py", {"tool_name": "Write", "session_id": "abc12345", "cwd": raiz,
                             "tool_input": {"file_path": alvo, "content": "# x\n"}}, raiz)
        linhas = log_do_dia(raiz)
        caso("log_acao: Write em demanda vira linha com demanda e etapa",
             len(linhas) == 1 and linhas[0].get("demanda") == "DEM_TSK-1_exemplo"
             and linhas[0].get("etapa") == "analise", str(linhas))

        velho = escrever(raiz, "conhecimento/runbooks/antigo.md", "x\n")
        antes = time.time() - 3600
        os.utime(velho, (antes, antes))
        hook("log_acao.py", {"tool_name": "Bash", "cwd": raiz,
                             "tool_input": {"command": "cat conhecimento/runbooks/antigo.md > /dev/null && cp a conhecimento/runbooks/antigo.md"}}, raiz)
        caso("log_acao: comando que só cita caminho antigo não vira escrita",
             len(log_do_dia(raiz)) == 1, str(log_do_dia(raiz)))

        escrever(raiz, "conhecimento/runbooks/novo.md", "y\n")
        hook("log_acao.py", {"tool_name": "Bash", "cwd": raiz,
                             "tool_input": {"command": "echo y > conhecimento/runbooks/novo.md"}}, raiz)
        caso("log_acao: redirecionamento de shell com arquivo recém-escrito entra no log",
             any(l.get("arquivo") == "conhecimento/runbooks/novo.md" for l in log_do_dia(raiz)))

        bruto = escrever(raiz, "local/.log/rascunho.md", "z\n")
        n = len(log_do_dia(raiz))
        hook("log_acao.py", {"tool_name": "Write", "cwd": raiz,
                             "tool_input": {"file_path": bruto, "content": "z"}}, raiz)
        caso("log_acao: escrita dentro do log bruto (local/.log) fica de fora", len(log_do_dia(raiz)) == n)

        fech = escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-2_antiga/fechamento.md",
                        "# Fechamento\n\n**Entrega:** 02-01-2026\n")
        hook("log_acao.py", {"tool_name": "Write", "cwd": raiz,
                             "tool_input": {"file_path": fech, "content": ""}}, raiz)
        ultima = log_do_dia(raiz)[-1]
        caso("log_acao: fechamento com entrega antiga sai marcado como retroativo",
             ultima.get("entrega_declarada") == "02-01-2026" and ultima.get("retroativo") is True, str(ultima))

        codigo, _, _ = hook("log_acao.py", None, raiz, bruto="isto nao e json")
        caso("log_acao: entrada inválida não derruba (sai 0)", codigo == 0)

        config(raiz, {"registro": {"extensoes": [".md"]}})
        script = escrever(raiz, "conhecimento/gerador.py", "print(1)\n")
        n = len(log_do_dia(raiz))
        hook("log_acao.py", {"tool_name": "Bash", "cwd": raiz,
                             "tool_input": {"command": "echo 'print(1)' > conhecimento/gerador.py"}}, raiz)
        caso("log_acao: extensões do shell vêm do config (.py fora quando a lista só tem .md)",
             len(log_do_dia(raiz)) == n)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- cobrar_diario.py ------------------------------------------------------------------------

def log_com_escritas(raiz, quantas, sessao="sessao01"):
    linhas = [json.dumps({"hora": "10:00", "acao": "editou", "repo": "caderno",
                          "arquivo": "demandas/TSK_tasks-sprint/DEM_TSK-1/x%d.md" % i,
                          "area": "demandas", "demanda": "DEM_TSK-1", "sessao": sessao})
              for i in range(quantas)]
    escrever(raiz, "local/.log/%s.jsonl" % HOJE, "\n".join(linhas) + "\n")


def testes_cobrar_diario():
    raiz = caderno()
    try:
        log_com_escritas(raiz, 3)
        payload = {"session_id": "sessao01xyz", "cwd": raiz}
        codigo, _, erro = hook("cobrar_diario.py", payload, raiz)
        caso("cobrar_diario: trabalho feito e diário vazio bloqueia (sai 2)",
             codigo == 2 and "REGISTRO PENDENTE" in erro, "codigo=%s" % codigo)
        codigo, _, _ = hook("cobrar_diario.py", payload, raiz)
        caso("cobrar_diario: cobra uma vez só por sessão", codigo == 0, "codigo=%s" % codigo)
        codigo, _, _ = hook("cobrar_diario.py", {"session_id": "outra999", "cwd": raiz,
                                                  "stop_hook_active": True}, raiz)
        caso("cobrar_diario: não insiste dentro do ciclo que ele mesmo abriu", codigo == 0)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    raiz = caderno()
    try:
        log_com_escritas(raiz, 3)
        escrever(raiz, "diario/%s.md" % HOJE, "## Dia\n")
        codigo, _, _ = hook("cobrar_diario.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        caso("cobrar_diario: diário escrito hoje libera", codigo == 0)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    raiz = caderno()
    try:
        log_com_escritas(raiz, 2)
        codigo, _, _ = hook("cobrar_diario.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        caso("cobrar_diario: abaixo do mínimo de escritas libera", codigo == 0)
        log_com_escritas(raiz, 5)
        config(raiz, {"cobranca_diario": {"ligada": False}})
        codigo, _, _ = hook("cobrar_diario.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        caso("cobrar_diario: desligado no config libera", codigo == 0)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- abrir_dia.py ----------------------------------------------------------------------------

def contexto_de(saida):
    try:
        return json.loads(saida)["hookSpecificOutput"]["additionalContext"]
    except Exception:
        return ""


def testes_abrir_dia():
    raiz = caderno()
    try:
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-10_aberta/solicitacao.md", "# DEM_TSK-10 | aberta\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-11_fechada/solicitacao.md", "# x\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-11_fechada/fechamento.md", "# x\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-12_parada/solicitacao.md", "# x\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-12_parada/ARQUIVADO.md", "motivo\n")
        codigo, saida, _ = hook("abrir_dia.py", {"cwd": raiz}, raiz)
        ctx = contexto_de(saida)
        caso("abrir_dia: devolve JSON com a demanda aberta e sem a fechada",
             codigo == 0 and "DEM_TSK-10_aberta" in ctx and "DEM_TSK-11" not in ctx, ctx[:200])
        caso("abrir_dia: demanda com ARQUIVADO.md sai da cobrança", "Arquivadas" in ctx and "DEM_TSK-12" not in ctx)
        caso("abrir_dia: grava o PAINEL.md", os.path.isfile(os.path.join(raiz, "PAINEL.md")))

        os.remove(os.path.join(raiz, "PAINEL.md"))
        config(raiz, {"abertura": {"gravar_painel": False}})
        hook("abrir_dia.py", {"cwd": raiz}, raiz)
        caso("abrir_dia: gravar_painel false no config não grava o painel",
             not os.path.exists(os.path.join(raiz, "PAINEL.md")))

        codigo, _, _ = hook("abrir_dia.py", None, raiz, bruto="")
        caso("abrir_dia: entrada vazia não derruba (sai 0)", codigo == 0)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    if not tem_git():
        pulou("abrir_dia: git pull --ff-only", "git não encontrado")
        return
    base = tempfile.mkdtemp(prefix="teste-pull-")
    try:
        remoto = os.path.join(base, "remoto.git")
        git(base, "init", "-q", "--bare", remoto)
        a, b = os.path.join(base, "a"), os.path.join(base, "b")
        git(base, "clone", "-q", remoto, a)
        git_identidade(a)
        escrever(a, "demandas/LEIA-ME.md", "x\n")
        git(a, "add", "demandas/LEIA-ME.md")
        git(a, "commit", "-q", "-m", "um")
        git(a, "push", "-q", "origin", "HEAD")
        git(base, "clone", "-q", remoto, b)
        escrever(a, "novo.md", "y\n")
        git(a, "add", "novo.md")
        git(a, "commit", "-q", "-m", "dois")
        git(a, "push", "-q")

        config(b, {"abertura": {"git_pull": False}})
        _, saida, _ = hook("abrir_dia.py", {"cwd": b}, b)
        caso("abrir_dia: git_pull false no config não puxa", "commit(s) novo(s)" not in contexto_de(saida)
             and not os.path.exists(os.path.join(b, "novo.md")))

        os.remove(os.path.join(b, "sistema", "config.json"))
        codigo, saida, _ = hook("abrir_dia.py", {"cwd": b}, b)
        caso("abrir_dia: com remoto e commit novo, faz pull fast-forward e avisa",
             codigo == 0 and "1 commit(s) novo(s)" in contexto_de(saida)
             and os.path.exists(os.path.join(b, "novo.md")), contexto_de(saida)[:200])

        git(b, "remote", "set-url", "origin", os.path.join(base, "nao-existe.git"))
        inicio = time.time()
        codigo, saida, _ = hook("abrir_dia.py", {"cwd": b}, b)
        caso("abrir_dia: pull que falha vira aviso curto e a sessão abre (sai 0)",
             codigo == 0 and "não passou" in contexto_de(saida) and time.time() - inicio < 30,
             contexto_de(saida)[:200])
    except Exception as erro:
        caso("abrir_dia: git pull --ff-only (montagem do teste)", False, str(erro))
    finally:
        shutil.rmtree(base, ignore_errors=True)


# --- sonda de parada, fila do bau e painel (abrir_dia.py com _ritmo.py) -------------------------

def envelhecer(raiz, rel_pasta, dias):
    """Recua a data de modificacao de todo arquivo da pasta, para simular demanda parada."""
    antes = time.time() - dias * 86400
    for atual, _, arquivos in os.walk(os.path.join(raiz, rel_pasta.replace("/", os.sep))):
        for arq in arquivos:
            os.utime(os.path.join(atual, arq), (antes, antes))


def testes_sonda_e_fila():
    raiz = caderno()
    try:
        config(raiz, {"abertura": {"git_pull": False}})
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-20_recente/solicitacao.md", "# DEM_TSK-20 | recente\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-21_parada/solicitacao.md", "# DEM_TSK-21 | parada\n")
        envelhecer(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-21_parada", 9)
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-22_no-log/solicitacao.md", "# DEM_TSK-22 | no log\n")
        envelhecer(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-22_no-log", 9)
        escrever(raiz, "local/.log/%s.jsonl" % HOJE, json.dumps(
            {"hora": "09:00", "acao": "Write", "arquivo": "demandas/TSK_tasks-sprint/DEM_TSK-22_no-log/x.md",
             "demanda": "DEM_TSK-22_no-log", "repo": "caderno"}) + "\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-23_espera/solicitacao.md", "# x\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-23_espera/AGUARDANDO.md",
                 "---\nquem: área de exemplo\ndesde: 2026-01-05\n---\n")
        envelhecer(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-23_espera", 9)

        escrever(raiz, "conhecimento/runbooks/carga-noturna.md",
                 "---\nstatus: pendente\ncapturado: 2026-03-02\norigem: conversa\n"
                 "contradiz: \"[[carga-antiga]]\"\n---\n\n# Carga\n")
        escrever(raiz, "conhecimento/runbooks/carga-antiga.md", "---\nstatus: validado\n---\n\n# Antiga\n")
        escrever(raiz, "conhecimento/referencias/sem-status.md", "# Nota antiga sem frontmatter\n")

        codigo, saida, _ = hook("abrir_dia.py", {"cwd": raiz}, raiz)
        ctx = contexto_de(saida)
        linha = [l for l in ctx.splitlines() if "Paradas" in l]
        caso("sonda: demanda sem escrita há mais de N dias aparece na abertura",
             codigo == 0 and bool(linha) and "TSK-21 (9 dias)" in linha[0], ctx[:400])
        caso("sonda: escrita no log de hoje tira a demanda da lista, mesmo com arquivo velho",
             bool(linha) and "TSK-22" not in linha[0] and "TSK-20" not in linha[0], ctx[:400])
        caso("sonda: demanda em espera de terceiro fica fora da sonda", bool(linha) and "TSK-23" not in linha[0])
        caso("fila do baú: nota pendente aparece na abertura, com a contradição contada",
             "conhecimento/runbooks/carga-noturna.md" in ctx and "1 com contradicao" in ctx
             and "carga-antiga.md" not in ctx and "sem-status" not in ctx, ctx[:600])
        painel = io.open(os.path.join(raiz, "PAINEL.md"), encoding="utf-8").read()
        caso("painel: markdown gerado pelo hook mostra a fila e a sonda, sem Dataview",
             "Fila de validação do baú" in painel and "carga-noturna" in painel
             and "Paradas há 5 dias ou mais" in painel and "dataview" not in painel.lower(), painel[:300])

        config(raiz, {"abertura": {"git_pull": False, "dias_para_parada": 0}})
        _, saida, _ = hook("abrir_dia.py", {"cwd": raiz}, raiz)
        caso("sonda: abertura.dias_para_parada 0 no config desliga a sonda",
             "Paradas" not in contexto_de(saida) and "carga-noturna" in contexto_de(saida))
        config(raiz, {"abertura": {"git_pull": False, "dias_para_parada": 12}})
        _, saida, _ = hook("abrir_dia.py", {"cwd": raiz}, raiz)
        caso("sonda: o limite de dias vem do config", "Paradas" not in contexto_de(saida))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    plugins = io.open(os.path.join(RAIZ, ".obsidian", "community-plugins.json"), encoding="utf-8").read()
    caso("painel: o caderno não depende de Dataview (sem plugin de comunidade nem Home em dataviewjs)",
         "dataview" not in plugins.lower() and not os.path.exists(os.path.join(RAIZ, "sistema", "dashboards")))


# --- plano do dia e briefing (plano_dia.py e briefing.py) ---------------------------------------

def dia_relativo(dias):
    return (datetime.now() + timedelta(days=dias)).strftime("%Y-%m-%d")


def plano(raiz, dia, itens, extra=""):
    corpo = "".join("%d. %s\n" % (i + 1, t) for i, t in enumerate(itens))
    escrever(raiz, "gerencial/dia/%s.md" % dia, "---\ntipo: dia\n---\n\n## Hoje\n%s\n## Fica de fora\n"
             "- TSK-77 fica para amanhã\n%s" % (corpo, extra))


def testes_plano_e_briefing():
    raiz = caderno()
    try:
        config(raiz, {"abertura": {"git_pull": False}})
        plano(raiz, dia_relativo(-3), ["**TSK-30 ajustar a carga.** Motivo do dia três."])
        plano(raiz, dia_relativo(-2), ["**TSK-30 ajustar a carga.** Outro motivo.",
                                       "**TSK-31 publicar a página.** Motivo.",
                                       "**Revisar o glossário de vendas.** Pedido da área."])
        plano(raiz, dia_relativo(-1), ["**TSK-30 ajustar a carga (de novo).** Ainda falta.",
                                       "**TSK-31 publicar a página.** Motivo.",
                                       "**Revisar o glossário de vendas.** Motivo diferente."])
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-30_carga/solicitacao.md",
                 "# TSK-30 | carga\n\n**Prazo:** %s\n" % (datetime.now() + timedelta(days=2)).strftime("%d-%m-%Y"))
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-31_pagina/solicitacao.md", "# x\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-31_pagina/fechamento.md", "**Entrega:** 01-01-2026\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-32_sprint/solicitacao.md",
                 "# TSK-32 | sprint\n\n**Sprint:** SPRINT_1 - JAN/26\n")
        envelhecer(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-32_sprint", 9)

        codigo, saida, _ = script("plano_dia.py", [HOJE], raiz)
        caso("plano_dia: conta as vezes seguidas e avisa que a terceira volta vira pergunta",
             codigo == 0 and "TSK-30" in saida and "| 3ª vez seguida | 4ª vez seguida: vira pergunta" in saida,
             saida[:600])
        caso("plano_dia: prioridade sem código é reconhecida pelo trecho em negrito",
             "glossário de vendas.** Motivo diferente. | 2ª vez seguida |" in saida, saida[:600])
        caso("plano_dia: prioridade de demanda fechada não conta como escorregada",
             "demanda fechada, não volta" in saida, saida[:600])

        plano(raiz, HOJE, ["**TSK-30 ajustar a carga.** Hoje sai.", "**TSK-33 conferir a base.** Novo.",
                           "**Escrever o resumo.** Novo."],
              "\n## Daily\n\n```\n\U0001F3AF *Hoje*\n• Painel | outra coisa | TSK-99\n```\n")
        codigo, saida, _ = script("plano_dia.py", [HOJE], raiz)
        caso("plano_dia: no plano de hoje o contador conta hoje e marca o que vira pergunta",
             "4ª vez seguida, vira pergunta" in saida and "TSK-33 conferir a base.** Novo. | 1ª vez seguida |" in saida,
             saida[-500:])
        codigo, saida, _ = script("fechar_dia.py", [HOJE], raiz)
        caso("fechar_dia: lê a seção Hoje do plano e ignora o bloco da daily no mesmo arquivo",
             "TSK-30" in saida and "TSK-99" not in saida, saida[:500])

        config(raiz, {"abertura": {"git_pull": False}, "ritmo": {"prioridades_max": 2}})
        _, saida, _ = script("plano_dia.py", [HOJE], raiz)
        caso("plano_dia: ritmo.prioridades_max do config acusa plano acima do teto",
             "3 prioridades, acima do teto de 2" in saida, saida[-300:])

        semana = datetime.now().strftime("%G-W%V")
        escrever(raiz, "gerencial/semana/%s/plano-semana.md" % semana,
                 "| Dia | Data | Frente | Tarefa | Tipo |\n|---|---|---|---|---|\n"
                 "| Seg | %s | BI-001 | .02 Mapa do painel | epico |\n" % datetime.now().strftime("%d/%m"))
        _, saida, _ = script("plano_dia.py", [HOJE], raiz)
        caso("plano_dia: grade semanal desligada por padrão não entra", "Grade da semana" not in saida)
        config(raiz, {"abertura": {"git_pull": False}, "ritmo": {"grade_semanal": True}})
        _, saida, _ = script("plano_dia.py", [HOJE], raiz)
        caso("plano_dia: ritmo.grade_semanal ligado traz a linha do dia da grade",
             "Grade da semana" in saida and ".02 Mapa do painel" in saida, saida[-300:])
        config(raiz, {"abertura": {"git_pull": False}})

        escrever(raiz, "diario/%s.md" % dia_relativo(-1),
                 "---\nfechado: true\n---\n\n## Fechamento\n\nPlanejei três, fechei um.\n\n"
                 "### Amanhã\n\nComeçar pela TSK-30 conferindo a carga de teste.\n")
        escrever(raiz, "conhecimento/decisoes/carga-em-lote.md",
                 "---\nstatus: pendente\ncapturado: 2026-03-02\n---\n\n# Carga\n")
        codigo, saida, _ = script("briefing.py", [HOJE, "--gravar"], raiz)
        gravado = os.path.join(raiz, "gerencial", "briefing", HOJE + ".md")
        caso("briefing: prazo da solicitação e fim de sprint aparecem, o vencido também",
             codigo == 0 and "| TSK-30 |" in saida and "faltam 2 dias" in saida
             and "| TSK-32 | 15-01-2026 | vencido" in saida, saida[:800])
        caso("briefing: traz o próximo passo do último fechamento",
             "Começar pela TSK-30 conferindo" in saida, saida[:800])
        caso("briefing: mostra o contador do que escorregou",
             "## Escorregou" in saida and "4ª vez seguida: vira pergunta" in saida, saida)
        caso("briefing: mostra a fila do baú e a sonda de parada",
             "conhecimento/decisoes/carga-em-lote.md" in saida and "## Paradas" in saida
             and "TSK-32 (9 dias)" in saida, saida)
        caso("briefing: não prioriza e grava em gerencial/briefing/",
             os.path.isfile(gravado) and "só descreve" in saida, saida[:300])

        config(raiz, {"abertura": {"git_pull": False}, "ritmo": {"pasta_briefing": "gerencial/abertura"}})
        script("briefing.py", [HOJE, "--gravar"], raiz)
        caso("briefing: ritmo.pasta_briefing do config muda o destino",
             os.path.isfile(os.path.join(raiz, "gerencial", "abertura", HOJE + ".md")))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- manutencao: achados_curador.py e revisao_semanal.py -----------------------------------------

PARECER = ("O caderno está quase em ordem.\n\n| Achado | Onde | Classe | Gravidade | Correção |\n"
           "|---|---|---|---|---|\n%s\n")
LINHA_VINCULO = "| wikilink sem destino | `conhecimento/runbooks/carga.md:12` | vinculo | quebra | apontar para a nota certa |"
LINHA_NOME = "| nome fora do padrão | `conhecimento/referencias/Nota Solta.md` | nome | dívida | renomear em kebab-case |"


def contagem_curador(raiz):
    caminho = os.path.join(raiz, ".claude", "agent-memory", "curador", "achados-recorrentes.md")
    return io.open(caminho, encoding="utf-8").read() if os.path.isfile(caminho) else ""


def testes_curador_e_revisao():
    raiz = caderno()
    try:
        d1, d2, d3 = "2026-03-02", "2026-03-09", "2026-03-16"
        dois = (PARECER % "\n".join([LINHA_VINCULO, LINHA_NOME])).encode("utf-8")
        codigo, saida, _ = script("achados_curador.py", ["registrar", d1], raiz, dois)
        caso("curador: tabela com classe registra a contagem na memória do curador",
             codigo == 0 and "| vinculo | conhecimento/runbooks/carga.md | wikilink sem destino | 1 |"
             in contagem_curador(raiz), saida + contagem_curador(raiz))
        script("achados_curador.py", ["registrar", d1], raiz, dois)
        caso("curador: registrar a mesma revisão de novo não soma",
             "| 1 | %s | %s |" % (d1, d1) in contagem_curador(raiz) and "| 2 |" not in contagem_curador(raiz),
             contagem_curador(raiz))
        script("achados_curador.py", ["registrar", d2], raiz, dois)
        codigo, saida, _ = script("achados_curador.py", ["registrar", d3], raiz,
                                  (PARECER % LINHA_VINCULO).encode("utf-8"))
        caso("curador: achado repetido três revisões seguidas vira decisão",
             "Viram decisão" in saida and "vinculo em `conhecimento/runbooks/carga.md`" in saida
             and "conhecimento/decisoes/" in saida, saida)
        caso("curador: achado que não volta saiu da contagem (foi corrigido)",
             "## Saíram" in saida and "nome em `conhecimento/referencias/Nota Solta.md`" in saida
             and "Nota Solta" not in contagem_curador(raiz), saida)
        antes = contagem_curador(raiz)
        codigo, saida, _ = script("achados_curador.py", ["registrar", "2026-03-23"], raiz,
                                  (PARECER % "| x | `conhecimento/a.md` | bagunça | ruído | y |").encode("utf-8"))
        caso("curador: classe fora da lista é recusada e nada é gravado",
             codigo == 2 and "Classe fora da lista" in saida and contagem_curador(raiz) == antes, saida)

        outra = caderno()
        try:
            config(outra, {"revisao": {"repeticoes_para_decisao": 2}})
            script("achados_curador.py", ["registrar", d1], outra, dois)
            _, saida, _ = script("achados_curador.py", ["registrar", d2], outra, dois)
            caso("curador: revisao.repeticoes_para_decisao do config muda o limite",
                 "Viram decisão (2 revisões" in saida, saida)
        finally:
            shutil.rmtree(outra, ignore_errors=True)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    raiz = caderno()
    try:
        escrever(raiz, "CLAUDE.md", "# Teste\n")
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-40_carga/solicitacao.md", "# TSK-40 | carga\n")
        envelhecer(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-40_carga", 9)
        escrever(raiz, "conhecimento/runbooks/carga.md",
                 "---\nstatus: pendente\ncapturado: 2026-03-02\n---\n\n# Carga\n\nVer [[nota-que-sumiu]].\n")
        escrever(raiz, "gerencial/dia/%s.md" % HOJE, "## Hoje\n1. **TSK-40 carga.** Motivo.\n")
        escrever(raiz, "diario/%s.md" % HOJE, "# Dia\n\nNarrativa.\n")
        escrever(raiz, "gerencial/revisao/2026-01-05-semanal.md",
                 "# Antiga\n\n<!-- numeros: {\"abertas\": 7, \"fila\": 0} -->\n")

        def retrato():
            fotos = {}
            for atual, _, arquivos in os.walk(raiz):
                for arq in arquivos:
                    caminho = os.path.join(atual, arq)
                    with io.open(caminho, "rb") as fh:
                        fotos[os.path.relpath(caminho, raiz).replace("\\", "/")] = (
                            os.path.getmtime(caminho), fh.read())
            return fotos

        antes = retrato()
        codigo, saida, erro = script("revisao_semanal.py", [HOJE], raiz)
        depois = retrato()
        relatorio = "gerencial/revisao/%s-semanal.md" % HOJE
        novos = sorted(set(depois) - set(antes))
        mudados = sorted(k for k in antes if k in depois and depois[k] != antes[k])
        sumidos = sorted(set(antes) - set(depois))
        caso("revisão semanal: grava só o relatório e não altera, move nem apaga nenhum outro arquivo",
             codigo == 0 and novos == [relatorio] and not mudados and not sumidos,
             "novos=%s mudados=%s sumidos=%s %s" % (novos, mudados, sumidos, erro[-300:]))
        texto = depois.get(relatorio, (0, b""))[1].decode("utf-8", "replace")
        caso("revisão semanal: compara com o relatório anterior e conta o que a abertura conta",
             "Em 05-01-2026" in texto and "| Demandas abertas | 1 | 7 |" in texto
             and "| Notas do baú esperando validação | 1 | 0 |" in texto, texto[:900])
        caso("revisão semanal: wikilink quebrado e decisões com opção e recomendação entram no relatório",
             "nota-que-sumiu" in texto and "## Decisões para o usuário" in texto and "Recomendação:" in texto,
             texto[-900:])
        config(raiz, {"revisao": {"pasta": "gerencial/manutencao"}})
        script("revisao_semanal.py", [HOJE], raiz)
        caso("revisão semanal: revisao.pasta do config muda o destino",
             os.path.isfile(os.path.join(raiz, "gerencial", "manutencao", HOJE + "-semanal.md")))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- guarda_instrucao.py ---------------------------------------------------------------------

def transcript(raiz, texto):
    linha = {"type": "assistant", "message": {"content": [{"type": "text", "text": texto}]}}
    return escrever(raiz, "transcript.jsonl", json.dumps(linha) + "\n")


def testes_guarda_instrucao():
    raiz = caderno()
    try:
        escrever(raiz, "demandas/TSK_tasks-sprint/DEM_TSK-3/material/fundo.png", "png")
        tabela = ("| # | Passo | Onde |\n|---|---|---|\n"
                  "| 1 | Exporte a imagem de fundo | `demandas/TSK_tasks-sprint/DEM_TSK-3/material/fundo.png` |\n")
        payload = {"session_id": "s1", "cwd": raiz, "transcript_path": transcript(raiz, tabela)}
        codigo, _, erro = hook("guarda_instrucao.py", payload, raiz)
        caso("guarda_instrucao: tabela de passos pedindo artefato que já existe bloqueia (sai 2)",
             codigo == 2 and "JA EXISTEM" in erro, "codigo=%s" % codigo)

        tabela2 = tabela.replace("fundo.png", "outro.png")
        payload = {"session_id": "s1", "cwd": raiz, "transcript_path": transcript(raiz, tabela2)}
        codigo, _, _ = hook("guarda_instrucao.py", payload, raiz)
        caso("guarda_instrucao: artefato que não existe libera", codigo == 0)

        payload = {"session_id": "s1", "cwd": raiz, "transcript_path": transcript(raiz, "Pronto, feito.")}
        codigo, _, _ = hook("guarda_instrucao.py", payload, raiz)
        caso("guarda_instrucao: resposta sem tabela libera", codigo == 0)

        payload = {"session_id": "s2", "cwd": raiz, "stop_hook_active": True,
                   "transcript_path": transcript(raiz, tabela)}
        codigo, _, _ = hook("guarda_instrucao.py", payload, raiz)
        caso("guarda_instrucao: não insiste dentro do ciclo que ele mesmo abriu", codigo == 0)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- valida_pbir.py --------------------------------------------------------------------------

def testes_valida_pbir():
    raiz = caderno()
    try:
        relatorio = os.path.join(raiz, "dash", "Vendas.Report")
        escrever(raiz, "dash/Vendas.Report/definition/pages/pages.json",
                 json.dumps({"pageOrder": ["pagina_que_sumiu"]}))
        alvo = os.path.join(relatorio, "definition", "pages", "pages.json")
        payload = {"tool_name": "Write", "cwd": raiz, "tool_input": {"file_path": alvo}}
        codigo, _, erro = hook("valida_pbir.py", payload, raiz)
        caso("valida_pbir: página na ordem que não existe em pasta bloqueia (sai 2)",
             codigo == 2 and "pagina_que_sumiu" in erro, "codigo=%s" % codigo)

        nota = escrever(raiz, "conhecimento/nota.md", "x")
        codigo, _, _ = hook("valida_pbir.py", {"tool_name": "Write", "cwd": raiz,
                                               "tool_input": {"file_path": nota}}, raiz)
        caso("valida_pbir: escrita fora de .Report libera", codigo == 0)

        def medida(expressao):
            return {"hook_event_name": "PreToolUse", "cwd": raiz,
                    "tool_name": "mcp__powerbi-modeling-mcp__measure_operations",
                    "tool_input": {"request": {"operation": "create", "definitions": [
                        {"name": "Total", "tableName": "Fato", "expression": expressao}]}}}
        codigo, _, erro = hook("valida_formatacao.py", medida("sum(Fato[Valor])/sum(Fato[Qtd])"), raiz)
        caso("valida_formatacao: DAX fora do padrão indo para o modelo bloqueia (sai 2)",
             codigo == 2 and "DAX-01" in erro, "codigo=%s" % codigo)
        codigo, _, _ = hook("valida_formatacao.py", medida("DIVIDE ( SUM ( Fato[Valor] ), SUM ( Fato[Qtd] ) )"), raiz)
        caso("valida_formatacao: DAX no padrão libera", codigo == 0, "codigo=%s" % codigo)

        config(raiz, {"frentes": {"powerbi": False}})
        codigo, _, _ = hook("valida_pbir.py", payload, raiz)
        caso("valida_pbir: frente Power BI desligada no config libera", codigo == 0)
        codigo, _, _ = hook("valida_formatacao.py", medida("sum(Fato[Valor])/sum(Fato[Qtd])"), raiz)
        caso("valida_formatacao: frente Power BI desligada no config libera", codigo == 0)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- .githooks/pre-commit --------------------------------------------------------------------

def testes_pre_commit():
    if not tem_git():
        pulou("pre-commit: trava de segredo", "git não encontrado")
        return
    base = tempfile.mkdtemp(prefix="teste-precommit-")
    try:
        git(base, "init", "-q")
        git_identidade(base)
        git(base, "config", "core.hooksPath", os.path.join(RAIZ, ".githooks").replace("\\", "/"))

        def tentar(nome, texto):
            escrever(base, nome, texto)
            git(base, "add", nome)
            r = git(base, "commit", "-q", "-m", "teste", check=False)
            if r.returncode != 0:
                git(base, "reset", "-q", check=False)
            return r.returncode

        caso("pre-commit: senha literal entre aspas bloqueia o commit",
             tentar("config.py", 'senha = "abc123def456"\n') != 0)  # allowlist-secret (caso de teste)
        caso("pre-commit: placeholder <SECRET> passa",
             tentar("config2.py", 'senha = "<SECRET>"\n') == 0)
        caso("pre-commit: leitura de cofre passa",
             tentar("config3.py", 'secret = client.get_secret("nome")\n') == 0)
        caso("pre-commit: linha marcada como exemplo passa",
             tentar("doc.md", 'token = "abc123"  # allowlist-secret\n') == 0)
        caso("pre-commit: CPF válido nas linhas adicionadas bloqueia",
             tentar("cadastro.md", "CPF " + cpf_de_teste() + "\n") != 0)
        caso("pre-commit: e-mail de domínio de exemplo passa",
             tentar("contato.md", "Fale com " + EMAIL_EXEMPLO + "\n") == 0)
        caso("pre-commit: e-mail de terceiro bloqueia",
             tentar("contato2.md", "Fale com " + EMAIL_TERCEIRO + "\n") != 0)

        def forcar(nome, texto):
            escrever(base, nome, texto)
            git(base, "add", "-f", nome)
            r = git(base, "commit", "-q", "-m", "teste", check=False)
            if r.returncode != 0:
                git(base, "reset", "-q", check=False)
            return r.returncode

        caso("pre-commit: arquivo de local/ forçado no staging bloqueia",
             forcar("local/extracao.md", "nada sensível\n") != 0)
        caso("pre-commit: LEIA-ME de local/ passa", forcar("local/LEIA-ME.md", "explica a pasta\n") == 0)
        caso("pre-commit: chave .pem no staging bloqueia", forcar("certificado.pem", "x\n") != 0)
    except Exception as erro:
        caso("pre-commit: montagem do teste", False, str(erro))
    finally:
        shutil.rmtree(base, ignore_errors=True)


# --- settings.json e config -------------------------------------------------------------------

def testes_settings_e_config():
    caminho = os.path.join(RAIZ, ".claude", "settings.json")
    try:
        with io.open(caminho, encoding="utf-8") as fh:
            settings = json.load(fh)
    except Exception as erro:
        caso("settings.json: lê como JSON", False, str(erro))
        return
    deny = (settings.get("permissions") or {}).get("deny") or []
    caso("settings.json: nega leitura de .env e de chave",
         "Read(**/.env)" in deny and "Read(**/*.key)" in deny)
    caso("settings.json: nega git push --force e -f, no Bash e no PowerShell",
         all(r in deny for r in ("Bash(git push --force*)", "Bash(git push -f*)",
                                 "PowerShell(git push --force*)", "PowerShell(git push -f*)")))
    caso("settings.json: leitura de local/ liberada (a trava fica na saída)", "Read(local/**)" not in deny)

    faltando = []
    for grupo in (settings.get("hooks") or {}).values():
        for bloco in grupo:
            for h in bloco.get("hooks", []):
                cmd = h.get("command", "")
                if "$CLAUDE_PROJECT_DIR/" in cmd:
                    rel = cmd.split("$CLAUDE_PROJECT_DIR/", 1)[1].split('"', 1)[0]
                    if not os.path.isfile(os.path.join(RAIZ, rel)):
                        faltando.append(rel)
    caso("settings.json: todo hook ligado existe no disco", not faltando, ", ".join(faltando))

    def ligado(evento, nome, ferramentas=()):
        for bloco in (settings.get("hooks") or {}).get(evento, []):
            if any(nome in h.get("command", "") for h in bloco.get("hooks", [])):
                casa = bloco.get("matcher", "")
                return all(f in casa.split("|") for f in ferramentas)
        return False
    caso("settings.json: barreira de escrita ligada antes de Write, Edit, MultiEdit, NotebookEdit, Bash e PowerShell",
         ligado("PreToolUse", "guarda_escrita.py",
                ("Write", "Edit", "MultiEdit", "NotebookEdit", "Bash", "PowerShell")))
    caso("settings.json: avisos dos módulos ligados no SessionStart, ao lado da abertura",
         ligado("SessionStart", "avisos_modulos.py") and ligado("SessionStart", "abrir_dia.py"))
    caso("settings.json: log de pedido no UserPromptSubmit e diário automático no Stop",
         ligado("UserPromptSubmit", "log_pedido.py") and ligado("Stop", "registrar_dia.py"))

    sys.path.insert(0, HOOKS)
    import _config
    raiz = caderno()
    try:
        config(raiz, {"abertura": {"dias_para_esquecida": 10, "git_pull": True}})
        config(raiz, {"abertura": {"dias_para_esquecida": 5}}, local=True)
        cfg = _config.carregar(raiz)
        caso("config: o config.local.json sobrepõe o config.json chave a chave",
             cfg["abertura"]["dias_para_esquecida"] == 5 and cfg["abertura"]["git_pull"] is True
             and cfg["abertura"]["teto_esquecidas_no_painel"] == 8)
        escrever(raiz, "sistema/config.json", "{ quebrado, ")
        cfg = _config.carregar(raiz)
        caso("config: arquivo quebrado não derruba, valem os padrões",
             cfg["abertura"]["dias_para_esquecida"] == 5 and _config.problemas(raiz))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)
    caso("config: o sistema/config.json do caderno está válido", not _config.problemas(RAIZ),
         "; ".join(_config.problemas(RAIZ)))


# --- dados de teste montados em tempo de execucao ----------------------------------------------
# Nenhum segredo, documento ou e-mail de teste aparece literal neste arquivo: tudo e montado
# aqui, para a propria trava de commit nao precisar de excecao.

def cpf_de_teste(base="123456789", valido=True):
    d = [int(c) for c in base]
    for n in (9, 10):
        soma = sum(d[i] * (n + 1 - i) for i in range(n))
        d.append((soma * 10) % 11 % 10)
    if not valido:
        d[-1] = (d[-1] + 1) % 10
    t = "".join(map(str, d))
    return "%s.%s.%s-%s" % (t[:3], t[3:6], t[6:9], t[9:])


ASPAS = '"'
SEGREDO = "senha = " + ASPAS + "abc" + "123def456" + ASPAS
EMAIL_TERCEIRO = "fulano.silva" + "@" + "dominio-qualquer.com.br"
EMAIL_EXEMPLO = "maria" + "@" + "exemplo.com"


def posix(caminho):
    """O caminho do jeito que o Git Bash escreve (/c/Users/...)."""
    caminho = os.path.abspath(caminho).replace("\\", "/")
    if len(caminho) > 1 and caminho[1] == ":":
        return "/" + caminho[0].lower() + caminho[2:]
    return caminho


def barreira(raiz, payload):
    payload.setdefault("cwd", raiz)
    payload.setdefault("session_id", "barreira1")
    codigo, _, erro = hook("guarda_escrita.py", payload, raiz)
    return codigo, erro


def write(raiz, rel, conteudo):
    return {"tool_name": "Write", "tool_input": {"file_path": os.path.join(raiz, rel), "content": conteudo}}


def bash(comando, ferramenta="Bash", sessao="barreira1"):
    return {"tool_name": ferramenta, "session_id": sessao, "tool_input": {"command": comando}}


# --- guarda_escrita.py -------------------------------------------------------------------------

def testes_guarda_escrita():
    raiz = caderno()
    try:
        c, e = barreira(raiz, write(raiz, "conhecimento/nota.md", SEGREDO + "\n"))
        caso("guarda_escrita: segredo literal indo para caminho versionado bloqueia (sai 2)",
             c == 2 and "segredo" in e, "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "local/extracao/nota.md", SEGREDO + "\n"))
        caso("guarda_escrita: o mesmo segredo em local/ passa", c == 0, "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "conhecimento/nota.md", SEGREDO + "  # allowlist-" + "secret\n"))
        caso("guarda_escrita: linha marcada com allowlist-secret passa", c == 0, "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "conhecimento/nota.md", "senha = \"<SECRET>\"\n"))
        caso("guarda_escrita: placeholder <SECRET> passa", c == 0, "codigo=%s" % c)

        c, e = barreira(raiz, write(raiz, "demandas/x.md", "Solicitante CPF " + cpf_de_teste() + "\n"))
        caso("guarda_escrita: CPF com dígito válido em versionado bloqueia",
             c == 2 and "CPF" in e and cpf_de_teste() not in e, "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "demandas/x.md", "Código " + cpf_de_teste(valido=False) + "\n"))
        caso("guarda_escrita: número com cara de CPF e dígito inválido passa", c == 0, "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "demandas/x.md", "Contato: " + EMAIL_EXEMPLO + "\n"))
        caso("guarda_escrita: e-mail de domínio de exemplo passa", c == 0, "codigo=%s" % c)
        c, e = barreira(raiz, write(raiz, "demandas/x.md", "Contato: " + EMAIL_TERCEIRO + "\n"))
        caso("guarda_escrita: e-mail de terceiro em versionado bloqueia", c == 2 and "e-mail" in e,
             "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "demandas/x.md", "Contato: " + EMAIL_TERCEIRO + "  allowlist-pessoal\n"))
        caso("guarda_escrita: linha marcada com allowlist-pessoal passa", c == 0, "codigo=%s" % c)
        c, _ = barreira(raiz, write(raiz, "local/contatos.md", "Contato: " + EMAIL_TERCEIRO + "\n"))
        caso("guarda_escrita: dado pessoal em local/ passa", c == 0, "codigo=%s" % c)

        # shell: Git Bash, heredoc, variavel, PowerShell
        alvo_posix = posix(os.path.join(raiz, "conhecimento", "nota.md"))
        c, _ = barreira(raiz, bash("echo '%s' > %s" % (SEGREDO, alvo_posix)))
        caso("guarda_escrita: caminho estilo Git Bash (/c/...) é reconhecido e bloqueia", c == 2,
             "codigo=%s alvo=%s" % (c, alvo_posix))
        c, _ = barreira(raiz, bash("cat > conhecimento/nota.md <<'EOF'\n%s\nEOF" % SEGREDO))
        caso("guarda_escrita: segredo no corpo de heredoc para versionado bloqueia", c == 2, "codigo=%s" % c)
        c, _ = barreira(raiz, bash("cat > local/tabela.md <<'EOF'\n| a | b > conhecimento/x.md |\nEOF"))
        caso("guarda_escrita: '>' dentro do corpo do heredoc não vira destino", c == 0, "codigo=%s" % c)
        c, _ = barreira(raiz, bash("D=conhecimento; echo '%s' > $D/nota.md" % SEGREDO))
        caso("guarda_escrita: variável atribuída no comando é expandida e bloqueia", c == 2, "codigo=%s" % c)
        c, e = barreira(raiz, bash("echo oi > $PASTA_DE_FORA/nota.md"))
        caso("guarda_escrita: destino com variável não resolvida bloqueia", c == 2 and "variável" in e,
             "codigo=%s" % c)
        c, _ = barreira(raiz, bash("'%s' | Out-File -Encoding utf8 conhecimento/nota.md" % SEGREDO.replace("'", ""),
                                   ferramenta="PowerShell"))
        caso("guarda_escrita: Out-File do PowerShell é destino e bloqueia", c == 2, "codigo=%s" % c)
        c, _ = barreira(raiz, bash("echo 'nada demais' > conhecimento/nota.md"))
        caso("guarda_escrita: escrita comum em versionado passa", c == 0, "codigo=%s" % c)

        # area imutavel
        escrever(raiz, "entrada/2026-03-09-escopo.md", "texto recebido\n")
        c, _ = barreira(raiz, write(raiz, "entrada/2026-03-10-novo.md", "outro texto\n"))
        caso("guarda_escrita: arquivo novo em entrada/ passa", c == 0, "codigo=%s" % c)
        c, e = barreira(raiz, {"tool_name": "Edit", "tool_input": {
            "file_path": os.path.join(raiz, "entrada", "2026-03-09-escopo.md"),
            "old_string": "texto", "new_string": "texto mexido"}})
        caso("guarda_escrita: editar o que já entrou em entrada/ bloqueia", c == 2 and "imutável" in e,
             "codigo=%s" % c)
        c, _ = barreira(raiz, bash("rm entrada/2026-03-09-escopo.md"))
        caso("guarda_escrita: apagar em entrada/ bloqueia", c == 2, "codigo=%s" % c)
        c, _ = barreira(raiz, bash("mv entrada/2026-03-09-escopo.md demandas/escopo.md"))
        caso("guarda_escrita: mover para fora de entrada/ bloqueia", c == 2, "codigo=%s" % c)
        c, _ = barreira(raiz, bash("Remove-Item -Path entrada/2026-03-09-escopo.md", ferramenta="PowerShell"))
        caso("guarda_escrita: Remove-Item em entrada/ bloqueia", c == 2, "codigo=%s" % c)

        # cd persistente: a chamada anterior parou o shell dentro de entrada/
        sessao = "cdsessao9"
        hook("log_acao.py", dict(bash("cd entrada", sessao=sessao), cwd=raiz), raiz)
        c, _ = barreira(raiz, dict(bash("echo mais >> 2026-03-09-escopo.md", sessao=sessao)))
        caso("guarda_escrita: relativo resolve contra o cd da chamada anterior", c == 2, "codigo=%s" % c)
        c, _ = barreira(raiz, dict(bash("echo mais >> 2026-03-09-escopo.md", sessao="outra-sessao")))
        caso("guarda_escrita: outra sessão não herda o cd", c == 0, "codigo=%s" % c)

        # log bruto
        c, _ = barreira(raiz, write(raiz, "local/.log/%s.jsonl" % HOJE, "{}\n"))
        caso("guarda_escrita: escrita no log bruto bloqueia", c == 2, "codigo=%s" % c)

        # dia fechado
        escrever(raiz, "diario/2026-03-09.md", "---\nfechado: true\n---\n\n## Dia\n\ntexto\n")
        c, e = barreira(raiz, {"tool_name": "Edit", "tool_input": {
            "file_path": os.path.join(raiz, "diario", "2026-03-09.md"),
            "old_string": "texto", "new_string": "texto reescrito"}})
        caso("guarda_escrita: diário com fechado: true não é reescrito", c == 2 and "fechado" in e,
             "codigo=%s" % c)

        # barreira desligada
        config(raiz, {"barreira": {"ligada": False}})
        c, _ = barreira(raiz, write(raiz, "conhecimento/nota.md", SEGREDO + "\n"))
        caso("guarda_escrita: barreira desligada no config libera", c == 0, "codigo=%s" % c)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    if tem_git():
        raiz = caderno()
        try:
            git(raiz, "init", "-q")
            escrever(raiz, ".gitignore", "demandas/**/material/\n")
            c, _ = barreira(raiz, write(raiz, "demandas/DEM_X/material/lista.md", SEGREDO + "\n"))
            caso("guarda_escrita: caminho coberto pelo .gitignore conta como fora do git", c == 0,
                 "codigo=%s" % c)
        except Exception as erro:
            caso("guarda_escrita: .gitignore (montagem do teste)", False, str(erro))
        finally:
            shutil.rmtree(raiz, ignore_errors=True)

    # fonte imutavel: pasta de fora do caderno, declarada no config.local
    raiz, fonte = caderno(), tempfile.mkdtemp(prefix="teste-fonte-")
    try:
        escrever(fonte, "antigo.md", "x\n")
        config(raiz, {"barreira": {"fontes_imutaveis": [fonte]}}, local=True)
        c, e = barreira(raiz, write(fonte, "antigo.md", "mexido\n"))
        caso("guarda_escrita: escrita dentro de fonte imutável bloqueia", c == 2 and "fonte" in e,
             "codigo=%s" % c)
        c, _ = barreira(raiz, bash("rm %s" % posix(os.path.join(fonte, "antigo.md"))))
        caso("guarda_escrita: remoção dentro de fonte imutável bloqueia", c == 2, "codigo=%s" % c)
        c, _ = barreira(raiz, bash("cp %s %s" % (posix(os.path.join(fonte, "antigo.md")),
                                                  posix(os.path.join(raiz, "local", "antigo.md")))))
        caso("guarda_escrita: copiar da fonte para dentro do caderno passa", c == 0, "codigo=%s" % c)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)
        shutil.rmtree(fonte, ignore_errors=True)


# --- _comum.executar: hook com erro nao derruba -------------------------------------------------

def testes_executar():
    raiz = caderno()
    try:
        script = escrever(raiz, "hook_quebrado.py",
                          "import sys\nsys.path.insert(0, %r)\nimport _comum\n\n"
                          "def main():\n    raise ValueError('defeito proposital')\n\n"
                          "_comum.executar(main)\n" % HOOKS)
        r = subprocess.run([sys.executable, "-B", script], input=b"{}", capture_output=True,
                           env=ambiente(raiz), timeout=30, cwd=raiz)
        registro = os.path.join(raiz, "local", ".log", "erros-hooks.log")
        conteudo = io.open(registro, encoding="utf-8").read() if os.path.isfile(registro) else ""
        caso("executar: hook que levanta erro sai 0 e anota em local/.log/erros-hooks.log",
             r.returncode == 0 and "ValueError" in conteudo and "defeito" not in conteudo,
             "codigo=%s log=%r" % (r.returncode, conteudo))

        config(raiz, {"registro": {"teto_varredura_seg": "muito", "trecho_do_pedido_caracteres": None}})
        codigos = [hook(nome, {"tool_name": "Bash", "cwd": raiz, "prompt": "oi",
                               "tool_input": {"command": "echo x > conhecimento/a.md"}}, raiz)[0]
                   for nome in ("guarda_escrita.py", "log_acao.py", "log_pedido.py", "registrar_dia.py")]
        caso("executar: config com valor absurdo não derruba nenhum hook", codigos == [0, 0, 0, 0], str(codigos))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- log_acao.py: varredura e log_pedido.py ------------------------------------------------------

def testes_registro():
    raiz = caderno()
    try:
        sessao = "varre001"
        cmd = "python gerar.py"
        barreira(raiz, bash(cmd, sessao=sessao))  # o PreToolUse anota a hora de inicio
        time.sleep(0.05)
        escrever(raiz, "conhecimento/gerado/relatorio.md", "feito por script\n")
        hook("log_acao.py", dict(bash(cmd, sessao=sessao), cwd=raiz), raiz)
        linhas = [l for l in log_do_dia(raiz) if l.get("arquivo") == "conhecimento/gerado/relatorio.md"]
        caso("log_acao: arquivo gravado por script sem caminho no comando entra pela varredura",
             len(linhas) == 1 and linhas[0].get("origem") == "varredura", str(linhas))

        config(raiz, {"registro": {"varrer_apos_comando": False}})
        barreira(raiz, bash(cmd, sessao=sessao))
        time.sleep(0.05)
        escrever(raiz, "conhecimento/gerado/outro.md", "y\n")
        hook("log_acao.py", dict(bash(cmd, sessao=sessao), cwd=raiz), raiz)
        caso("log_acao: varredura desligada no config não procura",
             not any(l.get("arquivo") == "conhecimento/gerado/outro.md" for l in log_do_dia(raiz)))
        os.remove(os.path.join(raiz, "sistema", "config.json"))

        os.makedirs(os.path.join(raiz, "demandas", "TSK_tasks-sprint", "DEM_TSK-7_exemplo"))
        pedido = ("Na TSK-7, o solicitante de CPF %s mandou %s e a %s. %s"
                  % (cpf_de_teste(), EMAIL_TERCEIRO, SEGREDO, "texto longo " * 30))
        codigo, saida, _ = hook("log_pedido.py", {"hook_event_name": "UserPromptSubmit", "cwd": raiz,
                                                  "session_id": "pedido01", "prompt": pedido}, raiz)
        caminho = os.path.join(raiz, "local", ".log", HOJE + "-pedidos.jsonl")
        bruto = io.open(caminho, encoding="utf-8").read() if os.path.isfile(caminho) else ""
        linha = json.loads(bruto.splitlines()[-1]) if bruto.strip() else {}
        caso("log_pedido: pedido vira linha com hora, sessão e demanda citada",
             codigo == 0 and saida == "" and linha.get("evento") == "pedido"
             and linha.get("demanda") == "DEM_TSK-7_exemplo" and linha.get("hora"), str(linha)[:200])
        caso("log_pedido: trecho limitado e já mascarado, sem CPF, e-mail nem segredo crus",
             len(linha.get("trecho", "")) <= 90 and cpf_de_teste() not in bruto
             and EMAIL_TERCEIRO not in bruto and "123def456" not in bruto, linha.get("trecho", ""))
        config(raiz, {"registro": {"log_interacao": False}})
        antes = bruto.count("\n")
        hook("log_pedido.py", {"cwd": raiz, "prompt": "outro pedido"}, raiz)
        depois = io.open(caminho, encoding="utf-8").read().count("\n")
        caso("log_pedido: log_interacao false no config não grava", antes == depois)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- registrar_dia.py e cobrar_diario.py com a secao gerada ---------------------------------------

def testes_diario_automatico():
    raiz = caderno()
    try:
        log_com_escritas(raiz, 3)
        escrever(raiz, "local/.log/%s-pedidos.jsonl" % HOJE,
                 json.dumps({"hora": "09:00", "evento": "pedido", "sessao": "sessao01"}) + "\n")
        diario = os.path.join(raiz, "diario", HOJE + ".md")
        codigo, _, _ = hook("registrar_dia.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        texto = io.open(diario, encoding="utf-8").read() if os.path.isfile(diario) else ""
        caso("registrar_dia: escreve sozinho a seção gerada no diário do dia",
             codigo == 0 and "registro-automatico:inicio" in texto and "DEM_TSK-1" in texto
             and "Pedidos: 1" in texto, texto[:200])

        codigo, _, erro = hook("cobrar_diario.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        caso("cobrar_diario: a seção gerada sozinha não conta como narrativa (cobra)",
             codigo == 2 and "REGISTRO PENDENTE" in erro, "codigo=%s" % codigo)

        with io.open(diario, "w", encoding="utf-8") as fh:
            fh.write("## Dia de ajuste\n\nTexto escrito à mão.\n\n" + texto)
        log_com_escritas(raiz, 5)
        hook("registrar_dia.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        novo = io.open(diario, encoding="utf-8").read()
        caso("registrar_dia: refaz a seção sem tocar no que foi escrito à mão",
             novo.startswith("## Dia de ajuste\n\nTexto escrito à mão.") and novo.count("registro-automatico:inicio") == 1
             and "Arquivos tocados: 5" in novo, novo[:300])

        with io.open(diario, "w", encoding="utf-8") as fh:
            fh.write("---\nfechado: true\n---\n\n" + novo)
        antes = io.open(diario, encoding="utf-8").read()
        log_com_escritas(raiz, 7)
        hook("registrar_dia.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        caso("registrar_dia: dia fechado não é mais tocado", io.open(diario, encoding="utf-8").read() == antes)

        config(raiz, {"registro": {"diario_automatico": False}})
        os.remove(diario)
        hook("registrar_dia.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        caso("registrar_dia: desligado no config não escreve", not os.path.exists(diario))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- fechar_dia.py e mascarar.py ----------------------------------------------------------------

def script(nome, args, raiz, entrada=b""):
    env = ambiente(raiz)
    env["CADERNO_RAIZ"] = raiz
    r = subprocess.run([sys.executable, "-B", os.path.join(RAIZ, ".claude", "scripts", nome)] + args,
                       input=entrada, capture_output=True, env=env, timeout=60, cwd=raiz)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def testes_fechamento_e_mascara():
    raiz = caderno()
    try:
        log_com_escritas(raiz, 2)
        escrever(raiz, "gerencial/dia/%s.md" % HOJE,
                 "```\n*Daily* \U0001F4CB\n\n\U0001F3AF *Hoje*\n• Painel | ajustar filtros | TSK-1\n"
                 "• Indústria | revisar indicador de perda | TSK-99\n```\n")
        codigo, saida, _ = script("fechar_dia.py", [HOJE], raiz)
        caso("fechar_dia: rascunho compara o plano com o log (com rastro e sem rastro)",
             codigo == 0 and "| com rastro |" in saida and "| sem rastro |" in saida, saida[:300])

        hook("registrar_dia.py", {"session_id": "sessao01", "cwd": raiz}, raiz)
        codigo, saida, _ = script("fechar_dia.py", ["--selar", HOJE], raiz)
        caso("fechar_dia: selar sem a seção Fechamento é recusado", codigo == 1, saida)
        diario = os.path.join(raiz, "diario", HOJE + ".md")
        with io.open(diario, encoding="utf-8") as fh:
            texto = fh.read()
        with io.open(diario, "w", encoding="utf-8") as fh:
            fh.write("## Fechamento\n\nPlanejei dois, fechei um.\n\n" + texto)
        codigo, saida, _ = script("fechar_dia.py", ["--selar", HOJE], raiz)
        selado = io.open(diario, encoding="utf-8").read()
        caso("fechar_dia: selar grava fechado: true e mantém o texto",
             codigo == 0 and selado.startswith("---\nfechado: true") and "Planejei dois" in selado, saida)
        c, _ = barreira(raiz, {"tool_name": "Edit", "tool_input": {
            "file_path": diario, "old_string": "fechei um", "new_string": "fechei os dois"}})
        caso("fechar_dia: depois de selado, a barreira impede reescrever o fechamento", c == 2)
        codigo, _, _ = script("fechar_dia.py", ["--selar", HOJE], raiz)
        caso("fechar_dia: selar de novo é recusado", codigo == 1)

        texto = "Contato %s, CPF %s, %s, fone %s\n" % (EMAIL_TERCEIRO, cpf_de_teste(), SEGREDO,
                                                               "(11) " + "98765-4321")
        codigo, saida, erro = script("mascarar.py", [], raiz, texto.encode("utf-8"))
        caso("mascarar: troca segredo por <TOKEN> e mascara CPF, e-mail e telefone",
             codigo == 0 and "<TOKEN>" in saida and cpf_de_teste() not in saida
             and EMAIL_TERCEIRO not in saida and "98765-4321" not in saida
             and cpf_de_teste()[:3] in saida, saida)
        codigo, saida, _ = script("mascarar.py", ["--conferir"], raiz, texto.encode("utf-8"))
        caso("mascarar: --conferir só aponta e sai 1", codigo == 1 and saida == "")
        limpo = "Contato " + EMAIL_EXEMPLO + "\n"
        codigo, saida, _ = script("mascarar.py", [], raiz, limpo.encode("utf-8"))
        caso("mascarar: texto sem nada sensível sai igual", codigo == 0 and saida == limpo, saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


# --- metodo: checar_metodo.py, estado_demanda.py e semear do atualizar ---------------------------

AGENTE_OK = ("---\nname: %s\ndescription: Use quando precisar de teste.\ntools: Read\nmodel: sonnet\n"
             "effort: low\nmemory: project\n---\n\nCorpo.\n")


def manifesto_de_teste(raiz, agentes, skills, semear=None):
    dados = {"versao": "teste",
             "ferramenta": {"nucleo": ["sistema/ferramenta.json"]
                            + [".claude/agents/%s.md" % a for a in agentes]
                            + [".claude/skills/%s" % s for s in skills]},
             "conteudo": {"pastas": ["demandas"]}}
    if semear:
        dados["semear"] = {"pastas": semear}
    escrever(raiz, "sistema/ferramenta.json", json.dumps(dados))


def caderno_de_metodo(raiz):
    """Um caderno minimo com o metodo em ordem: uma regra citada, um agente completo, uma skill e
    o roteamento cobrindo os dois."""
    escrever(raiz, "CLAUDE.md", "# Teste\n\nRegra em `.claude/rules/roteamento.md`.\n")
    escrever(raiz, ".claude/rules/roteamento.md", "| pedido | `skill-um` |\n| assunto | `agente-um` |\n")
    escrever(raiz, ".claude/agents/agente-um.md", AGENTE_OK % "agente-um")
    escrever(raiz, ".claude/agent-memory/agente-um/MEMORY.md", "# Memória\n")
    escrever(raiz, ".claude/skills/skill-um/SKILL.md", "---\nname: skill-um\n---\n")
    manifesto_de_teste(raiz, ["agente-um"], ["skill-um"])


def testes_metodo():
    codigo, saida, _ = script("checar_metodo.py", [], RAIZ)
    caso("checar_metodo: o método do caderno de verdade está em ordem", codigo == 0, saida[-400:])

    raiz = caderno()
    try:
        caderno_de_metodo(raiz)
        codigo, saida, _ = script("checar_metodo.py", [], raiz)
        caso("checar_metodo: caderno em ordem sai 0", codigo == 0, saida)

        escrever(raiz, "CLAUDE.md", "# Teste\n\n`.claude/rules/roteamento.md` e `.claude/rules/sumida.md`\n"
                 + "linha\n" * 10)
        escrever(raiz, ".claude/rules/orfa.md", "# Órfã\n")
        config(raiz, {"metodo": {"teto_linhas_claude_md": 5}})
        codigo, saida, _ = script("checar_metodo.py", [], raiz)
        caso("checar_metodo: CLAUDE.md acima do teto do config é acusado",
             codigo == 1 and "acima do teto de 5" in saida, saida)
        caso("checar_metodo: regra citada que não existe é acusada", "sumida.md, que não existe" in saida, saida)
        caso("checar_metodo: regra que o CLAUDE.md não cita é acusada",
             "orfa.md  regra que o CLAUDE.md não cita" in saida, saida)

        raiz2 = caderno()
        try:
            caderno_de_metodo(raiz2)
            escrever(raiz2, ".claude/agents/agente-dois.md", "---\nname: outro\ndescription: x\ntools: Read\n---\n")
            escrever(raiz2, ".claude/skills/skill-dois/SKILL.md", "---\nname: skill-dois\n---\n")
            manifesto_de_teste(raiz2, ["agente-um", "agente-dois", "agente-tres"], ["skill-um", "skill-dois"])
            escrever(raiz2, ".claude/rules/roteamento.md",
                     "| pedido | `skill-um` |\n| assunto | `agente-um` e `skill-fantasma` |\n")
            codigo, saida, _ = script("checar_metodo.py", [], raiz2)
            caso("checar_metodo: agente sem model, effort e memory é acusado",
                 "agente-dois.md  frontmatter sem model, effort, memory" in saida, saida)
            caso("checar_metodo: name diferente do arquivo é acusado", "name 'outro' diferente" in saida, saida)
            caso("checar_metodo: agente sem índice de memória é acusado",
                 "falta o índice de memória .claude/agent-memory/agente-dois/MEMORY.md" in saida, saida)
            caso("checar_metodo: agente do manifesto ausente do disco é acusado",
                 "agente-tres.md  agente da ferramenta que não está no disco" in saida, saida)
            caso("checar_metodo: roteamento citando o que não existe é acusado",
                 "`skill-fantasma`, que não é skill nem agente" in saida, saida)
            caso("checar_metodo: skill e agente sem linha no roteamento são acusados",
                 "skill `skill-dois` não tem linha" in saida and "agente `agente-dois` não tem linha" in saida,
                 saida)
        finally:
            shutil.rmtree(raiz2, ignore_errors=True)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    raiz = caderno()
    try:
        pasta = "demandas/TSK_tasks-sprint/DEM_TSK-7001_ajuste-de-teste"
        escrever(raiz, pasta + "/solicitacao.md", "# TSK-7001\n")
        escrever(raiz, pasta + "/contexto.md", "- [x] premissa conferida\n- [ ] caixa esquecida\n")
        escrever(raiz, pasta + "/entrega.md", "# Entrega\n")
        escrever(raiz, pasta + "/AGUARDANDO.md", "---\nquem: área de exemplo\ndesde: 2026-01-05\n---\n")
        escrever(raiz, "local/.log/%s.jsonl" % HOJE, json.dumps(
            {"hora": "10:00", "acao": "Write", "arquivo": pasta + "/entrega.md",
             "demanda": "DEM_TSK-7001_ajuste-de-teste", "etapa": "entrega"}) + "\n")
        escrever(raiz, "local/.log/%s-pedidos.jsonl" % HOJE, json.dumps(
            {"hora": "09:58", "trecho": "termina a TSK-7001", "demanda": "TSK-7001"}) + "\n")
        codigo, saida, _ = script("estado_demanda.py", ["TSK-7001"], raiz)
        caso("estado_demanda: a etapa sai da ordem dos documentos",
             codigo == 0 and "entregue para validação" in saida, saida[:400])
        caso("estado_demanda: conta caixas e mostra a aberta",
             "1 marcadas, 1 abertas" in saida and "caixa esquecida" in saida, saida[:600])
        caso("estado_demanda: lê o marcador de espera",
             "esperando área de exemplo desde 2026-01-05" in saida, saida)
        caso("estado_demanda: cruza o log de escrita e o de pedidos",
             "1 escritas em 1 dia(s)" in saida and "1 pedido(s) citando TSK-7001" in saida, saida)
        codigo, saida, _ = script("estado_demanda.py", ["TSK-9999"], raiz)
        caso("estado_demanda: código sem pasta sai 1 e diz onde procurou",
             codigo == 1 and "demandas/" in saida, saida)
        escrever(raiz, pasta + "/fechamento.md", "**Entrega:** 10-01-2026\n")
        codigo, saida, _ = script("estado_demanda.py", ["TSK-7001"], raiz)
        caso("estado_demanda: com fechamento, a caixa aberta não vira pendência",
             "fechada" in saida and "10-01-2026" in saida and "só vira pendência se outra fonte" in saida,
             saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    atual, novo = caderno(), caderno()
    try:
        for raiz in (atual, novo):
            manifesto_de_teste(raiz, [], [], semear=[".claude/agent-memory"])
        escrever(atual, ".claude/agent-memory/agente-um/MEMORY.md", "# Memória\n- lição aprendida\n")
        escrever(novo, ".claude/agent-memory/agente-um/MEMORY.md", "# Memória\n")
        escrever(novo, ".claude/agent-memory/agente-novo/MEMORY.md", "# Memória\n")
        programa = ("import json, sys; sys.path.insert(0, %r); import atualizar; atualizar.RAIZ = %r; "
                    "p = atualizar.montar_plano(%r); print(json.dumps([p['copiar'], p['lado_a_lado']]))"
                    % (os.path.join(RAIZ, ".claude", "scripts", "manutencao"), atual, novo))
        r = subprocess.run([sys.executable, "-B", "-c", programa], capture_output=True, timeout=60,
                           env=ambiente(atual))
        try:
            copiar, lado = json.loads(r.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        except Exception:
            copiar, lado = None, None
        caso("atualizar: semear traz a memória de agente novo e não toca a que já aprendeu",
             copiar == [".claude/agent-memory/agente-novo/MEMORY.md"] and lado == [],
             r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")[-300:])
    finally:
        shutil.rmtree(atual, ignore_errors=True)
        shutil.rmtree(novo, ignore_errors=True)



# --- modulos opcionais ---------------------------------------------------------------------------

def solicitacao_com_prazo(raiz, codigo, dias):
    quando = (datetime.now() + timedelta(days=dias)).strftime("%d-%m-%Y")
    escrever(raiz, "demandas/TSK_tasks-sprint/DEM_%s_exemplo/solicitacao.md" % codigo,
             "# %s | exemplo\n\n**Prazo:** %s\n" % (codigo, quando))


def manutencao():
    pasta = os.path.join(RAIZ, ".claude", "scripts", "manutencao")
    if pasta not in sys.path:
        sys.path.insert(0, pasta)
    if HOOKS not in sys.path:
        sys.path.insert(0, HOOKS)
    import _manifesto
    return _manifesto


def testes_modulos_mecanismo():
    sys.path.insert(0, HOOKS)
    import _config
    _manifesto = manutencao()
    raiz = caderno()
    try:
        config(raiz, {"modulos": {"horas": True, "iniciativas": {"ligado": True, "limite_wip": 4}}})
        cfg = _config.carregar(raiz)
        caso("módulos: a forma curta true liga com os parâmetros padrão",
             _config.modulo(cfg, "horas")["ligado"] is True
             and _config.modulo(cfg, "horas")["intervalo_max_min"] == 30)
        caso("módulos: o objeto sobrepõe só o que traz",
             _config.modulo(cfg, "iniciativas")["limite_wip"] == 4
             and _config.modulo(cfg, "iniciativas")["indice"] == "IDEIAS.md")
        caso("módulos: sem config, só o prazos nasce ligado",
             [m for m in _config.PADRAO["modulos"] if _config.modulo_ligado(_config.PADRAO, m)] == ["prazos"])
        config(raiz, {"modulos": {"inventado": True, "horas": "sim"}})
        problemas = " ".join(_config.problemas(raiz))
        caso("módulos: nome que não existe e valor fora do formato são acusados pelo verificar",
             "'inventado', que não existe" in problemas and "'horas' devia ser true, false" in problemas, problemas)

        dados = {"versao": "teste", "conteudo": {"pastas": ["demandas"]},
                 "ferramenta": {"nucleo": ["sistema/ferramenta.json"],
                                "horas": [".claude/scripts/horas.py"],
                                "cientista": [".claude/agents/cientista.md"]}}
        escrever(raiz, "sistema/ferramenta.json", json.dumps(dados))
        config(raiz, {"modulos": {"horas": False, "cientista": True}})
        ativos = _manifesto.itens_ativos(_manifesto.carregar(raiz), raiz)
        caso("módulos: grupo de módulo desligado sai do que o verificar e o atualizar tratam",
             ".claude/scripts/horas.py" not in ativos and ".claude/agents/cientista.md" in ativos, str(ativos))
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    raiz = caderno()
    try:
        caderno_de_metodo(raiz)
        dados = {"versao": "teste", "conteudo": {"pastas": ["demandas"]},
                 "ferramenta": {"nucleo": ["sistema/ferramenta.json", ".claude/agents/agente-um.md",
                                           ".claude/skills/skill-um"],
                                "cientista": [".claude/agents/cientista.md"],
                                "bpmn": [".claude/skills/processo-bpmn"]}}
        escrever(raiz, "sistema/ferramenta.json", json.dumps(dados))
        escrever(raiz, ".claude/skills/processo-bpmn/SKILL.md", "---\nname: processo-bpmn\n---\n")
        config(raiz, {"modulos": {"cientista": False, "bpmn": False}})
        codigo, saida, _ = script("checar_metodo.py", [], raiz)
        caso("checar_metodo: módulo desligado não é cobrado (agente ausente, skill sem roteamento)",
             codigo == 0, saida)
        config(raiz, {"modulos": {"cientista": True, "bpmn": True}})
        codigo, saida, _ = script("checar_metodo.py", [], raiz)
        caso("checar_metodo: módulo ligado é cobrado como o núcleo",
             codigo == 1 and "cientista.md  agente da ferramenta que não está no disco" in saida
             and "skill `processo-bpmn` não tem linha" in saida, saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    import _comum
    campos = _comum.frontmatter(os.path.join(RAIZ, ".claude", "agents", "cientista.md")) or {}
    caso("cientista: o agente tem frontmatter completo, memória project e índice de memória próprio",
         all(campos.get(c) for c in ("name", "description", "tools", "model", "effort", "memory"))
         and campos.get("name") == "cientista" and campos.get("memory") == "project"
         and os.path.isfile(os.path.join(RAIZ, ".claude", "agent-memory", "cientista", "MEMORY.md")),
         str(campos))
    with io.open(os.path.join(RAIZ, ".claude", "agents", "cientista.md"), encoding="utf-8") as fh:
        corpo = fh.read()
    caso("cientista: declara linha de base antes de modelar e faixa, pela regra de dados",
         "linha de base" in corpo and "faixa" in corpo and "trabalho-de-dados.md" in corpo)


def testes_modulo_prazos():
    raiz = caderno()
    try:
        solicitacao_com_prazo(raiz, "TSK-501", 2)
        solicitacao_com_prazo(raiz, "TSK-502", 10)
        solicitacao_com_prazo(raiz, "TSK-503", -1)
        config(raiz, {"abertura": {"git_pull": False}, "modulos": {"prazos": False}})
        codigo, saida, _ = hook("avisos_modulos.py", {"cwd": raiz}, raiz)
        caso("prazos: módulo desligado não age (a abertura fica calada)", codigo == 0 and not saida.strip(), saida)
        codigo, saida, _ = script("prazos.py", [], raiz)
        caso("prazos: o script com o módulo desligado diz isso e não lê nada",
             codigo == 0 and "desligado" in saida and "TSK-501" not in saida, saida)
        _, saida, _ = script("briefing.py", [HOJE], raiz)
        caso("prazos: briefing sem o módulo não traz o alerta", "Alerta de prazo" not in saida, saida[:400])

        config(raiz, {"abertura": {"git_pull": False},
                      "modulos": {"prazos": {"ligado": True, "antecedencia_dias": 3}}})
        codigo, saida, _ = hook("avisos_modulos.py", {"cwd": raiz}, raiz)
        ctx = contexto_de(saida)
        caso("prazos: dentro da janela e vencido avisam na abertura, fora da janela não",
             codigo == 0 and "TSK-501" in ctx and "TSK-503" in ctx and "TSK-502" not in ctx, saida)
        _, saida, _ = script("prazos.py", ["TSK-502"], raiz)
        caso("prazos: a demanda pedida fora da janela é dita fora da antecedência",
             "Fora da antecedência de 3" in saida, saida)
        _, saida, _ = script("prazos.py", ["TSK-501"], raiz)
        caso("prazos: a demanda pedida dentro da janela pede o aviso na resposta",
             "Dentro da antecedência de 3" in saida and "faltam 2 dias" in saida, saida)
        _, saida, _ = script("briefing.py", [HOJE], raiz)
        caso("prazos: o briefing traz o alerta no topo com a antecedência do config",
             "Alerta de prazo** (antecedência de 3" in saida and "TSK-501" in saida.split("## ")[0], saida[:600])
        config(raiz, {"abertura": {"git_pull": False}, "modulos": {"prazos": {"antecedencia_dias": 12}}})
        codigo, saida, _ = hook("avisos_modulos.py", {"cwd": raiz}, raiz)
        caso("prazos: a antecedência vem do config", "TSK-502" in contexto_de(saida), saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)



def testes_modulo_iniciativas():
    raiz = caderno()
    try:
        config(raiz, {"abertura": {"git_pull": False}})
        codigo, saida, _ = script("iniciativas.py", ["ideia", "painel-de-filas"], raiz)
        caso("iniciativas: módulo desligado não age e não cria o índice",
             codigo == 0 and "desligado" in saida and not os.path.exists(os.path.join(raiz, "IDEIAS.md")), saida)
        codigo, saida, _ = hook("avisos_modulos.py", {"cwd": raiz}, raiz)
        caso("iniciativas: abertura calada com o módulo desligado", "Iniciativas" not in saida, saida)

        config(raiz, {"abertura": {"git_pull": False}, "modulos": {"iniciativas": {"ligado": True, "limite_wip": 1}}})
        script("iniciativas.py", ["ideia", "painel-de-filas", "--titulo", "Painel de filas"], raiz)
        with io.open(os.path.join(raiz, "IDEIAS.md"), encoding="utf-8") as fh:
            indice = fh.read()
        caso("iniciativas: ideia é uma linha no índice, sem página nem pasta",
             "| painel-de-filas | Painel de filas | ideia |" in indice
             and not os.path.isdir(os.path.join(raiz, "gerencial", "iniciativas")), indice)
        codigo, saida, _ = script("iniciativas.py", ["abrir", "painel-de-filas"], raiz)
        caso("iniciativas: ideia não abre sem ser idealizada (sai 4)", codigo == 4, saida)
        script("iniciativas.py", ["idealizar", "painel-de-filas"], raiz)
        pagina = os.path.join(raiz, "gerencial", "iniciativas", "painel-de-filas.md")
        caso("iniciativas: idealizar cria a página com definição de pronto e liga no índice",
             os.path.isfile(pagina) and "## Definição de pronto" in io.open(pagina, encoding="utf-8").read()
             and "[[painel-de-filas]]" in io.open(os.path.join(raiz, "IDEIAS.md"), encoding="utf-8").read())
        codigo, saida, _ = script("iniciativas.py", ["abrir", "painel-de-filas"], raiz)
        caso("iniciativas: idealizada com vaga abre", codigo == 0 and "aberta" in saida, saida)

        codigo, saida, _ = script("iniciativas.py", ["abrir", "relatorio-automatico"], raiz)
        with io.open(os.path.join(raiz, "IDEIAS.md"), encoding="utf-8") as fh:
            indice = fh.read()
        caso("iniciativas: WIP cheio vira ideia no índice e o sistema diz isso (sai 3)",
             codigo == 3 and "Sem vaga no WIP" in saida and "painel-de-filas" in saida
             and "entrou como ideia" in saida and "| relatorio-automatico | relatorio-automatico | ideia |" in indice,
             saida + indice)
        codigo, saida, _ = hook("avisos_modulos.py", {"cwd": raiz}, raiz)
        caso("iniciativas: a abertura mostra a vaga e que pedido novo vira ideia",
             "1 de 1 ativa" in contexto_de(saida) and "vira ideia" in contexto_de(saida), saida)

        codigo, saida, _ = script("iniciativas.py", ["fechar", "painel-de-filas", "--desfecho", "pausada",
                                                     "--motivo", "a", "--volta", "b"], raiz)
        caso("iniciativas: sem o módulo de fechamento, o desfecho pausada é recusado com o motivo",
             codigo == 2 and "fechamento_iniciativa" in saida, saida)
        codigo, saida, _ = script("iniciativas.py", ["fechar", "painel-de-filas", "--desfecho", "arquivada"], raiz)
        caso("iniciativas: arquivar sem motivo é recusado", codigo == 2 and "motivo" in saida, saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


def testes_modulo_fechamento_iniciativa():
    raiz = caderno()
    try:
        config(raiz, {"abertura": {"git_pull": False},
                      "modulos": {"iniciativas": {"ligado": True, "limite_wip": 1}, "fechamento_iniciativa": True}})
        for slug in ("base-de-precos", "guia-de-boas-vindas"):
            script("iniciativas.py", ["idealizar", slug], raiz)
        script("iniciativas.py", ["abrir", "base-de-precos"], raiz)
        codigo, saida, _ = script("iniciativas.py", ["fechar", "base-de-precos", "--desfecho", "pausada"], raiz)
        caso("fechamento: pausa sem motivo e condição de volta é recusada", codigo == 2 and "--volta" in saida, saida)
        codigo, saida, _ = script("iniciativas.py", ["fechar", "base-de-precos", "--desfecho", "pausada",
                                                     "--motivo", "esperando a tabela nova",
                                                     "--volta", "quando a tabela chegar"], raiz)
        pagina = io.open(os.path.join(raiz, "gerencial", "iniciativas", "base-de-precos.md"), encoding="utf-8").read()
        indice = io.open(os.path.join(raiz, "IDEIAS.md"), encoding="utf-8").read()
        caso("fechamento: desfecho pausada grava motivo e volta, e libera a vaga",
             codigo == 0 and "status: pausada" in pagina and "**Volta quando:** quando a tabela chegar" in pagina
             and "| base-de-precos | base-de-precos | pausada |" in indice and "0 de 1 ativa" in saida, saida + pagina)
        codigo, saida, _ = script("iniciativas.py", ["abrir", "guia-de-boas-vindas"], raiz)
        caso("fechamento: a vaga liberada pela pausa recebe outra iniciativa", codigo == 0, saida)
        codigo, saida, _ = script("iniciativas.py", ["abrir", "base-de-precos"], raiz)
        caso("fechamento: retomar a pausada também respeita o WIP", codigo == 3, saida)

        codigo, saida, _ = script("iniciativas.py", ["fechar", "guia-de-boas-vindas", "--desfecho", "concluida"], raiz)
        caso("fechamento: concluída sem o veredito do qa na página é recusada",
             codigo == 2 and "Veredito do qa" in saida, saida)
        caminho = os.path.join(raiz, "gerencial", "iniciativas", "guia-de-boas-vindas.md")
        with io.open(caminho, "a", encoding="utf-8") as fh:
            fh.write("\n## Veredito do qa\n\nNão passa: falta o critério 2.\n")
        codigo, saida, _ = script("iniciativas.py", ["fechar", "guia-de-boas-vindas", "--desfecho", "concluida"], raiz)
        caso("fechamento: veredito não passa segura a conclusão", codigo == 2, saida)
        texto = io.open(caminho, encoding="utf-8").read().replace("Não passa: falta o critério 2.",
                                                                 "Passa com ressalva: critério 3 fica para a v2.")
        escrever(raiz, "gerencial/iniciativas/guia-de-boas-vindas.md", texto)
        codigo, saida, _ = script("iniciativas.py", ["fechar", "guia-de-boas-vindas", "--desfecho", "concluida"], raiz)
        pagina = io.open(caminho, encoding="utf-8").read()
        caso("fechamento: com o veredito passa, conclui e registra o veredito no fechamento",
             codigo == 0 and "status: concluida" in pagina and "**Veredito do qa:** passa com ressalva" in pagina,
             saida + pagina)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)

    with io.open(os.path.join(RAIZ, ".claude", "skills", "fechar-iniciativa", "SKILL.md"), encoding="utf-8") as fh:
        skill = fh.read()
    caso("fechamento: a fechar-iniciativa só roda por comando e chama o qa",
         "disable-model-invocation: true" in skill and "`qa`" in skill)



def log_ficticio(raiz, dia, eventos, pedidos=()):
    escrever(raiz, "local/.log/%s.jsonl" % dia, "".join(
        json.dumps({"hora": h, "acao": "Write", "arquivo": "demandas/x.md", "demanda": d}) + "\n" if d else
        json.dumps({"hora": h, "acao": "Write", "arquivo": "conhecimento/x.md"}) + "\n" for h, d in eventos))
    if pedidos:
        escrever(raiz, "local/.log/%s-pedidos.jsonl" % dia, "".join(
            json.dumps({"hora": h, "trecho": "x", "demanda": d}) + "\n" for h, d in pedidos))


def testes_modulo_horas():
    raiz = caderno()
    try:
        log_ficticio(raiz, "2026-03-02", [("09:00", "DEM_TSK-901_carga"), ("09:20", "DEM_TSK-901_carga"),
                                          ("09:50", "DEM_TSK-901_carga"), ("11:10", "DEM_TSK-902_painel")],
                     pedidos=[("11:00", "TSK-902")])
        log_ficticio(raiz, "2026-03-03", [("14:00", ""), ("14:05", "")])
        log_ficticio(raiz, "2026-04-01", [("10:00", "DEM_TSK-901_carga")])
        escrever(raiz, "gerencial/horas/apontamento.csv",
                 "data;demanda;horas;nota\n02-03-2026;TSK-902;1,5;alinhamento com a área\n"
                 "2026-03-04;TSK-901;0:30;conferência fora da máquina\n05-03-2026;TSK-901;muito;linha ruim\n"
                 "01-04-2026;TSK-901;8;outro mês\n")
        config(raiz, {"abertura": {"git_pull": False}})
        codigo, saida, _ = script("horas.py", ["2026-03", "--gravar"], raiz)
        caso("horas: módulo desligado não age e não grava o reporte",
             codigo == 0 and "desligado" in saida
             and not os.path.exists(os.path.join(raiz, "gerencial", "horas", "2026-03.md")), saida)

        config(raiz, {"abertura": {"git_pull": False},
                      "modulos": {"horas": {"ligado": True, "apontamento": "gerencial/horas/apontamento.csv"}}})
        codigo, saida, _ = script("horas.py", ["2026-03", "--gravar"], raiz)
        caso("horas: blocos do log contam a pausa curta e o mínimo por bloco, sem contar duas vezes",
             "| TSK-901 | 1h05 | 0h30 | 1h35 | 2 |" in saida, saida)
        caso("horas: pedido e escrita da mesma demanda formam o mesmo bloco, e o apontamento soma ao medido",
             "| TSK-902 | 0h25 | 1h30 | 1h55 | 1 |" in saida, saida)
        caso("horas: escrita sem demanda vai para a linha sem demanda",
             "| sem demanda | 0h20 | 0h00 | 0h20 | 1 |" in saida, saida)
        caso("horas: o total do mês fica fora do outro mês e a linha ruim é dita",
             "| **Total** | 1h50 | 2h00 | 3h50 | 3 |" in saida and "ficaram de fora: 4" in saida, saida)
        caso("horas: o reporte do mês é gravado em modulos.horas.pasta",
             os.path.isfile(os.path.join(raiz, "gerencial", "horas", "2026-03.md")))

        escrever(raiz, "gerencial/horas/apontamento.md",
                 "| Data | Demanda | Horas | Nota |\n|---|---|---|---|\n| 02-03-2026 | TSK-902 | 2 | revisão |\n")
        config(raiz, {"abertura": {"git_pull": False},
                      "modulos": {"horas": {"ligado": True, "apontamento": "gerencial/horas/apontamento.md",
                                            "intervalo_max_min": 10}}})
        _, saida, _ = script("horas.py", ["2026-03"], raiz)
        caso("horas: apontamento em tabela markdown e o intervalo vêm do config",
             "| TSK-902 | 0h25 | 2h00 | 2h25 | 1 |" in saida and "| TSK-901 | 0h45 | 0h00 | 0h45 | 1 |" in saida,
             saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


def testes_modulo_bpmn():
    import xml.etree.ElementTree as ET
    exemplo = os.path.join(RAIZ, ".claude", "skills", "processo-bpmn", "exemplo-pedido-de-compra.json")
    raiz = caderno()
    try:
        config(raiz, {"abertura": {"git_pull": False}})
        codigo, saida, _ = script("bpmn.py", [exemplo], raiz)
        caso("bpmn: módulo desligado não gera nada",
             codigo == 0 and "desligado" in saida and not os.path.isdir(os.path.join(raiz, "gerencial", "processos")),
             saida)
        config(raiz, {"abertura": {"git_pull": False}, "modulos": {"bpmn": True}})
        codigo, saida, _ = script("bpmn.py", [exemplo], raiz)
        gerado = os.path.join(raiz, "gerencial", "processos", "pedido-de-compra.bpmn")
        try:
            arvore = ET.parse(gerado)
            raiz_xml = arvore.getroot()
        except Exception as erro:
            raiz_xml, erro_xml = None, repr(erro)
        else:
            erro_xml = ""
        m = "{http://www.omg.org/spec/BPMN/20100524/MODEL}"
        d = "{http://www.omg.org/spec/BPMN/20100524/DI}"
        caso("bpmn: o exemplo fictício gera XML que abre, com a raiz definitions do BPMN 2.0",
             codigo == 0 and raiz_xml is not None and raiz_xml.tag == m + "definitions", saida + erro_xml)
        if raiz_xml is not None:
            processo = raiz_xml.find(m + "process")
            nos = {e.get("id") for e in processo if e.tag not in (m + "sequenceFlow", m + "laneSet")}
            fluxos = processo.findall(m + "sequenceFlow")
            formas = {s.get("bpmnElement") for s in raiz_xml.iter(d + "BPMNShape")}
            arestas = {s.get("bpmnElement") for s in raiz_xml.iter(d + "BPMNEdge")}
            caso("bpmn: todo fluxo liga elementos que existem, e todo elemento e fluxo tem desenho",
                 len(nos) == 11 and len(fluxos) == 12
                 and all(f.get("sourceRef") in nos and f.get("targetRef") in nos for f in fluxos)
                 and nos <= formas and {f.get("id") for f in fluxos} <= arestas, str(nos - formas))
            caso("bpmn: raias viram laneSet com cada elemento numa raia",
                 sum(len(l) for l in raiz_xml.iter(m + "lane")) == 11
                 and raiz_xml.find(m + "collaboration") is not None)
        script("bpmn.py", [exemplo], raiz)
        caso("bpmn: versão nova vira arquivo novo e a anterior fica",
             os.path.isfile(gerado) and os.path.isfile(gerado.replace(".bpmn", "-v2.bpmn")))

        ruim = escrever(raiz, "local/ruim.json", json.dumps({
            "id": "ruim", "elementos": [{"id": "a", "tipo": "inicio"}, {"id": "b", "tipo": "tarefa"},
                                        {"id": "b", "tipo": "tarefa"}, {"id": "c", "tipo": "decisao"}],
            "fluxos": [{"de": "a", "para": "b"}, {"de": "b", "para": "c"}, {"de": "c", "para": "z"}]}))
        codigo, saida, _ = script("bpmn.py", [ruim], raiz)
        caso("bpmn: descrição com problema não gera e diz cada um em português (sai 2)",
             codigo == 2 and "aparece duas vezes" in saida and "'z', que não é elemento" in saida
             and "não tem evento de fim" in saida and "pelo menos duas saídas" in saida
             and not os.path.exists(os.path.join(raiz, "gerencial", "processos", "ruim.bpmn")), saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)



def rodar_python(args, raiz, sem_site=False):
    env = ambiente(raiz)
    env["CADERNO_RAIZ"] = raiz
    flags = ["-B", "-S", "-s"] if sem_site else ["-B"]
    r = subprocess.run([sys.executable] + flags + args, capture_output=True, env=env, timeout=120, cwd=raiz)
    return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")


def testes_modulo_pdf():
    import importlib.util
    conversor = os.path.join(RAIZ, ".claude", "scripts", "md_para_pdf.py")
    raiz = caderno()
    try:
        fonte = escrever(raiz, "demandas/doc.md", "# Parecer de exemplo\n\n## Situação\n\nTexto **forte**.\n\n"
                         "| A | B |\n|---|---|\n| 1 | 2 |\n\n- item\n")
        config(raiz, {"abertura": {"git_pull": False}})
        codigo, saida, _ = rodar_python([conversor, fonte], raiz)
        caso("pdf: módulo desligado não converte", codigo == 0 and "desligado" in saida
             and not os.path.exists(os.path.join(raiz, "demandas", "doc.docx")), saida)

        config(raiz, {"abertura": {"git_pull": False}, "modulos": {"pdf": True}})
        codigo, saida, erro = rodar_python([conversor, fonte], raiz, sem_site=True)
        caso("pdf: sem o python-docx falha com mensagem clara e a instrução de instalar (sai 2)",
             codigo == 2 and "Falta a dependência python-docx" in saida and "pip install python-docx" in saida
             and not os.path.exists(os.path.join(raiz, "demandas", "doc.docx")), saida + erro[-300:])

        if importlib.util.find_spec("docx") is None:
            pulou("pdf: converte markdown em .docx", "python-docx não instalado nesta máquina")
            return
        codigo, saida, _ = rodar_python([conversor, fonte], raiz)
        gerado = os.path.join(raiz, "demandas", "doc.docx")
        import zipfile
        try:
            with zipfile.ZipFile(gerado) as z:
                corpo = z.read("word/document.xml").decode("utf-8")
        except Exception as erro_zip:
            corpo = repr(erro_zip)
        caso("pdf: converte markdown em .docx com título, tabela que não parte e cabeçalho repetido",
             codigo == 0 and "Parecer de exemplo" in corpo and "w:cantSplit" in corpo and "w:tblHeader" in corpo,
             saida + corpo[:200])

        config(raiz, {"abertura": {"git_pull": False},
                      "modulos": {"pdf": {"ligado": True, "motor": "libreoffice",
                                          "libreoffice": os.path.join(raiz, "nao-existe", "soffice")}}})
        os.remove(gerado)
        codigo, saida, _ = rodar_python([conversor, fonte, "--pdf"], raiz)
        caso("pdf: sem motor de PDF, entrega o .docx e diz o que faltou (sai 3)",
             codigo == 3 and "não achei o LibreOffice" in saida and os.path.isfile(gerado)
             and not os.path.exists(os.path.join(raiz, "demandas", "doc.pdf")), saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


def testes_modulo_infografico():
    exemplo = os.path.join(RAIZ, ".claude", "skills", "infografico", "exemplo-tempo-de-atendimento.json")
    raiz = caderno()
    try:
        saida_html = os.path.join(raiz, "demandas", "peca.html")
        config(raiz, {"abertura": {"git_pull": False}})
        codigo, saida, _ = script("infografico.py", [exemplo, "--saida", saida_html], raiz)
        caso("infográfico: módulo desligado não gera", codigo == 0 and "desligado" in saida
             and not os.path.exists(saida_html), saida)
        config(raiz, {"abertura": {"git_pull": False}, "modulos": {"infografico": True}})
        codigo, saida, _ = script("infografico.py", [exemplo, "--saida", saida_html], raiz)
        texto = io.open(saida_html, encoding="utf-8").read() if os.path.isfile(saida_html) else ""
        import re as _re
        cores = set(c.upper() for c in _re.findall(r"#[0-9A-Fa-f]{6}\b", texto))
        neutras = {"#FFFFFF", "#F3F4F6", "#E5E7EB", "#1F2937", "#6B7280", "#3B5B7A", "#E8EEF4"}
        caso("infográfico: o HTML sai com os números e só com a paleta neutra do modelo",
             codigo == 0 and "-48%" in texto and "{{" not in texto and cores and cores <= neutras,
             saida + str(cores - neutras))
        ruim = escrever(raiz, "local/ruim.json", json.dumps({"numeros": [{"valor": "1"}] * 5}))
        codigo, saida, _ = script("infografico.py", [ruim], raiz)
        caso("infográfico: descrição sem título ou com números demais é recusada (sai 2)",
             codigo == 2 and "falta o título" in saida and "no máximo 4" in saida, saida)
    finally:
        shutil.rmtree(raiz, ignore_errors=True)


def main():
    for bloco in (testes_log_acao, testes_cobrar_diario, testes_abrir_dia, testes_sonda_e_fila, testes_plano_e_briefing, testes_curador_e_revisao, testes_guarda_instrucao,
                  testes_valida_pbir, testes_guarda_escrita, testes_executar, testes_registro,
                  testes_diario_automatico, testes_fechamento_e_mascara, testes_pre_commit,
                  testes_settings_e_config, testes_metodo,
                  testes_modulos_mecanismo, testes_modulo_prazos,
                  testes_modulo_iniciativas, testes_modulo_fechamento_iniciativa,
                  testes_modulo_horas, testes_modulo_bpmn,
                  testes_modulo_pdf, testes_modulo_infografico):
        try:
            bloco()
        except Exception as erro:  # um bloco quebrado nao esconde os outros
            caso("%s (erro interno da bateria)" % bloco.__name__, False, repr(erro))

    falhas = [r for r in RESULTADOS if r[1] == "FALHOU"]
    for nome, estado, detalhe in RESULTADOS:
        print("  %-7s %s" % (estado, nome))
        if detalhe and (estado != "OK") and (VERBOSO or estado == "PULOU"):
            print("          %s" % detalhe[:300])
    print("%d casos, %d falha(s)." % (len(RESULTADOS), len(falhas)))
    if falhas and not VERBOSO:
        print("Rode com -v para ver o detalhe de cada falha.")
    return 1 if falhas else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
