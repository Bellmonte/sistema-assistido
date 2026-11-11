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
from datetime import datetime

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
    caminho = os.path.join(raiz, "diario", ".log", HOJE + ".jsonl")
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

        bruto = escrever(raiz, "diario/.log/rascunho.md", "z\n")
        n = len(log_do_dia(raiz))
        hook("log_acao.py", {"tool_name": "Write", "cwd": raiz,
                             "tool_input": {"file_path": bruto, "content": "z"}}, raiz)
        caso("log_acao: escrita dentro de diario/.log fica de fora", len(log_do_dia(raiz)) == n)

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
    escrever(raiz, "diario/.log/%s.jsonl" % HOJE, "\n".join(linhas) + "\n")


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


def main():
    for bloco in (testes_log_acao, testes_cobrar_diario, testes_abrir_dia, testes_guarda_instrucao,
                  testes_valida_pbir, testes_pre_commit, testes_settings_e_config):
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
