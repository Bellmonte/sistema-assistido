#!/usr/bin/env python3
"""Atualiza a ferramenta do caderno sem encostar no conteudo.

Pensado para quem criou o proprio caderno pelo "Use this template" do GitHub, e por isso nao
tem como fazer `git pull` do modelo: o repositorio dele nasceu sem ligacao com o original. O
atualizador busca a versao nova, le nela o sistema/ferramenta.json (a fronteira entre
ferramenta e conteudo) e aplica so a parte de ferramenta.

De onde vem a versao nova, na ordem:
1. `--de PASTA` ou `--zip ARQUIVO`, para quem ja tem a versao nova no disco;
2. o remoto git com o nome de atualizacao.remoto_git do config (padrao `upstream`), se existir;
3. o zip da branch no GitHub, em atualizacao.repositorio_github.

O que acontece com cada coisa:
- ferramenta: backup datado em local/backup-ferramenta/, depois troca por inteiro. Item que a
  versao nova deixou de ter sai, e fica so no backup. Frente desligada no config nao e tocada.
- preservar: a sua versao fica; se a do modelo e diferente, ela vai ao lado como .novo. Arquivo
  que voce nao tem e copiado. O .gitignore recebe no fim as linhas novas, sem perder nenhuma.
- conteudo, e tudo que nao esta no manifesto: nunca e tocado.

    python .claude/scripts/manutencao/atualizar.py              busca, mostra o plano e pede OK
    python .claude/scripts/manutencao/atualizar.py --simular    so mostra o plano
    python .claude/scripts/manutencao/atualizar.py --sim        aplica sem perguntar

Nada e commitado. No fim, o git status mostra o que mudou e a publicacao fica com voce.
"""
import argparse
import io
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import _manifesto  # noqa: E402
from _manifesto import RAIZ, _config  # noqa: E402

ENV = dict(os.environ, GIT_TERMINAL_PROMPT="0", PYTHONDONTWRITEBYTECODE="1")


class Parar(Exception):
    pass


def git(*args, timeout=120):
    return subprocess.run(["git", "-C", RAIZ] + list(args), capture_output=True, text=True,
                          timeout=timeout, env=ENV, stdin=subprocess.DEVNULL)


def extrair(zip_caminho, destino):
    """Extrai o zip recusando entrada que escape da pasta, e devolve a raiz do modelo nele."""
    with zipfile.ZipFile(zip_caminho) as z:
        for info in z.infolist():
            nome = info.filename.replace("\\", "/")
            if nome.startswith("/") or ".." in nome.split("/") or ":" in nome:
                raise Parar("o zip tem um caminho suspeito (%s) e foi recusado" % nome)
        z.extractall(destino)
    itens = [n for n in os.listdir(destino) if not n.startswith(".")]
    if len(itens) == 1 and os.path.isdir(os.path.join(destino, itens[0])):
        return os.path.join(destino, itens[0])  # zip do GitHub vem com uma pasta por cima
    return destino


def obter_versao_nova(args, temp):
    if args.de:
        pasta = os.path.abspath(args.de)
        if not os.path.isfile(os.path.join(pasta, _manifesto.CAMINHO)):
            raise Parar("a pasta %s não tem o sistema/ferramenta.json" % pasta)
        return pasta, "da pasta %s" % pasta
    if args.zip:
        return extrair(args.zip, os.path.join(temp, "zip")), "do arquivo %s" % args.zip

    cfg = _config.secao(_config.carregar(RAIZ), "atualizacao")
    remoto = cfg.get("remoto_git") or "upstream"
    branch = cfg.get("branch") or "main"
    try:
        tem_remoto = git("remote", "get-url", remoto, timeout=20).returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        tem_remoto = False
    if tem_remoto:
        print("  Buscando a versão nova no remoto git '%s', branch %s..." % (remoto, branch))
        r = git("fetch", "--quiet", remoto, branch)
        if r.returncode != 0:
            raise Parar("o git fetch do remoto '%s' falhou: %s" % (remoto, (r.stderr or "").strip()[:200]))
        zip_caminho = os.path.join(temp, "modelo.zip")
        r = git("archive", "--format=zip", "-o", zip_caminho, "FETCH_HEAD")
        if r.returncode != 0:
            raise Parar("o git archive falhou: %s" % (r.stderr or "").strip()[:200])
        return extrair(zip_caminho, os.path.join(temp, "zip")), "do remoto git '%s' (%s)" % (remoto, branch)

    repo = cfg.get("repositorio_github") or "Bellmonte/sistema-assistido"
    url = "https://codeload.github.com/%s/zip/refs/heads/%s" % (repo, branch)
    print("  Baixando a versão nova de github.com/%s, branch %s..." % (repo, branch))
    zip_caminho = os.path.join(temp, "modelo.zip")
    try:
        pedido = urllib.request.Request(url, headers={"User-Agent": "sistema-assistido-atualizar"})
        with urllib.request.urlopen(pedido, timeout=90) as resp, open(zip_caminho, "wb") as fh:
            shutil.copyfileobj(resp, fh)
    except Exception as erro:
        raise Parar("não consegui baixar (%s). Confira a internet, ou baixe o zip na página do "
                    "repositório e rode de novo com --zip <arquivo>." % erro)
    return extrair(zip_caminho, os.path.join(temp, "zip")), "de github.com/%s (%s)" % (repo, branch)


def arquivo_igual(a, b):
    """Compara conteudo ignorando so a diferenca de fim de linha (CRLF do Windows e LF do zip)."""
    try:
        with open(a, "rb") as fa, open(b, "rb") as fb:
            x, y = fa.read(), fb.read()
    except OSError:
        return False
    return x == y or x.replace(b"\r\n", b"\n") == y.replace(b"\r\n", b"\n")


def iguais(a, b):
    if os.path.isdir(a) != os.path.isdir(b):
        return False
    if os.path.isfile(a):
        return arquivo_igual(a, b)

    def listar(base):
        saida = set()
        for atual, pastas, nomes in os.walk(base):
            pastas[:] = [p for p in pastas if p != "__pycache__"]
            for nome in nomes:
                saida.add(os.path.relpath(os.path.join(atual, nome), base))
        return saida
    la, lb = listar(a), listar(b)
    return la == lb and all(arquivo_igual(os.path.join(a, r), os.path.join(b, r)) for r in la)


def garantir_crlf_nos_cmd(caminho):
    """O cmd do Windows precisa de CRLF; um zip sem os atributos do git pode trazer LF."""
    alvos = [caminho] if os.path.isfile(caminho) else [
        os.path.join(d, n) for d, _, ns in os.walk(caminho) for n in ns]
    for alvo in alvos:
        if not alvo.lower().endswith(".cmd"):
            continue
        with open(alvo, "rb") as fh:
            dados = fh.read()
        normal = dados.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        if normal != dados:
            with open(alvo, "wb") as fh:
                fh.write(normal)


def linhas_novas_do_gitignore(local, novo):
    try:
        with io.open(local, encoding="utf-8") as fh:
            meus = {l.strip() for l in fh}
    except OSError:
        meus = set()
    with io.open(novo, encoding="utf-8") as fh:
        return [l.rstrip("\n") for l in fh if l.strip() and not l.lstrip().startswith("#")
                and l.strip() not in meus]


def montar_plano(novo_raiz):
    try:
        antigo = _manifesto.carregar(RAIZ)
    except _manifesto.ManifestoInvalido:
        antigo = None  # caderno anterior ao manifesto: so a versao nova manda
    novo = _manifesto.carregar(novo_raiz)
    ligadas = _manifesto.frentes_ligadas(RAIZ)

    def ativos(manifesto):
        saida = []
        for grupo, itens in manifesto["grupos"].items():
            if grupo in ligadas and not ligadas[grupo]:
                continue
            saida.extend(itens)
        return saida

    ausentes = [rel for rel in novo["grupos"]["nucleo"] if not os.path.exists(os.path.join(novo_raiz, rel))]
    if ausentes:
        raise Parar("a versão nova está incompleta, faltam %s. Nada foi mudado." % ", ".join(ausentes[:5]))

    plano = {"trocar": [], "igual": [], "remover": [], "copiar": [], "lado_a_lado": [], "gitignore": [],
             "versao_antiga": antigo["versao"] if antigo else "sem manifesto", "versao_nova": novo["versao"]}
    for rel in ativos(novo):
        origem, destino = os.path.join(novo_raiz, rel), os.path.join(RAIZ, rel)
        if not os.path.exists(origem):
            continue
        if os.path.exists(destino) and iguais(origem, destino):
            plano["igual"].append(rel)
        else:
            plano["trocar"].append(rel)
    if antigo:
        todos_novos = set(_manifesto.todos_os_itens(novo))
        plano["remover"] = [rel for rel in ativos(antigo)
                            if rel not in todos_novos and os.path.exists(os.path.join(RAIZ, rel))]

    arquivos = list(novo["preservar_arquivos"])
    for pasta in novo["preservar_pastas"]:
        base = os.path.join(novo_raiz, pasta)
        for atual, _, nomes in os.walk(base):
            for nome in nomes:
                arquivos.append(os.path.relpath(os.path.join(atual, nome), novo_raiz).replace("\\", "/"))
    for rel in arquivos:
        origem, destino = os.path.join(novo_raiz, rel), os.path.join(RAIZ, rel)
        if not os.path.isfile(origem):
            continue
        if rel == ".gitignore" and os.path.isfile(destino):
            plano["gitignore"] = linhas_novas_do_gitignore(destino, origem)
        elif not os.path.exists(destino):
            plano["copiar"].append(rel)
        elif not arquivo_igual(origem, destino):
            ja_ao_lado = destino + ".novo"
            if os.path.isfile(ja_ao_lado) and arquivo_igual(origem, ja_ao_lado):
                continue  # a mesma versao nova ja esta ao lado, esperando a sua comparacao
            plano["lado_a_lado"].append(rel)
    # semear: o modelo traz o arquivo que falta (o indice de memoria de um agente novo) e nunca
    # compara com o que ja existe, porque ali o arquivo muda com o uso e a diferenca e esperada
    for pasta in novo.get("semear_pastas", []):
        base = os.path.join(novo_raiz, pasta)
        for atual, _, nomes in os.walk(base):
            for nome in nomes:
                rel = os.path.relpath(os.path.join(atual, nome), novo_raiz).replace("\\", "/")
                if not os.path.exists(os.path.join(RAIZ, rel)):
                    plano["copiar"].append(rel)
    return plano


def mostrar(plano, fonte):
    print("\n  Versão nova vinda %s." % fonte)
    print("  Ferramenta: %s -> %s" % (plano["versao_antiga"], plano["versao_nova"]))

    def bloco(titulo, itens):
        if itens:
            print("\n  %s (%d):" % (titulo, len(itens)))
            for rel in itens[:40]:
                print("    " + rel)
            if len(itens) > 40:
                print("    ... e mais %d" % (len(itens) - 40))
    bloco("Trocado pela versão nova", plano["trocar"])
    bloco("Sai, porque a versão nova não tem mais (fica no backup)", plano["remover"])
    bloco("Copiado, porque você ainda não tem", plano["copiar"])
    bloco("Mantido o seu, com a versão nova ao lado como .novo", plano["lado_a_lado"])
    bloco("Linhas acrescentadas no fim do seu .gitignore", plano["gitignore"])
    print("\n  Sem mudança: %d item(ns) da ferramenta já estão iguais." % len(plano["igual"]))
    print("  Nunca tocado: o seu conteúdo (demandas, diario, conhecimento, gerencial, contexto,")
    print("  local, espelho) e tudo que não está no sistema/ferramenta.json.")


def copiar(origem, destino):
    os.makedirs(os.path.dirname(destino) or ".", exist_ok=True)
    if os.path.isdir(origem):
        shutil.copytree(origem, destino, ignore=shutil.ignore_patterns("__pycache__"))
    else:
        shutil.copy2(origem, destino)


def apagar(caminho):
    if os.path.isdir(caminho):
        shutil.rmtree(caminho)
    elif os.path.exists(caminho):
        os.remove(caminho)


def aplicar(plano, novo_raiz):
    selo = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    backup = os.path.join(RAIZ, "local", "backup-ferramenta", selo)
    for rel in plano["trocar"] + plano["remover"] + ([".gitignore"] if plano["gitignore"] else []):
        atual = os.path.join(RAIZ, rel)
        if os.path.exists(atual):
            copiar(atual, os.path.join(backup, rel))
    print("\n  Backup da ferramenta atual em local/backup-ferramenta/%s" % selo)

    # apaga antes de copiar, de proposito: copiar por cima deixaria para tras arquivo que a
    # versao nova removeu, e script velho esquecido na pasta um dia e chamado por engano
    for rel in plano["trocar"]:
        destino = os.path.join(RAIZ, rel)
        apagar(destino)
        copiar(os.path.join(novo_raiz, rel), destino)
        garantir_crlf_nos_cmd(destino)
    for rel in plano["remover"]:
        apagar(os.path.join(RAIZ, rel))
    for rel in plano["copiar"]:
        copiar(os.path.join(novo_raiz, rel), os.path.join(RAIZ, rel))
        garantir_crlf_nos_cmd(os.path.join(RAIZ, rel))
    for rel in plano["lado_a_lado"]:
        shutil.copy2(os.path.join(novo_raiz, rel), os.path.join(RAIZ, rel + ".novo"))
    if plano["gitignore"]:
        with io.open(os.path.join(RAIZ, ".gitignore"), "a", encoding="utf-8", newline="\n") as fh:
            fh.write("\n# acrescentado pela atualizacao de %s\n" % selo[:10])
            fh.write("\n".join(plano["gitignore"]) + "\n")
    print("  Pronto: %d trocado(s), %d removido(s), %d copiado(s), %d .novo para comparar."
          % (len(plano["trocar"]), len(plano["remover"]), len(plano["copiar"]), len(plano["lado_a_lado"])))


def aviso_de_alteracao_local(plano):
    try:
        r = git("status", "--porcelain", "--", *plano["trocar"], *plano["remover"], timeout=30)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return
    mexidos = [l[3:] for l in r.stdout.splitlines() if l.strip()] if r.returncode == 0 else []
    if mexidos:
        print("\n  ATENÇÃO: você tem alteração sem commit em arquivo de ferramenta:")
        for rel in mexidos[:15]:
            print("    " + rel)
        print("  Ela vai para o backup e é substituída pela versão nova.")


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    p = argparse.ArgumentParser(description="Atualiza a ferramenta do caderno sem tocar no conteúdo.")
    p.add_argument("--de", help="pasta com a versão nova já baixada")
    p.add_argument("--zip", help="zip da versão nova já baixado")
    p.add_argument("--simular", action="store_true", help="só mostra o plano")
    p.add_argument("--sim", action="store_true", help="aplica sem pedir confirmação")
    args = p.parse_args(argv)

    if args.de and os.path.abspath(args.de) == RAIZ:
        print("  A pasta da versão nova é a própria pasta do caderno. Nada a fazer.")
        return 1
    temp = tempfile.mkdtemp(prefix="atualizar-caderno-")
    try:
        novo_raiz, fonte = obter_versao_nova(args, temp)
        plano = montar_plano(novo_raiz)
        mostrar(plano, fonte)
        if not (plano["trocar"] or plano["remover"] or plano["copiar"] or plano["lado_a_lado"]
                or plano["gitignore"]):
            print("\n  A ferramenta já está na versão nova. Nada a fazer.")
            return 0
        aviso_de_alteracao_local(plano)
        if args.simular:
            print("\n  Simulação: nada foi mudado.")
            return 0
        if not args.sim:
            try:
                resposta = input("\n  Digite S e Enter para aplicar, ou só Enter para desistir: ")
            except EOFError:
                resposta = ""
            if resposta.strip().lower() not in ("s", "sim"):
                print("  Desistiu. Nada foi mudado.")
                return 0
        aplicar(plano, novo_raiz)
    except (Parar, _manifesto.ManifestoInvalido) as erro:
        print("\n  A atualização parou: %s" % erro)
        print("  Se não souber o que fazer, abra o Claude Code nesta pasta e diga:")
        print("  \"o atualizar falhou\", e cole esta mensagem.")
        return 1
    finally:
        shutil.rmtree(temp, ignore_errors=True)

    if plano["lado_a_lado"]:
        print("\n  Para trazer o que mudou num arquivo .novo, peça ao Claude:")
        print("  \"compara o CLAUDE.md com o CLAUDE.md.novo e traz o que for da ferramenta\".")
        print("  Depois apague o .novo.")
    print("\n  Conferindo a pasta atualizada...")
    subprocess.run([sys.executable, "-B", os.path.join(RAIZ, ".claude", "scripts", "manutencao",
                                                       "verificar.py")], env=ENV)
    print("\n  Nada foi commitado. Veja o que mudou com  git status  e publique com /publicar.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
