#!/usr/bin/env python3
"""Conferencia do que esta no staging, chamada pelo .githooks/pre-commit.

E a ultima barreira, do lado do git, e usa os mesmos detectores da barreira de escrita
(_comum.py e _dados_pessoais.py). A barreira de escrita segura o caminho obvio antes de gravar; a
escrita por interpretador passa por baixo dela, e e aqui que ela para. Recusa o commit quando ve:

1. tipo de arquivo sensivel: chave, certificado, .env, credencial, copia .bak, midia pesada;
2. area local que escapou do .gitignore: local/, espelho/, o log bruto e o que barreira.fora_do_git
   listar (o LEIA-ME de cada pasta pode subir);
3. segredo com valor literal nas linhas adicionadas;
4. dado pessoal de terceiro nas linhas adicionadas, pela regua de barreira.dados_pessoais.

Linha marcada com allowlist-secret ou allowlist-pessoal passa, para exemplo em documentacao. O
relatorio nunca mostra o valor: mostra o arquivo, a linha e uma amostra mascarada.

Sai com 1 quando recusa, 0 quando passa.
"""
import fnmatch
import os
import re
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _comum  # noqa: E402
import _config  # noqa: E402
import _dados_pessoais  # noqa: E402

SENSIVEIS = (".env", ".env.*", "*.pem", "*.key", "*.pfx", "*.p12", "*.kdbx", "id_rsa*", "id_ed25519*",
             "credentials*.json", "*.bak")
EXCECOES = (".env.example", "*.env.example")
MIDIA = ("*.mp4", "*.mov", "*.mkv", "*.webm", "*.avi", "*.wav", "*.mp3", "*.m4a", "*.ogg", "*.flac")


def git(*args):
    r = subprocess.run(["git"] + list(args), capture_output=True, timeout=60)
    return r.stdout.decode("utf-8", "replace")


def tipo_sensivel(rel):
    nome = rel.rsplit("/", 1)[-1].lower()
    if any(fnmatch.fnmatch(nome, p) for p in EXCECOES):
        return ""
    if any(fnmatch.fnmatch(nome, p) for p in SENSIVEIS):
        return "arquivo de tipo sensível (chave, credencial, .env ou cópia .bak)"
    if any(fnmatch.fnmatch(nome, p) for p in MIDIA):
        return "mídia pesada, que não é versionada"
    return ""


def linhas_adicionadas():
    """{arquivo: [(numero, texto)]} das linhas adicionadas no staging."""
    saida, atual, numero = {}, None, 0
    for linha in git("diff", "--cached", "-U0", "--no-color", "--diff-filter=ACMR").splitlines():
        if linha.startswith("+++ "):
            alvo = linha[4:].strip()
            atual = alvo[2:] if alvo.startswith("b/") else None
            continue
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)", linha)
        if m:
            numero = int(m.group(1))
            continue
        if atual and linha.startswith("+") and not linha.startswith("+++"):
            saida.setdefault(atual, []).append((numero, linha[1:]))
            numero += 1
    return saida


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    raiz = git("rev-parse", "--show-toplevel").strip() or os.getcwd()
    barreira = _config.secao(_config.carregar(raiz), "barreira")
    regras = _dados_pessoais.regras(barreira.get("dados_pessoais"))
    arquivos = [a for a in git("diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines() if a]
    problemas = []

    for rel in arquivos:
        motivo = tipo_sensivel(rel)
        if motivo:
            problemas.append("%s: %s" % (rel, motivo))
        elif rel.rsplit("/", 1)[-1].upper() != "LEIA-ME.MD" and (
                _comum.fora_do_git_por_config(rel, barreira) or _comum.dentro_do_log(rel)):
            problemas.append("%s: área local, que fica fora do git" % rel)

    for rel, linhas in linhas_adicionadas().items():
        for numero, texto in linhas:
            if _comum.linhas_com_segredo(texto):
                problemas.append("%s:%d: possível segredo com valor literal" % (rel, numero))
                continue
            for tipo, amostra in _dados_pessoais.achados(texto, regras):
                problemas.append("%s:%d: dado pessoal (%s, %s)" % (rel, numero, tipo, amostra))

    if not problemas:
        return 0
    for p in problemas[:40]:
        print("  [BLOQUEADO] " + p)
    if len(problemas) > 40:
        print("  e mais %d" % (len(problemas) - 40))
    return 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except Exception as erro:  # defeito da conferencia nao vira commit liberado em silencio
        print("  [AVISO] a conferência do staging falhou (%s); a trava de segredo por padrão "
              "continua valendo." % type(erro).__name__)
        sys.exit(3)
