#!/usr/bin/env python3
"""Conferencia do caderno: so le, e devolve OK, FALTA ou AVISO com o comando de correcao.

Chamado pelo verificar.cmd (que confere o Python antes de chegar aqui), pelo instalar.cmd e pelo
atualizar.cmd no fim. Roda tambem direto, em qualquer sistema:

    python .claude/scripts/manutencao/verificar.py

FALTA conta como problema e faz o script sair com 1. AVISO e informacao: algo opcional que nao
esta ligado, ou um item que merece um olhar, e nao impede o caderno de funcionar.

Nada aqui escreve no caderno. A bateria dos hooks roda num caderno de mentira em pasta
temporaria, e todo Python filho roda sem gravar __pycache__.
"""
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import _manifesto  # noqa: E402
from _manifesto import RAIZ, _config  # noqa: E402

ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8", GIT_TERMINAL_PROMPT="0")
WINDOWS = os.name == "nt"
CONTA = {"FALTA": 0, "AVISO": 0}
N = [1]  # o passo 1 (Python) e do .cmd; aqui comeca no 2 quando chamado por ele


def titulo(texto):
    N[0] += 1
    print("\n  [%d] %s" % (N[0], texto))


def ok(texto="OK"):
    print("      OK" + ("" if texto == "OK" else ", " + texto))


def falta(texto, correcao=""):
    CONTA["FALTA"] += 1
    print("      FALTA. " + texto)
    if correcao:
        print("        " + correcao)


def aviso(texto, correcao=""):
    CONTA["AVISO"] += 1
    print("      AVISO. " + texto)
    if correcao:
        print("        " + correcao)


def rodar(args, timeout=120):
    try:
        r = subprocess.run(args, capture_output=True, timeout=timeout, env=ENV, cwd=RAIZ,
                           stdin=subprocess.DEVNULL)
        return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
    except FileNotFoundError:
        return None, "", ""
    except subprocess.TimeoutExpired:
        return -1, "", "tempo esgotado"


def passo_git():
    titulo("Git")
    codigo, saida, _ = rodar(["git", "--version"], 20)
    if codigo != 0:
        falta("Sem o Git o caderno funciona, mas perde o histórico, a sincronização e a trava de commit.",
              "Instale com:  winget install --id Git.Git -e --source winget" if WINDOWS
              else "Instale pelo gerenciador de pacotes do sistema (por exemplo apt install git).")
        return False
    ok(saida.strip().replace("git version ", "versão "))
    return True


def passo_claude():
    titulo("Claude Code")
    if shutil.which("claude"):
        ok()
        return
    aviso("Não achei o comando claude. Se você abre o Claude Code pelo aplicativo ou por atalho, "
          "está tudo bem e pode ignorar.",
          "Para instalar pelo terminal (PowerShell):  irm https://claude.ai/install.ps1 | iex" if WINDOWS
          else "Para instalar pelo terminal:  curl -fsSL https://claude.ai/install.sh | bash")


def passo_trava(tem_git):
    titulo("Repositório git e trava de commit")
    if not tem_git:
        aviso("Pulei, porque o Git não está instalado.")
        return
    if not os.path.exists(os.path.join(RAIZ, ".git")):
        aviso("Esta pasta ainda não é um repositório git. O caderno funciona, sem histórico e sem a trava.",
              "Para ligar:  git init  e depois rode o instalar de novo.")
        return
    _, saida, _ = rodar(["git", "-C", RAIZ, "config", "--get", "core.hooksPath"], 20)
    if saida.strip().replace("\\", "/").rstrip("/") != ".githooks":
        falta("A trava de segredo no commit está desligada.",
              "Ligue com:  git config core.hooksPath .githooks")
        return
    ok("trava de segredo ligada")


def passo_ferramenta(manifesto):
    titulo("Ferramenta completa (sistema/ferramenta.json, versão %s)" % manifesto["versao"])
    ativos = _manifesto.itens_ativos(manifesto, RAIZ)
    faltando = [rel for rel in ativos if not os.path.exists(os.path.join(RAIZ, rel))]
    if faltando:
        falta("%d item(ns) da ferramenta não estão no disco: %s" % (len(faltando), ", ".join(faltando[:8])
              + (" e mais %d" % (len(faltando) - 8) if len(faltando) > 8 else "")),
              "Reponha com o atualizar.cmd, ou desligue a frente ou o módulo em sistema/config.json se o tirou de propósito.")
    else:
        ok("%d itens no lugar" % len(ativos))

    conhecidos = set(_manifesto.todos_os_itens(manifesto))
    soltos = []
    for pasta, filtro in ((".claude/skills", None), (".claude/agents", ".md"), (".claude/rules", ".md"),
                          (".claude/hooks", ".py"), (".claude/scripts", None)):
        base = os.path.join(RAIZ, pasta)
        if not os.path.isdir(base):
            continue
        for nome in sorted(os.listdir(base)):
            if nome.startswith((".", "__")) or (filtro and not nome.endswith(filtro)):
                continue
            rel = "%s/%s" % (pasta, nome)
            if rel not in conhecidos:
                soltos.append(rel)
    if soltos:
        aviso("Item fora do manifesto, que a atualização não toca: %s." % ", ".join(soltos),
              "Se é seu, está certo assim. Se veio do modelo, falta acrescentá-lo em sistema/ferramenta.json.")


def passo_conteudo(manifesto):
    titulo("Pastas do seu conteúdo")
    faltando = [p for p in manifesto["conteudo"] if not os.path.isdir(os.path.join(RAIZ, p))]
    if faltando:
        falta("Faltam as pastas: %s." % ", ".join(faltando),
              "Crie com:  mkdir %s" % " ".join(faltando))
    else:
        ok(", ".join(manifesto["conteudo"]))


def passo_config():
    titulo("Configuração (sistema/config.json e sistema/config.local.json)")
    problemas = _config.problemas(RAIZ)
    for p in problemas:
        falta(p, "Peça ao Claude: \"confere o sistema/config.json e corrige o formato\".")
    cfg = _config.carregar(RAIZ)
    repo = _config.repo_trabalho(cfg)
    if repo and not os.path.isdir(repo):
        falta("O repositório de trabalho configurado não existe nesta máquina: %s" % repo,
              "Corrija registro.repo_trabalho no sistema/config.local.json, ou deixe vazio.")
    if not os.path.isfile(os.path.join(RAIZ, "sistema", "config.local.json")):
        aviso("Ainda não existe a configuração desta máquina. Sem ela valem os padrões, o que é normal.",
              "Para criar:  copie sistema/config.local.exemplo.json para sistema/config.local.json")
    modulos = [m for m, v in _manifesto.modulos_ligados(RAIZ).items() if v]
    if "fechamento_iniciativa" in modulos and "iniciativas" not in modulos:
        aviso("O módulo fechamento_iniciativa está ligado e o iniciativas não. Sem o índice de "
              "iniciativas não há o que fechar.",
              "Ligue modulos.iniciativas.ligado em sistema/config.json, ou desligue o fechamento_iniciativa.")
    if "pdf" in modulos:
        import importlib.util
        if importlib.util.find_spec("docx") is None:
            aviso("O módulo pdf está ligado e o pacote python-docx não está instalado. A conversão "
                  "vai parar com essa mesma mensagem.",
                  "Instale com:  python -m pip install python-docx")
    if not problemas and (not repo or os.path.isdir(repo)):
        frentes = [f for f, v in _manifesto.frentes_ligadas(RAIZ).items() if v]
        ok("frentes ligadas: %s; módulos ligados: %s" % (", ".join(frentes) or "nenhuma",
                                                         ", ".join(modulos) or "nenhum"))


def passo_persona():
    titulo("Persona global (~/.claude/CLAUDE.md)")
    if os.path.isfile(os.path.join(os.path.expanduser("~"), ".claude", "CLAUDE.md")):
        ok()
        return
    aviso("A persona global não existe. O caderno funciona; ela só deixa o Claude com o seu jeito em todo projeto.",
          "Copie conhecimento/modelos/CLAUDE-global.md para ~/.claude/CLAUDE.md e troque os campos entre <>.")


def passo_bateria():
    titulo("Bateria de teste dos hooks")
    codigo, saida, erro = rodar([sys.executable, "-B", os.path.join(RAIZ, ".claude", "scripts",
                                                                     "testes_hooks", "conferir.py")], 300)
    resumo = [l.strip() for l in saida.splitlines() if "casos" in l]
    if codigo == 0:
        ok(resumo[-1] if resumo else "")
        pulados = [l.strip() for l in saida.splitlines() if l.strip().startswith("PULOU")]
        for p in pulados:
            aviso(p)
        return
    falhas = [l.strip() for l in saida.splitlines() if l.strip().startswith("FALHOU")]
    falta("%s" % (resumo[-1] if resumo else (erro.strip().splitlines() or ["a bateria não rodou"])[-1]),
          "Veja o detalhe com:  python .claude/scripts/testes_hooks/conferir.py -v")
    for f in falhas[:6]:
        print("          " + f)


def passo_lint():
    if not _manifesto.frentes_ligadas(RAIZ).get("powerbi"):
        return
    conferir = os.path.join(RAIZ, ".claude", "scripts", "testes_lint", "conferir.py")
    if not os.path.isfile(conferir):
        return
    titulo("Teste do lint de DAX e M (frente Power BI)")
    codigo, saida, _ = rodar([sys.executable, "-B", conferir], 120)
    if codigo == 0:
        ok("%d arquivos de teste conferidos" % len([l for l in saida.splitlines() if l.strip().endswith("OK")]))
    else:
        falta("O lint de formatação não bate com o esperado.",
              "Veja o detalhe com:  python .claude/scripts/testes_lint/conferir.py")


def passo_caminhos():
    titulo("Caminhos e wikilinks citados nas ferramentas")
    codigo, saida, _ = rodar([sys.executable, "-B", os.path.join(RAIZ, ".claude", "scripts",
                                                                 "checar_caminhos.py")], 120)
    if codigo == 0:
        ok("nenhuma referência quebrada")
        return
    linhas = [l for l in saida.splitlines() if "sem destino" in l]
    falta("%d referência(s) apontando para o que não existe." % len(linhas),
          "Peça ao Claude: \"roda o checar_caminhos e corrige as referências\".")
    for l in linhas[:6]:
        print("          " + l.strip())


def passo_metodo():
    titulo("Método: CLAUDE.md, regras, agentes e roteamento")
    codigo, saida, _ = rodar([sys.executable, "-B", os.path.join(RAIZ, ".claude", "scripts",
                                                                 "checar_metodo.py")], 120)
    if codigo == 0:
        ok("CLAUDE.md no teto, regras alcançáveis, agentes com memória e roteamento em dia")
        return
    linhas = [l.strip() for l in saida.splitlines() if l.strip() and not l.strip().endswith("achado(s).")]
    dica = "Peça ao Claude: \"roda o checar_metodo e corrige o que ele apontar\"."
    if os.path.isfile(os.path.join(RAIZ, "CLAUDE.md.novo")):
        dica = ("Você acabou de atualizar e o seu CLAUDE.md ficou como estava. Peça ao Claude: "
                "\"compara o CLAUDE.md com o CLAUDE.md.novo e traz as regras novas\".")
    falta("%d ponto(s) do método fora do lugar." % len(linhas), dica)
    for l in linhas[:6]:
        print("          " + l)


def passo_erros_hooks():
    """Hook com defeito libera a chamada em vez de derrubar a sessao, e anota o erro. Este
    passo e quem le essa anotacao, para o defeito nao ficar invisivel."""
    titulo("Erros dos hooks (local/.log/erros-hooks.log)")
    caminho = os.path.join(RAIZ, "local", ".log", "erros-hooks.log")
    try:
        with open(caminho, encoding="utf-8", errors="replace") as fh:
            linhas = [l.strip() for l in fh if l.strip()]
    except OSError:
        linhas = []
    import datetime as _dt
    limite = (_dt.date.today() - _dt.timedelta(days=7)).strftime("%Y-%m-%d")
    recentes = [l for l in linhas if l[:10] >= limite]
    if not recentes:
        ok("nenhum erro nos últimos 7 dias")
        return
    aviso("%d erro(s) de hook nos últimos 7 dias. O hook liberou a chamada em vez de travar, "
          "então a proteção dele não valeu nessas vezes." % len(recentes),
          "Peça ao Claude: \"olha o local/.log/erros-hooks.log e corrige o hook\".")
    for l in recentes[-5:]:
        print("          " + l)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    pelo_cmd = "--do-cmd" in argv
    if not pelo_cmd:
        N[0] = 0
        print("  Conferência do caderno em %s" % RAIZ)
        print("  Isto não muda nada. Só olha e conta o que está de pé.")
        titulo("Python")
        ok("versão %d.%d.%d" % sys.version_info[:3])

    tem_git = passo_git()
    passo_claude()
    passo_trava(tem_git)
    try:
        manifesto = _manifesto.carregar(RAIZ)
    except _manifesto.ManifestoInvalido as erro:
        titulo("Manifesto da ferramenta")
        falta(str(erro), "Sem ele não dá para conferir nem atualizar. Peça ao Claude para olhar o sistema/ferramenta.json.")
        manifesto = None
    if manifesto:
        passo_ferramenta(manifesto)
        passo_conteudo(manifesto)
    passo_config()
    passo_persona()
    passo_bateria()
    passo_lint()
    passo_caminhos()
    passo_metodo()
    passo_erros_hooks()

    print("\n  ------------------------------------------------------------")
    if CONTA["FALTA"] == 0:
        print("   Tudo certo%s. Abra o GUIA.md e comece." %
              (" (com %d aviso(s), que não impedem nada)" % CONTA["AVISO"] if CONTA["AVISO"] else ""))
    else:
        print("   %d ponto(s) precisam de atenção, marcados com FALTA acima." % CONTA["FALTA"])
        print("   Se não souber o que fazer, abra o Claude Code nesta pasta e diga:")
        print("   \"roda o verificar e me explica o que falta\".")
    print("  ------------------------------------------------------------")
    return 1 if CONTA["FALTA"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
