#!/usr/bin/env python3
"""Estado de uma demanda tirado das fontes, para o usuario nao precisar contar o que ja fez.

    python .claude/scripts/estado_demanda.py TSK-1042            ultimos 14 dias de log
    python .claude/scripts/estado_demanda.py TSK-1042 --dias 30

Junta o que cada fonte sabe sobre a demanda: os documentos da pasta (e a ordem da esteira que
eles revelam), os marcadores AGUARDANDO e ARQUIVADO, as caixas marcadas e abertas, as filhas de
um epico, o log de escrita e o de pedidos em local/.log/, e os commits que tocaram a pasta.

Ausencia de registro nao e pendencia: ela so diz que aquela fonte nao viu. Quem le cruza as
fontes, e a ordem do trabalho conta como evidencia. A regra de leitura esta em
.claude/rules/estado-da-demanda.md.

So le. Sai com 1 quando nao acha a demanda.
"""
import argparse
import io
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta

AQUI = os.path.dirname(os.path.abspath(__file__))
# CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
RAIZ = os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _comum  # noqa: E402

# a ordem da esteira: o documento mais adiantado que existe diz ate onde o trabalho chegou
ORDEM = [
    ("solicitacao.md", "aberta"),
    ("contexto.md", "analisada"),
    ("plano.md", "planejada"),
    ("entrega.md", "entregue para validação"),
    ("documentacao.md", "fechada"),
    ("fechamento.md", "fechada"),
    ("valor.md", "fechada, com valor registrado"),
]
CAMPOS_DE_FIM = ("Entrega", "Encerramento", "Data")
CAIXA = re.compile(r"^\s*[-*]\s+\[( |x|X)\]\s+(.*)$")
PASTAS_DE_BUSCA = ("demandas", "exemplos")


def ler(caminho, limite=None):
    try:
        with io.open(caminho, encoding="utf-8", errors="replace") as fh:
            return fh.read(limite) if limite else fh.read()
    except OSError:
        return ""


def achar(codigo):
    """Pastas DEM_ cujo nome contem o codigo. Procura em demandas/ e, sem nada la, em exemplos/."""
    alvo = codigo.upper().replace("DEM_", "")
    for base in PASTAS_DE_BUSCA:
        achadas = []
        for atual, pastas, _ in os.walk(os.path.join(RAIZ, base)):
            pastas[:] = [p for p in pastas if not p.startswith(".") and p not in ("material", "legado")]
            nome = os.path.basename(atual)
            if nome.startswith("DEM_") and re.search(r"(^|[_-])%s($|[_.-])" % re.escape(alvo),
                                                      nome.upper()[4:]):
                achadas.append(atual)
        if achadas:
            # a pasta mais rasa primeiro: o pai de um epico vem antes das filhas
            return sorted(achadas, key=lambda p: (p.count(os.sep), p))
    return []


def entrega_declarada(caminho):
    cabecalho = ler(caminho, 4000)
    for campo in CAMPOS_DE_FIM:
        m = re.search(r"\*\*%s:\*\*\s*(\d{2})[-/](\d{2})[-/](\d{4})" % campo, cabecalho)
        if m:
            return "%s-%s-%s" % m.groups()
    return ""


def caixas(pasta):
    feitas, abertas = 0, []
    for nome in ("plano.md", "contexto.md", "entrega.md"):
        for linha in ler(os.path.join(pasta, nome)).splitlines():
            m = CAIXA.match(linha)
            if not m:
                continue
            if m.group(1).lower() == "x":
                feitas += 1
            else:
                abertas.append("%s: %s" % (nome, re.sub(r"\*\*", "", m.group(2)).strip()[:90]))
    return feitas, abertas


def estagio(pasta):
    existentes = [n for n, _ in ORDEM if os.path.isfile(os.path.join(pasta, n))]
    rotulo = "sem documento da esteira"
    for nome, nome_estagio in ORDEM:
        if nome in existentes:
            rotulo = nome_estagio
    return existentes, rotulo


def marcadores(pasta):
    saida = []
    if os.path.isfile(os.path.join(pasta, "ARQUIVADO.md")):
        saida.append("ARQUIVADO.md: parada por decisão, fora da contagem de abertas")
    aguardando = os.path.join(pasta, "AGUARDANDO.md")
    if os.path.isfile(aguardando):
        campos = _comum.frontmatter(aguardando)
        saida.append("AGUARDANDO.md: esperando %s desde %s%s" % (
            campos.get("quem", "terceiro"), campos.get("desde", "data não informada"),
            (" (%s)" % campos["nota"]) if campos.get("nota") else ""))
    return saida


def do_log(nome_pasta, codigo, dias):
    hoje = datetime.now().date()
    escritas, pedidos = [], []
    for i in range(dias, -1, -1):
        dia = (hoje - timedelta(days=i)).strftime("%Y-%m-%d")
        for linha in _comum.ler_log(RAIZ, dia):
            demanda = str(linha.get("demanda", ""))
            if demanda and (demanda == nome_pasta or nome_pasta.startswith(demanda)
                            or demanda.startswith(nome_pasta)):
                escritas.append((dia, linha))
        for linha in _comum.ler_log(RAIZ, dia, _comum.arquivo_de_pedidos(dia)):
            if str(linha.get("demanda", "")).upper() == codigo.upper():
                pedidos.append((dia, linha))
    return escritas, pedidos


def do_git(pasta):
    try:
        r = subprocess.run(["git", "-C", RAIZ, "log", "-n", "5", "--date=short",
                            "--format=%h %ad %s", "--", os.path.relpath(pasta, RAIZ)],
                           capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return [l for l in r.stdout.decode("utf-8", "replace").splitlines() if l.strip()]


def relatorio(pasta, codigo, dias):
    rel = os.path.relpath(pasta, RAIZ).replace("\\", "/")
    nome = os.path.basename(pasta)
    existentes, rotulo = estagio(pasta)
    feitas, abertas = caixas(pasta)
    marcas = marcadores(pasta)
    escritas, pedidos = do_log(nome, codigo, dias)
    commits = do_git(pasta)
    filhas = sorted(p for p in os.listdir(pasta)
                    if p.startswith("DEM_") and os.path.isdir(os.path.join(pasta, p)))

    out = ["## %s" % nome, "", "Pasta: `%s`" % rel, ""]
    out.append("**Pela ordem da esteira:** %s (documentos: %s)." % (
        rotulo, ", ".join(existentes) or "nenhum"))
    for doc in ("fechamento.md", "documentacao.md"):
        if doc in existentes:
            data = entrega_declarada(os.path.join(pasta, doc))
            out.append("**Fim declarado em `%s`:** %s." % (doc, data or "o documento não traz a data"))
    for m in marcas:
        out.append("**Marcador:** %s." % m)
    if filhas:
        partes = []
        for f in filhas:
            _, r = estagio(os.path.join(pasta, f))
            partes.append("%s (%s)" % (f, r))
        out.append("**Filhas:** %s." % "; ".join(partes))
    out.append("**Caixas:** %d marcadas, %d abertas." % (feitas, len(abertas)))
    for a in abertas[:8]:
        out.append("- aberta em %s" % a)
    if abertas and rotulo.startswith("fechada"):
        out.append("- a demanda já tem fechamento: caixa aberta aqui costuma ser roteiro que "
                   "envelheceu, e só vira pendência se outra fonte confirmar")

    out.append("")
    if escritas:
        dias_vistos = sorted({d for d, _ in escritas})
        ultimo_dia, ultima = escritas[-1]
        etapas = sorted({l.get("etapa") for _, l in escritas if l.get("etapa")})
        out.append("**Log de escrita (%d dias):** %d escritas em %d dia(s), a última em %s %s, em `%s`. "
                   "Etapas vistas: %s." % (dias, len(escritas), len(dias_vistos), ultimo_dia,
                                           ultima.get("hora", ""), ultima.get("arquivo", "?"),
                                           ", ".join(etapas) or "nenhuma"))
    else:
        out.append("**Log de escrita (%d dias):** nada. Isso diz só que esta fonte não viu; "
                   "trabalho feito em outro repositório ou antes da janela não aparece aqui." % dias)
    if pedidos:
        d, ultimo = pedidos[-1]
        out.append("**Log de pedidos:** %d pedido(s) citando %s, o último em %s %s: \"%s\"." % (
            len(pedidos), codigo, d, ultimo.get("hora", ""), ultimo.get("trecho", "")))
    else:
        out.append("**Log de pedidos:** nenhum pedido citou %s na janela." % codigo)
    if commits is None:
        out.append("**Git:** não deu para ler o histórico (sem git ou fora de um repositório).")
    elif commits:
        out.append("**Git:** %d commit(s) recentes na pasta, o último: %s." % (len(commits), commits[0]))
    else:
        out.append("**Git:** nenhum commit tocou a pasta ainda.")
    return "\n".join(out)


def main(argv):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Estado de uma demanda a partir das fontes do caderno.")
    ap.add_argument("codigo", help="código da demanda, por exemplo TSK-1042")
    ap.add_argument("--dias", type=int, default=14, help="janela do log, em dias (padrão 14)")
    a = ap.parse_args(argv)
    codigo = a.codigo.strip().upper().replace("DEM_", "")
    pastas = achar(codigo)
    if not pastas:
        print("Não achei pasta de demanda com o código %s em demandas/ nem em exemplos/." % codigo)
        return 1
    print("# Estado de %s, pelas fontes\n" % codigo)
    print("\n\n".join(relatorio(p, codigo, max(a.dias, 0)) for p in pastas[:1]))
    if len(pastas) > 1:
        print("\nOutras pastas com o mesmo código: %s." % ", ".join(
            os.path.relpath(p, RAIZ).replace("\\", "/") for p in pastas[1:6]))
    print("\nLeitura: ausência numa fonte não é pendência, e a ordem do trabalho conta como "
          "evidência. Regra em `.claude/rules/estado-da-demanda.md`.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
