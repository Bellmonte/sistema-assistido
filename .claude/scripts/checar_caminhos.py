#!/usr/bin/env python3
"""Acha referencia quebrada no caderno: caminho citado que nao existe e wikilink sem destino.

Skill e regra envelhecem em silencio. Uma pasta muda de nome, um modelo sai, e o texto que
manda o Claude ler aquilo continua la, apontando para o nada, ate alguem tropecar. Este script
confere o que esta escrito contra o que existe no disco.

    python .claude/scripts/checar_caminhos.py            ferramentas (.claude, CLAUDE.md, README, GUIA...)
    python .claude/scripts/checar_caminhos.py --tudo     tambem as notas (wikilinks no caderno inteiro)

Confere dois tipos de referencia:
- caminho entre crases que comeca por uma pasta conhecida do caderno (`conhecimento/...`);
- wikilink `[[nome]]`, que precisa casar com o nome de algum arquivo do caderno.

Padrao de nome nao e caminho e fica de fora: o que tem `<...>`, `AAAA`, `XXX`, `*` ou `{...}`.
So le. Sai com 1 quando acha alguma coisa, para o verificar contar.
"""
import glob
import os
import re
import sys

# CADERNO_RAIZ existe para a bateria de teste e a revisao semanal rodarem contra outro caderno
RAIZ = os.path.abspath(os.environ.get("CADERNO_RAIZ")
                       or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
PREFIXOS = ("contexto/", "conhecimento/", "demandas/", "diario/", "gerencial/", "sistema/",
            "exemplos/", ".claude/", ".githooks/")
CAMINHO = re.compile(r"`((?:%s)[^`*<>{}|\s]+)`" % "|".join(re.escape(p) for p in PREFIXOS))
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:[#|][^\]]*)?\]\]")
IGNORAR_DIRS = (".git", "local", "espelho", ".obsidian", "node_modules", "__pycache__", ".trash")
# gerado em tempo de uso e fora do git: citar e legitimo mesmo sem existir num clone limpo
GERADOS = ("diario/.log", "sistema/config.local.json", ".claude/settings.local.json", ".claude/launch.json", "gerencial/valor/rollup.md",
           "gerencial/valor/portfolio-valor.md", "gerencial/valor/indicadores-gerais.md",
           "gerencial/desempenho/registro", "gerencial/desempenho/painel")
MARCAS_DE_PADRAO = ("AAAA", "XXX", "NNN", "...", "<", "{", "*")

FERRAMENTAS = [".claude/**/*.md", ".claude/**/*.py", "CLAUDE.md", "README.md", "GUIA.md",
               "SECURITY.md", "*/LEIA-ME.md", "*/*/LEIA-ME.md", "conhecimento/INDICE.md",
               "conhecimento/padroes/*.md", "conhecimento/modelos/**/*.md"]


def arquivos(padroes):
    for padrao in padroes:
        for caminho in glob.glob(os.path.join(RAIZ, padrao), recursive=True):
            rel = os.path.relpath(caminho, RAIZ).replace("\\", "/")
            if any(rel == d or rel.startswith(d + "/") for d in IGNORAR_DIRS):
                continue
            if "/testes_" in rel:
                continue  # bateria de teste cita caminho de mentira de proposito
            if os.path.isfile(caminho):
                yield caminho, rel


def existe(rel):
    rel = rel.rstrip("/.,;:)")
    if any(m in rel for m in MARCAS_DE_PADRAO):
        return True
    if any(rel == g or rel.startswith(g) for g in GERADOS):
        return True
    return os.path.exists(os.path.join(RAIZ, rel))


def indice_de_nomes():
    nomes = set()
    for _, rel in arquivos(["**/*"]):
        semext = os.path.splitext(rel)[0].lower()
        nomes.update({rel.lower(), semext, os.path.basename(rel).lower(),
                      os.path.basename(semext)})
    return nomes


def main(argv):
    tudo = "--tudo" in argv
    alvos = list(FERRAMENTAS) + (["**/*.md"] if tudo else [])
    nomes = indice_de_nomes()

    achados, vistos = [], set()
    for caminho, rel in arquivos(alvos):
        if rel in vistos:
            continue
        vistos.add(rel)
        try:
            with open(caminho, encoding="utf-8") as fh:
                texto = fh.read()
        except (OSError, UnicodeDecodeError):
            continue
        for n, linha in enumerate(texto.splitlines(), 1):
            for m in CAMINHO.finditer(linha):
                if not existe(m.group(1)):
                    achados.append((rel, n, "caminho", m.group(1)))
            if not rel.endswith(".md"):
                continue
            # wikilink dentro de crase e exemplo de sintaxe, e nao link
            for m in WIKILINK.finditer(re.sub(r"`[^`]*`", "", linha)):
                alvo = m.group(1).strip().lower().rstrip("/\\")
                if any(marca.lower() in alvo for marca in MARCAS_DE_PADRAO) or alvo == "nome-da-nota":
                    continue
                if alvo not in nomes and os.path.basename(alvo) not in nomes:
                    achados.append((rel, n, "wikilink", m.group(1)))

    for rel, n, tipo, alvo in achados:
        print("%s:%d  %s sem destino: %s" % (rel, n, tipo, alvo))
    print("%d achado(s)." % len(achados))
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
