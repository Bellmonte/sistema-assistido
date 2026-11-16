#!/usr/bin/env python3
"""Hook PostToolUse: registra em log bruto toda escrita de arquivo do trabalho.

E a camada determinista do registro. Nao depende de ninguem lembrar de nada: toda vez que um
arquivo e escrito, uma linha entra no log do dia, em local/.log/AAAA-MM-DD.jsonl, fora do git. A
daily, a semanal, o diario automatico e o fechamento leem esse log em vez de reconstruir de
memoria.

A escrita chega por tres caminhos, e cada linha diz por qual veio no campo `origem`:

- `ferramenta`: Write, Edit, MultiEdit e NotebookEdit, que dizem o arquivo;
- `comando`: destino escrito no proprio comando de shell (redirecionamento, tee, cp, Out-File,
  open() de script embutido), detectado pela mesma biblioteca da barreira (_comum.py) e
  confirmado pela data de modificacao, para comando que so CITA um caminho nao virar escrita;
- `varredura`: o que um script gravou sem dizer o caminho. Depois de cada comando de shell, as
  pastas de registro.areas_varridas sao percorridas atras de arquivo modificado desde que o
  comando comecou (a hora e anotada pela barreira, no PreToolUse), com teto de tempo em
  registro.teto_varredura_seg para nunca segurar a sessao.

Cobre DOIS repositorios: o caderno e o de codigo apontado em registro.repo_trabalho do
sistema/config.local.json (ou na variavel CADERNO_REPO_TRABALHO), onde o trabalho tecnico mora.
A varredura cobre so o caderno.

Cada linha carrega, alem do arquivo, o que da para inferir sem abrir nada: a etapa da esteira, a
camada do dashboard tocada e, em fechamento, a data de entrega DECLARADA no proprio documento,
que e o que separa entrega do dia de versionamento tardio de trabalho antigo.
"""
import os
import re
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _comum  # noqa: E402
import _config  # noqa: E402  (parametros em sistema/config.json, secao "registro")

# nome do arquivo -> etapa da esteira
ETAPA_POR_ARQUIVO = {
    "solicitacao.md": "abertura",
    "contexto.md": "analise",
    "plano.md": "planejamento",
    "entrega.md": "entrega",
    "fechamento.md": "fechamento",
    "documentacao.md": "fechamento",
    "valor.md": "valor",
    "retro.md": "retro",
    "aguardando.md": "marcador",
    "arquivado.md": "marcador",
}

# arquivos cuja escrita declara uma entrega
ARQUIVOS_DE_FECHAMENTO = ("fechamento.md", "documentacao.md")

# pastas que a varredura nunca percorre
PULAR_NA_VARREDURA = {".git", "__pycache__", "node_modules", ".log", ".obsidian", ".trash",
                      "material", "legado"}

# campos que declaram o fim do trabalho, por trilho, na ordem em que valem: chamado fecha com
# Entrega, incidente com Encerramento (depois da janela de observacao), entrega da frente APP
# com Data.
CAMPOS_DE_FIM = ("Entrega", "Encerramento", "Data")


def localizar(absoluto, raiz, marcador_dashboards):
    """De que repositorio o arquivo e, e o caminho relativo dentro dele."""
    rel = _comum.relativo(absoluto, raiz)
    if rel:
        return "caderno", rel
    if not marcador_dashboards:
        return None, None
    m = re.search(r"/%s/(.+)$" % re.escape(marcador_dashboards), absoluto.replace("\\", "/"), re.I)
    if m:
        return "dashboards", m.group(1)
    return None, None


def classificar_dashboard(rel, texto_novo):
    """Objeto e camada tocados no repositorio de dashboards.

    A camada sai do caminho. A unica excecao e origem x modelo: os dois moram no mesmo arquivo
    de tabela (a consulta M e uma particao dela), entao so o texto da edicao distingue. Sem
    texto, fica 'modelo', que e o mais conservador.
    """
    partes = rel.split("/")
    objeto = ""
    for i, parte in enumerate(partes):
        if ".SemanticModel" in parte or ".Report" in parte:
            objeto = partes[i - 1] if i else ""
            break
    if not objeto and len(partes) > 1:
        objeto = partes[1] if len(partes) > 2 else partes[0]

    baixo = rel.lower()
    if "/cultures/" in baixo:
        camada = "cultura"
    elif "/visuals/" in baixo:
        camada = "visual"
    elif baixo.endswith("page.json") or baixo.endswith("pages.json"):
        camada = "pagina"
    elif "/bookmarks/" in baixo or baixo.endswith("report.json"):
        camada = "relatorio"
    elif re.search(r"/tables/medidas[^/]*\.tmdl$", baixo):
        camada = "medida"
    elif "/tables/" in baixo or baixo.endswith(("relationships.tmdl", "model.tmdl", "expressions.tmdl")):
        camada = "modelo"
        if texto_novo and re.search(r"\blet\b|Table\.[A-Z]|\beach\b", texto_novo):
            camada = "origem"
    else:
        camada = "projeto"
    return objeto, camada


def etapa_de(rel, nome):
    if nome in ETAPA_POR_ARQUIVO:
        return ETAPA_POR_ARQUIVO[nome]
    if rel.startswith("gerencial/objetos/"):
        return "prontuario"
    if rel.startswith("conhecimento/"):
        return "bau"
    if rel.startswith("diario/"):
        return "diario"
    if rel.startswith("gerencial/"):
        return "gerencial"
    return ""


def entrega_declarada(caminho):
    """Le do proprio documento a data em que aquele trabalho terminou.

    E o campo que impede confundir 'escrevi o fechamento hoje' com 'entreguei hoje': demanda
    encerrada semanas atras e versionada agora fica marcada.
    """
    try:
        with open(caminho, "r", encoding="utf-8", errors="replace") as fh:
            cabecalho = fh.read(4000)
    except OSError:
        return ""
    for campo in CAMPOS_DE_FIM:
        m = re.search(r"\*\*%s:\*\*\s*(\d{2})[-/](\d{2})[-/](\d{4})" % campo, cabecalho)
        if m:
            return "%s-%s-%s" % m.groups()
    return ""


def varrer(raiz, areas, extensoes, desde, teto_seg):
    """Arquivos das areas modificados desde `desde`, sem passar do teto de tempo."""
    limite = time.time() + max(0.2, float(teto_seg))
    achados = []
    for area in areas:
        base = os.path.join(raiz, *str(area).strip("/").split("/"))
        if not os.path.isdir(base):
            continue
        for pasta, subpastas, arquivos in os.walk(base):
            subpastas[:] = [d for d in subpastas if d not in PULAR_NA_VARREDURA]
            if time.time() > limite:
                return achados
            for nome in arquivos:
                if not nome.lower().endswith(extensoes):
                    continue
                cheio = os.path.join(pasta, nome)
                try:
                    if os.path.getmtime(cheio) >= desde:
                        achados.append(cheio)
                except OSError:
                    continue
    return achados


def linha_de_log(rel, repo, absoluto, acao, origem, texto_novo, hoje, sessao, agora):
    nome = os.path.basename(rel).lower()
    linha = {
        "hora": agora.strftime("%H:%M"),
        "acao": acao,
        "origem": origem,
        "repo": repo,
        "arquivo": rel,
        "area": _comum.area(rel),
    }
    if repo == "caderno":
        demanda = ""
        for parte in rel.split("/"):
            if parte.startswith("DEM_"):
                demanda = parte
        if demanda:
            linha["demanda"] = demanda
        etapa = etapa_de(rel, nome)
        if etapa:
            linha["etapa"] = etapa
        if nome in ARQUIVOS_DE_FECHAMENTO:
            entrega = entrega_declarada(absoluto)
            if entrega:
                linha["entrega_declarada"] = entrega
                if entrega != hoje:
                    linha["retroativo"] = True
    else:
        objeto, camada = classificar_dashboard(rel, texto_novo)
        if objeto:
            linha["objeto"] = objeto
        linha["camada"] = camada
        linha["etapa"] = "desenvolvimento"
    linha["sessao"] = sessao
    return linha


def _numero(valor, padrao, tipo=int):
    try:
        return tipo(valor)
    except (TypeError, ValueError):
        return padrao


def main():
    entrada = _comum.ler_entrada()
    ferramenta = entrada.get("tool_name", "")
    raiz = _comum.raiz_do_projeto(entrada)
    cfg = _config.carregar(raiz)
    registro = cfg.get("registro") or {}

    padrao = _config.PADRAO["registro"]
    extensoes = tuple(str(e).lower() for e in (registro.get("extensoes") or padrao["extensoes"]))
    janela = _numero(registro.get("janela_confirmacao_seg"), padrao["janela_confirmacao_seg"])
    teto = _numero(registro.get("teto_varredura_seg"), padrao["teto_varredura_seg"], float)
    repo_trab = _config.repo_trabalho(cfg)
    marcador = os.path.basename(os.path.normpath(repo_trab)) if repo_trab else ""

    entrada_ferr = entrada.get("tool_input") or {}
    if not isinstance(entrada_ferr, dict):
        return 0
    shell = ferramenta in ("Bash", "PowerShell")
    if ferramenta in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
        acao = "criou" if ferramenta == "Write" else "editou"
        texto_novo = entrada_ferr.get("content") or entrada_ferr.get("new_string") or ""
    elif shell:
        acao = "editou"
        texto_novo = entrada_ferr.get("command") or ""
    else:
        return 0

    agora = datetime.now()
    hoje = agora.strftime("%d-%m-%Y")
    sessao = (entrada.get("session_id") or "")[:8]
    inicio = _comum.inicio_do_comando(entrada, raiz) if shell else None
    bases = _comum.bases_de_resolucao(entrada, raiz) if shell else [entrada.get("cwd") or raiz]
    if shell:
        _comum.registrar_cwd(entrada, raiz)
    vistos, linhas = set(), []

    def considerar(absoluto, origem):
        repo, rel = localizar(absoluto, raiz, marcador)
        if not repo or rel in vistos:
            return
        if repo == "caderno" and (_comum.dentro_do_log(rel) or rel.startswith(".git/")):
            return
        if not os.path.isfile(absoluto):
            return  # so registra o que de fato existe
        if origem != "ferramenta":
            if not rel.lower().endswith(extensoes):
                return
            try:
                mtime = os.path.getmtime(absoluto)
            except OSError:
                return
            # o comando citou o caminho, mas escreveu nele? A hora de inicio do comando e a
            # prova melhor; sem ela, vale a janela curta.
            if inicio is not None:
                if mtime < inicio - 1:
                    return
            elif time.time() - mtime > janela:
                return
        vistos.add(rel)
        linhas.append(linha_de_log(rel, repo, absoluto, acao, origem, texto_novo, hoje, sessao, agora))

    for bruto in _comum.alvos_de_escrita(entrada):
        if _comum.tem_variavel_nao_resolvida(bruto):
            continue
        for base in bases:
            abso = _comum.absoluto(bruto, base)
            if abso:
                considerar(abso, "comando" if shell else "ferramenta")
            if not shell:
                break

    if shell and inicio is not None and registro.get("varrer_apos_comando", True):
        areas = registro.get("areas_varridas") or padrao["areas_varridas"]
        for abso in varrer(raiz, areas, extensoes, inicio - 1, teto):
            considerar(abso, "varredura")

    _comum.gravar_no_log(raiz, linhas)
    return 0


if __name__ == "__main__":
    _comum.executar(main)
