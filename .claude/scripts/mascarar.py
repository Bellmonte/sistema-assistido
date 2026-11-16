#!/usr/bin/env python3
"""Mascara segredo e dado pessoal no texto que vai sair da maquina.

Usa os mesmos detectores da barreira de escrita e da trava de commit (_comum.py e
_dados_pessoais.py), para os tres pontos enxergarem a mesma coisa. Quem gera texto para fora (a
skill publicar, o fechamento, a daily, um e-mail, um relatorio) passa o texto por aqui antes.

    python .claude/scripts/mascarar.py < texto.md            mascara a entrada e devolve na saida
    python .claude/scripts/mascarar.py arquivo.md            mascara e devolve na saida, sem mexer no arquivo
    python .claude/scripts/mascarar.py --conferir arquivo.md so conta o que acharia, sai 1 se achar
    python .claude/scripts/mascarar.py --no-lugar arquivo.md troca no proprio arquivo, com copia antes

Segredo vira <TOKEN> inteiro, porque metade de uma chave ja e pista. Dado pessoal fica com comeco
e fim (123.xxx.xxx-09, fu***@dominio), porque quem recebe costuma ja ter o dado e precisa
conferir que a linha fala da pessoa certa. Na mascara todo tipo vale, inclusive os desligados na
barreira: mascarar a mais nunca vaza nada. O que vem do config e a lista de e-mails permitidos e
os padroes extras de barreira.dados_pessoais.

A copia de seguranca do --no-lugar fica em local/backup-mascara/, fora do git. Linha com
allowlist-secret ou allowlist-pessoal fica como esta.

A contagem vai para a saida de erro, entao a saida padrao e so o texto mascarado.
"""
import argparse
import io
import os
import shutil
import sys
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
# CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
RAIZ = os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))
import _comum  # noqa: E402
import _config  # noqa: E402
import _dados_pessoais  # noqa: E402


def regras(raiz=RAIZ):
    pessoais = _config.secao(_config.carregar(raiz), "barreira").get("dados_pessoais") or {}
    return dict(_dados_pessoais.TUDO,
                emails_permitidos=pessoais.get("emails_permitidos",
                                               _dados_pessoais.PADRAO_REGRAS["emails_permitidos"]),
                padroes_extras=pessoais.get("padroes_extras") or [])


def mascarar(texto, r=None):
    """Texto mascarado e a contagem por tipo, segredo e dado pessoal juntos."""
    texto, contagem = _comum.mascarar_segredos(texto)
    texto, pessoais = _dados_pessoais.mascarar(texto, r or regras())
    for tipo, n in pessoais.items():
        contagem[tipo] = contagem.get(tipo, 0) + n
    return texto, contagem


def resumo(contagem):
    if not contagem:
        return "nada a mascarar"
    return ", ".join("%s: %d" % (t, n) for t, n in sorted(contagem.items()))


def ler(caminho):
    with io.open(caminho, encoding="utf-8-sig", errors="replace") as fh:
        return fh.read()


def main(argv=None):
    p = argparse.ArgumentParser(description="Mascara segredo e dado pessoal.")
    p.add_argument("arquivos", nargs="*")
    p.add_argument("--conferir", action="store_true", help="só conta, não troca nada")
    p.add_argument("--no-lugar", action="store_true", help="troca no próprio arquivo, com cópia antes")
    a = p.parse_args(argv)
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="replace", newline="\n")
    r = regras()

    if not a.arquivos:
        texto = sys.stdin.buffer.read().decode("utf-8-sig", "replace")
        saida, contagem = mascarar(texto, r)
        if not a.conferir:
            sys.stdout.write(saida)
        sys.stderr.write("mascarar: %s\n" % resumo(contagem))
        return 1 if (a.conferir and contagem) else 0

    achou = False
    pasta_copia = os.path.join(RAIZ, "local", "backup-mascara", datetime.now().strftime("%Y-%m-%d-%H%M%S"))
    for caminho in a.arquivos:
        try:
            texto = ler(caminho)
        except OSError as erro:
            sys.stderr.write("mascarar: não consegui ler %s (%s)\n" % (caminho, erro))
            return 2
        saida, contagem = mascarar(texto, r)
        achou = achou or bool(contagem)
        sys.stderr.write("mascarar: %s: %s\n" % (caminho, resumo(contagem)))
        if a.conferir:
            continue
        if a.no_lugar:
            if contagem:
                os.makedirs(pasta_copia, exist_ok=True)
                shutil.copy2(caminho, os.path.join(pasta_copia, os.path.basename(caminho)))
                with io.open(caminho, "w", encoding="utf-8", newline="") as fh:
                    fh.write(saida)
        else:
            sys.stdout.write(saida)
    if a.no_lugar and achou and not a.conferir:
        sys.stderr.write("mascarar: cópia do original em %s\n" % os.path.relpath(pasta_copia, RAIZ))
    return 1 if (a.conferir and achou) else 0


if __name__ == "__main__":
    sys.exit(main())
