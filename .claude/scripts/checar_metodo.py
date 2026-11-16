#!/usr/bin/env python3
"""Confere que o metodo escrito continua de pe: CLAUDE.md curto, regras, agentes e roteamento.

O CLAUDE.md curto so funciona se o que saiu dele continua alcancavel, e o roteamento so acerta se
cita o que existe. Este script confere isso contra o disco:

- o CLAUDE.md fica abaixo de metodo.teto_linhas_claude_md (sistema/config.json);
- toda regra `.claude/rules/<tema>.md` citada no CLAUDE.md existe, e toda regra da pasta e citada
  nele, para nenhuma ficar orfa;
- todo agente da ferramenta (sistema/ferramenta.json) que esta no disco tem frontmatter com
  name igual ao arquivo, description, tools, model, effort e memory: project, e tem o indice de
  memoria em .claude/agent-memory/<agente>/MEMORY.md abaixo de metodo.teto_linhas_memoria; agente
  de frente ou modulo ligado que falta no disco e acusado, e o de grupo desligado pode faltar;
- a .claude/rules/roteamento.md so cita, entre crases, skill ou agente que existe, e cita toda
  skill e todo agente da ferramenta.

    python .claude/scripts/checar_metodo.py

So le. Sai com 1 quando acha alguma coisa, para o verificar contar.
"""
import io
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
# CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
RAIZ = os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
sys.path.insert(0, os.path.join(AQUI, "manutencao"))
import _comum  # noqa: E402
import _config  # noqa: E402
import _manifesto  # noqa: E402

CAMPOS_DO_AGENTE = ("name", "description", "tools", "model", "effort", "memory")
REGRA_CITADA = re.compile(r"\.claude/rules/([a-z0-9][a-z0-9_-]*)\.md")
NOME_ENTRE_CRASES = re.compile(r"`([a-z][a-z0-9]*(?:-[a-z0-9]+)*)`")


def ler(rel):
    try:
        with io.open(os.path.join(RAIZ, rel), encoding="utf-8") as fh:
            return fh.read()
    except (OSError, UnicodeDecodeError):
        return None


def nomes_no_disco(pasta, sufixo=""):
    base = os.path.join(RAIZ, pasta)
    if not os.path.isdir(base):
        return set()
    saida = set()
    for nome in os.listdir(base):
        if nome.startswith((".", "_")):
            continue
        if sufixo:
            if nome.endswith(sufixo):
                saida.add(nome[:-len(sufixo)])
        elif os.path.isdir(os.path.join(base, nome)):
            saida.add(nome)
    return saida


def da_ferramenta(manifesto, prefixo, ativos=True):
    itens = _manifesto.itens_ativos(manifesto, RAIZ) if ativos else _manifesto.todos_os_itens(manifesto)
    saida = set()
    for rel in itens:
        if rel.startswith(prefixo + "/"):
            nome = rel[len(prefixo) + 1:]
            saida.add(nome[:-3] if nome.endswith(".md") else nome)
    return saida


def conferir_claude_md(cfg, achados):
    texto = ler("CLAUDE.md")
    if texto is None:
        achados.append(("CLAUDE.md", "o arquivo não existe"))
        return
    teto = int(_config.secao(cfg, "metodo").get("teto_linhas_claude_md") or 120)
    linhas = len(texto.splitlines())
    if linhas > teto:
        achados.append(("CLAUDE.md", "%d linhas, acima do teto de %d (metodo.teto_linhas_claude_md): "
                                     "o detalhe vai para uma regra em .claude/rules/" % (linhas, teto)))
    citadas = set(REGRA_CITADA.findall(texto))
    existentes = nomes_no_disco(".claude/rules", ".md")
    for nome in sorted(citadas - existentes):
        achados.append(("CLAUDE.md", "cita .claude/rules/%s.md, que não existe" % nome))
    for nome in sorted(existentes - citadas):
        achados.append((".claude/rules/%s.md" % nome, "regra que o CLAUDE.md não cita, e por isso "
                                                     "ninguém chega nela"))


def conferir_agentes(cfg, manifesto, achados):
    teto = int(_config.secao(cfg, "metodo").get("teto_linhas_memoria") or 200)
    ativos = da_ferramenta(manifesto, ".claude/agents")
    for nome in sorted(da_ferramenta(manifesto, ".claude/agents", False)):
        rel = ".claude/agents/%s.md" % nome
        caminho = os.path.join(RAIZ, rel)
        if not os.path.isfile(caminho):
            if nome in ativos:
                achados.append((rel, "agente da ferramenta que não está no disco"))
            continue
        campos = _comum.frontmatter(caminho)
        if not campos:
            achados.append((rel, "sem frontmatter"))
            continue
        faltam = [c for c in CAMPOS_DO_AGENTE if not campos.get(c)]
        if faltam:
            achados.append((rel, "frontmatter sem %s" % ", ".join(faltam)))
        if campos.get("name") and campos["name"] != nome:
            achados.append((rel, "name '%s' diferente do nome do arquivo" % campos["name"]))
        if campos.get("memory") and campos["memory"] != "project":
            achados.append((rel, "memory devia ser project, para a memória viajar com o git"))
        memoria = ".claude/agent-memory/%s/MEMORY.md" % nome
        texto = ler(memoria)
        if texto is None:
            achados.append((rel, "falta o índice de memória %s" % memoria))
        elif len(texto.splitlines()) > teto:
            achados.append((memoria, "%d linhas, acima do teto de %d (metodo.teto_linhas_memoria): "
                                     "só o começo é carregado" % (len(texto.splitlines()), teto)))


def conferir_roteamento(manifesto, achados):
    rel = ".claude/rules/roteamento.md"
    texto = ler(rel)
    if texto is None:
        achados.append((rel, "o arquivo não existe"))
        return
    skills = nomes_no_disco(".claude/skills")
    agentes = nomes_no_disco(".claude/agents", ".md")
    # skill ou agente de frente desligada pode ter sido apagado de proposito, e a citacao fica
    tolerados = da_ferramenta(manifesto, ".claude/skills", False) | da_ferramenta(manifesto, ".claude/agents", False)
    # o nome de um modulo ou de uma frente tambem pode aparecer entre crases
    tolerados |= set(_manifesto.GRUPOS_DE_MODULO) | set(_manifesto.GRUPOS_DE_FRENTE)
    citados = set()
    for n, linha in enumerate(texto.splitlines(), 1):
        for m in NOME_ENTRE_CRASES.finditer(linha):
            nome = m.group(1)
            citados.add(nome)
            if nome not in skills and nome not in agentes and nome not in tolerados:
                achados.append(("%s:%d" % (rel, n), "cita `%s`, que não é skill nem agente" % nome))
    for nome in sorted(da_ferramenta(manifesto, ".claude/skills") & skills - citados):
        achados.append((rel, "a skill `%s` não tem linha no roteamento" % nome))
    for nome in sorted(da_ferramenta(manifesto, ".claude/agents") & agentes - citados):
        achados.append((rel, "o agente `%s` não tem linha no roteamento" % nome))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    cfg = _config.carregar(RAIZ)
    achados = []
    conferir_claude_md(cfg, achados)
    try:
        manifesto = _manifesto.carregar(RAIZ)
    except _manifesto.ManifestoInvalido as erro:
        achados.append(("sistema/ferramenta.json", str(erro)))
        manifesto = None
    if manifesto:
        conferir_agentes(cfg, manifesto, achados)
        conferir_roteamento(manifesto, achados)
    for onde, problema in achados:
        print("%s  %s" % (onde, problema))
    print("%d achado(s)." % len(achados))
    return 1 if achados else 0


if __name__ == "__main__":
    sys.exit(main())
