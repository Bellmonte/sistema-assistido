#!/usr/bin/env python3
"""Pecas compartilhadas pelos hooks do caderno.

Existe para que a barreira de escrita (guarda_escrita.py) e o log automatico (log_acao.py)
enxerguem a MESMA coisa. Quando as duas camadas divergem, aparece o furo classico: a barreira
cobre Write e Edit, e o shell passa por baixo dela. Cada correcao abaixo nasceu de um furo real:

- caminho estilo POSIX do Git Bash (`/c/Users/...`) era resolvido pelo Python contra o drive
  corrente, caia como "fora da raiz" e pulava a barreira inteira;
- cmdlet de escrita do PowerShell (`Out-File`, `Set-Content`) nao era reconhecido como destino;
- o corpo de um heredoc era varrido atras de destino e virava alvo fantasma;
- variavel atribuida no proprio comando (`H=/caminho` e depois `$H/x.md`) nao era expandida, e
  a barreira avaliava um texto que nao e caminho nenhum;
- o `cd` de uma chamada muda onde a proxima grava, porque o shell guarda o diretorio entre
  chamadas, e o hook continuava resolvendo caminho relativo contra a raiz.

A deteccao de escrita por shell e por padrao, e nao por interpretacao. Ela cobre o caminho
obvio e assume que nao cobre tudo: caminho montado dentro de um programa (os.path.join,
f-string) continua invisivel antes da escrita. Depois da escrita, a varredura por data de
modificacao do log_acao.py enxerga o que o script gravou. A regra que diz como escrever para a
barreira enxergar esta em .claude/rules/seguranca.md.

Todo hook roda dentro de `executar`, que engole erro proprio: hook com defeito nunca derruba a
sessao, e o erro fica anotado em local/.log/erros-hooks.log para o verificar apontar.
"""
import io
import json
import os
import re
import sys
import time
from datetime import datetime

# --- onde as coisas ficam ------------------------------------------------------------------

# Log bruto do sistema. Fora do git, como tudo em local/. Escrito so pelos hooks.
LOG_REL = "local/.log"
# Onde o log morava antes. Continua sendo lido, para o historico nao sumir.
LOG_LEGADO = "diario/.log"

# Areas fora do git por padrao. O config (barreira.fora_do_git) pode acrescentar outras, e o
# .gitignore, quando o git esta disponivel, tambem conta.
FORA_DO_GIT = ("local/", "espelho/", LOG_LEGADO + "/")

# --- segredo -------------------------------------------------------------------------------

# Palavras-chave que so viram segredo quando atribuidas a um literal entre aspas. O valor
# precisa comecar por letra ou numero: isso libera placeholder (<TOKEN>), f-string ({var}) e
# rotulo de log ("token:").
_KW = r"(password|passwd|senha|secret|client_secret|token|access_token|api[_-]?key)"
_Q = r"[\"']"
PADRAO_SEGREDO = re.compile(
    r"(-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|AKIA[0-9A-Z]{16}"
    r"|\bghp_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{30,}"
    r"|\bsk-[A-Za-z0-9_-]{30,}|\bxox[baprs]-[A-Za-z0-9-]{10,}|\bAIza[0-9A-Za-z_-]{35}"
    rf"|{_KW}{_Q}?\s*[:=]\s*{_Q}[A-Za-z0-9]"
    r"|Password=[A-Za-z0-9])",  # allowlist-secret
    re.IGNORECASE,
)
MARCADOR_SEGREDO = "allowlist-secret"

# Mascara de saida: segredo nao tem meio termo e vira <TOKEN> inteiro, porque metade de uma
# chave ja e pista.
_MASCARAS_SEGREDO = (
    ("token", re.compile(
        r"\b(?:sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
        r"xox[baprs]-[A-Za-z0-9-]{10,}|AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_-]{30,}|"
        r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})\b"), "<TOKEN>"),
    ("chave privada", re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "<TOKEN>"),
    ("credencial nomeada", re.compile(
        r"(?i)\b((?:api[_-]?key|apikey|access[_-]?token|client[_-]?secret|secret[_-]?key|token|"
        r"senha|password|passwd|pwd|connection[_-]?string)[\"']?\s*[:=]\s*)[\"']?[^\s\"'<>;,]{6,}[\"']?"),
     r"\1<TOKEN>"),
    ("senha em connection string", re.compile(r"(?i)\b((?:password|pwd)=)[^;\s\"'<>]+"), r"\1<TOKEN>"),
)


def linhas_com_segredo(texto):
    """Linhas com segredo de valor literal, ignorando as marcadas como exemplo."""
    return [ln for ln in (texto or "").splitlines()
            if PADRAO_SEGREDO.search(ln) and MARCADOR_SEGREDO not in ln.lower()]


def mascarar_segredos(texto):
    """Texto com todo segredo trocado por <TOKEN>, e a contagem por tipo. Linha marcada com
    allowlist-secret fica como esta."""
    contagem = {}
    texto = texto or ""
    # a chave privada atravessa linhas, entao vai no texto inteiro
    nome, padrao, troca = _MASCARAS_SEGREDO[1]
    texto, n = padrao.subn(troca, texto)
    if n:
        contagem[nome] = n
    linhas = texto.split("\n")
    for i, linha in enumerate(linhas):
        if MARCADOR_SEGREDO in linha.lower():
            continue
        for nome, padrao, troca in (_MASCARAS_SEGREDO[0], _MASCARAS_SEGREDO[2], _MASCARAS_SEGREDO[3]):
            linha, n = padrao.subn(troca, linha)
            if n:
                contagem[nome] = contagem.get(nome, 0) + n
        linhas[i] = linha
    return "\n".join(linhas), contagem


# --- deteccao de destino de escrita no shell ------------------------------------------------

_ALVOS = [
    re.compile(r"(?<![0-9<>=-])>>?\s*(\"[^\"]+\"|'[^']+'|[^\s;|&()<>]+)"),      # > e >>
    re.compile(r"\btee\s+(?:-a\s+)?(\"[^\"]+\"|'[^']+'|[^\s;|&()<>-][^\s;|&()<>]*)"),
    re.compile(r"\bdd\b[^;|&\n]*\bof=(\"[^\"]+\"|'[^']+'|[^\s;|&()<>]+)"),
    re.compile(r"\bsed\s+-i\S*\s+(?:-e\s+\S+\s+)*(?:'[^']*'|\"[^\"]*\"|\S+)\s+(\"[^\"]+\"|'[^']+'|[^\s;|&()<>]+)"),
]
# cp, mv e install: o destino e o ultimo argumento.
_COPIA = re.compile(r"\b(?:cp|mv|install)\b((?:\s+(?:\"[^\"]+\"|'[^']+'|[^\s;|&()<>]+))+)")
_REMOCAO = re.compile(r"\b(?:rm|rmdir|unlink)\b((?:\s+(?:\"[^\"]+\"|'[^']+'|[^\s;|&()<>]+))+)")

# Cmdlet do PowerShell que grava arquivo. So os nomes hifenizados entram: os apelidos curtos
# (sc, ac, ni) sao palavras comuns demais e virariam alvo fantasma.
_PS_ESCRITA = {"out-file", "set-content", "add-content", "export-csv", "export-clixml",
               "tee-object", "new-item"}
_PS_COPIA = {"copy-item", "move-item"}
_PS_REMOCAO = {"remove-item", "clear-content"}
_PS_PARAM_CAMINHO = {"-path", "-filepath", "-literalpath", "-destination", "-outfile"}
_PS_PARAM_COM_VALOR = {"-encoding", "-delimiter", "-width", "-value", "-inputobject",
                       "-itemtype", "-name", "-stream", "-filter", "-include", "-exclude"}

_TOKEN = re.compile(r"\"[^\"]*\"|'[^']*'|[^\s;|&]+")
_SEPARADOR = re.compile(r"[;|&\n]+")
_DRIVE_POSIX = re.compile(r"^/(?:cygdrive/|mnt/)?([a-zA-Z])(?=/|$)")
_IGNORAR = ("/dev/null", "nul", "$null", "&1", "&2", "-")

# Heredoc: o corpo e CONTEUDO, e nao comando.
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
# Linha que entrega o heredoc a um interpretador: ai o corpo e programa, e vale procurar o
# open() de escrita dentro dele.
_INTERPRETADOR = re.compile(r"\b(?:python3?|py|python\.exe)\b")
_PYTHON_C = re.compile(r"\b(?:python3?|py)\b[^\n;|&]*?\s-c\s+(\"(?:[^\"\\]|\\.)*\"|'[^']*')")

# Atribuicao simples no proprio comando (H=/c/Users/...) e o uso dela ($H, ${H}).
_ATRIBUICAO = re.compile(
    r"(?:^|[;&|\n]|&&)\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=(\"[^\"]*\"|'[^']*'|[^\s;|&]+)")
_ATRIBUICAO_PS = re.compile(r"(?:^|[;\n])\s*\$([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(\"[^\"]*\"|'[^']*')")
_USO_VAR = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)")

# O cwd do shell PERSISTE entre chamadas.
_CD = re.compile(r"(?:^|[;&|\n]|&&|\|\|)\s*(?:cd|Set-Location|pushd)\s+(\"[^\"]+\"|'[^']+'|[^\s;|&]+)")

# Escrita feita por programa Python: o caminho como literal no open(), ou numa variavel
# atribuida no proprio programa.
_PY_ATRIB = re.compile(
    r"^\s*([A-Za-z_]\w*)\s*=\s*(?:(?:pathlib\.)?Path\(\s*)?[rRuU]?(['\"])([^'\"\n]+)\2", re.M)
_PY_OPEN_LIT = re.compile(r"\bopen\(\s*[rRuU]?(['\"])([^'\"\n]+)\1\s*,\s*[rRbB]?['\"][^'\"]*[wax+]")
_PY_OPEN_VAR = re.compile(r"\bopen\(\s*([A-Za-z_]\w*)\s*,\s*[rRbB]?['\"][^'\"]*[wax+]")
_PY_PATH_LIT = re.compile(r"Path\(\s*[rRuU]?(['\"])([^'\"\n]+)\1\s*\)\.write_(?:text|bytes)\(")
_PY_PATH_VAR = re.compile(r"\b([A-Za-z_]\w*)\.write_(?:text|bytes)\(")
_PY_COPIA = re.compile(r"shutil\.(?:copy2?|copyfile|move)\([^,\n]+,\s*(?:[rRuU]?(['\"])([^'\"\n]+)\1|([A-Za-z_]\w*))")


def normalizar(caminho):
    """Traduz caminho estilo POSIX do Git Bash (/c/Users, /cygdrive/c/Users) para o caminho
    Windows equivalente, para o hook e o shell enxergarem o mesmo lugar."""
    if not caminho:
        return ""
    caminho = caminho.strip().strip("\"'")
    if os.name == "nt":
        m = _DRIVE_POSIX.match(caminho)
        if m:
            resto = caminho[m.end():].lstrip("/").replace("/", "\\")
            return os.path.join(m.group(1).upper() + ":\\", resto)
    return os.path.expanduser(caminho) if caminho.startswith("~") else caminho


def raiz_do_projeto(entrada):
    """A raiz do caderno. Prefere o cwd da chamada ao CLAUDE_PROJECT_DIR, porque a variavel
    e fixada na abertura da sessao e envelhece quando a sessao troca de pasta. O cwd so vale
    quando e mesmo a raiz de um caderno (tem .claude/ dentro)."""
    cwd = (entrada or {}).get("cwd")
    if cwd and os.path.isdir(os.path.join(cwd, ".claude")):
        return os.path.abspath(cwd)
    return os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or cwd or os.getcwd())


def relativo(caminho, raiz, base=""):
    """Caminho relativo a raiz, com barra normal. Vazio se estiver fora da raiz. `base` e o
    diretorio contra o qual um caminho relativo se resolve, que nem sempre e a raiz."""
    caminho = normalizar(caminho)
    if not caminho:
        return ""
    if not os.path.isabs(caminho):
        caminho = os.path.join(base or raiz, caminho)
    try:
        r = os.path.relpath(os.path.abspath(caminho), raiz)
    except ValueError:  # drive diferente no Windows
        return ""
    r = r.replace("\\", "/")
    return "" if r == ".." or r.startswith("../") else r


def sem_corpo_de_heredoc(comando):
    """O comando sem o corpo dos heredocs. Vale so para achar destino: a busca por segredo
    continua olhando o comando inteiro, porque e dentro do heredoc que o segredo costuma estar."""
    linhas = comando.splitlines()
    saida, i = [], 0
    while i < len(linhas):
        linha = linhas[i]
        saida.append(linha)
        marcas = [m.group(2) for m in _HEREDOC.finditer(linha)]
        i += 1
        for marca in marcas:
            while i < len(linhas) and linhas[i].strip() != marca:
                i += 1
            i += 1
    return "\n".join(saida)


def programas_python(comando):
    """O codigo Python embutido no comando: corpo de heredoc entregue ao interpretador e o
    argumento de `python -c`."""
    programas = [m.group(1)[1:-1] for m in _PYTHON_C.finditer(comando)]
    linhas = comando.splitlines()
    i = 0
    while i < len(linhas):
        linha = linhas[i]
        marcas = [m.group(2) for m in _HEREDOC.finditer(linha)]
        i += 1
        for marca in marcas:
            corpo = []
            while i < len(linhas) and linhas[i].strip() != marca:
                corpo.append(linhas[i])
                i += 1
            i += 1
            if _INTERPRETADOR.search(linha):
                programas.append("\n".join(corpo))
    return programas


def alvos_de_programa(codigo):
    """Arquivos que um programa Python grava, quando o caminho esta escrito nele."""
    valores = {m.group(1): m.group(3) for m in _PY_ATRIB.finditer(codigo)}
    achados = [m.group(2) for m in _PY_OPEN_LIT.finditer(codigo)]
    achados += [m.group(2) for m in _PY_PATH_LIT.finditer(codigo)]
    for m in _PY_COPIA.finditer(codigo):
        achados.append(m.group(2) or valores.get(m.group(3) or "", ""))
    for padrao in (_PY_OPEN_VAR, _PY_PATH_VAR):
        for m in padrao.finditer(codigo):
            if m.group(1) in valores:
                achados.append(valores[m.group(1)])
    return [a for a in achados if a]


def expandir_variaveis(comando, alvos):
    """Troca $VAR pelo valor atribuido no proprio comando. O que sobrar com $ fica como esta."""
    valores = {}
    for padrao in (_ATRIBUICAO, _ATRIBUICAO_PS):
        for m in padrao.finditer(comando):
            valores[m.group(1)] = m.group(2).strip("\"'")
    if not valores:
        return alvos

    def troca(m):
        nome = m.group(1) or m.group(2)
        return valores.get(nome, m.group(0))

    saida = []
    for a in alvos:
        for _ in range(3):  # variavel que aponta para outra variavel
            novo = _USO_VAR.sub(troca, a)
            if novo == a:
                break
            a = novo
        saida.append(a)
    return saida


def tem_variavel_nao_resolvida(caminho):
    return bool(_USO_VAR.search(caminho or ""))


def dir_log(raiz):
    return os.path.join(raiz, *LOG_REL.split("/"))


def _marca(raiz, entrada, prefixo):
    sessao = ((entrada or {}).get("session_id") or "sem-sessao")[:8]
    return os.path.join(dir_log(raiz), prefixo + sessao)


def cwd_apos(comando, base):
    """Onde o shell fica depois de rodar os `cd` deste comando."""
    for m in _CD.finditer(comando):
        alvo = normalizar(m.group(1))
        if not alvo or alvo.startswith("-"):
            continue
        if not os.path.isabs(alvo):
            alvo = os.path.join(base, alvo)
        alvo = os.path.abspath(alvo)
        if os.path.isdir(alvo):
            base = alvo
    return base


def bases_de_resolucao(entrada, raiz):
    """Os diretorios contra os quais um caminho relativo pode se resolver nesta chamada: onde
    o shell estava ao comecar e onde ele fica depois dos `cd`. Quem checa bloqueia se QUALQUER
    um cair em area proibida, que e a direcao segura."""
    inicial = None
    try:
        with io.open(_marca(raiz, entrada, ".cwd-"), encoding="utf-8") as fh:
            candidato = fh.read().strip()
        if candidato and os.path.isdir(candidato):
            inicial = candidato
    except Exception:
        pass
    if not inicial:
        inicial = (entrada or {}).get("cwd") or raiz
    inicial = os.path.abspath(inicial)
    comando = ((entrada or {}).get("tool_input") or {}).get("command") or ""
    final = cwd_apos(comando, inicial) if comando else inicial
    return [inicial] if final == inicial else [inicial, final]


def registrar_cwd(entrada, raiz):
    """PostToolUse: guarda onde o shell ficou, para a proxima chamada saber."""
    if ((entrada or {}).get("tool_name") or "") not in ("Bash", "PowerShell"):
        return
    comando = ((entrada or {}).get("tool_input") or {}).get("command") or ""
    if not _CD.search(comando):
        return
    destino = cwd_apos(comando, bases_de_resolucao(entrada, raiz)[0])
    try:
        p = _marca(raiz, entrada, ".cwd-")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8") as fh:
            fh.write(destino)
    except Exception:
        pass


def marcar_inicio_do_comando(entrada, raiz):
    """PreToolUse do shell: anota a hora em que o comando comecou. O PostToolUse usa essa hora
    para saber o que foi modificado DURANTE o comando, inclusive por script."""
    try:
        p = _marca(raiz, entrada, ".inicio-")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8") as fh:
            fh.write("%.3f" % time.time())
    except Exception:
        pass


def inicio_do_comando(entrada, raiz, idade_maxima=3600):
    """A hora anotada pelo PreToolUse, se for recente. None quando nao ha marca."""
    try:
        with io.open(_marca(raiz, entrada, ".inicio-"), encoding="utf-8") as fh:
            valor = float(fh.read().strip())
        if 0 <= time.time() - valor <= idade_maxima:
            return valor
    except Exception:
        pass
    return None


def marcar_sessao(entrada, raiz):
    """SessionStart: anota quando a sessao abriu, para o diario procurar o que mudou desde la."""
    try:
        p = _marca(raiz, entrada, ".sessao-")
        if os.path.isfile(p):
            return
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with io.open(p, "w", encoding="utf-8") as fh:
            fh.write("%.3f" % time.time())
    except Exception:
        pass


def inicio_da_sessao(entrada, raiz):
    """Quando a sessao abriu, limitado ao comeco do dia. None quando nao ha marca."""
    meia_noite = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    try:
        with io.open(_marca(raiz, entrada, ".sessao-"), encoding="utf-8") as fh:
            return max(float(fh.read().strip()), meia_noite)
    except Exception:
        return None


def _alvo_do_cmdlet(resto, copia, origem=False):
    """O caminho que interessa num cmdlet. Em copia e movimento, o destino (ou a origem, quando
    `origem` e verdadeiro, que e o que a remocao quer saber)."""
    posicionais, nomeados = [], {}
    j = 0
    while j < len(resto):
        t = resto[j]
        if t.startswith("-"):
            baixo = t.lower()
            if baixo in _PS_PARAM_CAMINHO and j + 1 < len(resto):
                nomeados.setdefault(baixo, resto[j + 1])
                j += 2
                continue
            j += 2 if baixo in _PS_PARAM_COM_VALOR else 1
            continue
        posicionais.append(t)
        j += 1
    if copia and not origem:
        if "-destination" in nomeados:
            return [nomeados["-destination"]]
        return [posicionais[-1]] if len(posicionais) >= (1 if nomeados else 2) else []
    for chave in ("-path", "-literalpath", "-filepath", "-outfile"):
        if chave in nomeados:
            return [nomeados[chave]]
    return [posicionais[0]] if posicionais else []


def _alvos_powershell(comando, nomes_escrita, nomes_copia, origem=False):
    achados = []
    for segmento in _SEPARADOR.split(comando):
        toks = [m.group(0) for m in _TOKEN.finditer(segmento)]
        for i, t in enumerate(toks):
            baixo = t.lower()
            if baixo in nomes_escrita:
                achados += _alvo_do_cmdlet(toks[i + 1:], copia=False)
            elif baixo in nomes_copia:
                achados += _alvo_do_cmdlet(toks[i + 1:], copia=True, origem=origem)
    return achados


def _limpos(achados):
    return [a for a in achados if a and a.strip("\"'").lower() not in _IGNORAR]


def alvos_de_escrita(entrada):
    """Os arquivos que esta chamada pretende escrever, em caminho bruto."""
    nome = (entrada or {}).get("tool_name") or ""
    ti = (entrada or {}).get("tool_input") or {}
    if not isinstance(ti, dict):
        return []

    if nome in ("Bash", "PowerShell"):
        comando = ti.get("command") or ""
        if not isinstance(comando, str):
            return []
        varredura = sem_corpo_de_heredoc(comando)
        achados = []
        for padrao in _ALVOS:
            achados += [m.group(1) for m in padrao.finditer(varredura)]
        for m in _COPIA.finditer(varredura):
            args = [a for a in m.group(1).split() if not a.startswith("-")]
            if len(args) >= 2:
                achados.append(args[-1])
        achados += _alvos_powershell(varredura, _PS_ESCRITA, _PS_COPIA)
        for programa in programas_python(comando):
            achados += alvos_de_programa(programa)
        return _limpos(expandir_variaveis(comando, achados))

    alvo = ti.get("file_path") or ti.get("notebook_path")
    return [alvo] if isinstance(alvo, str) and alvo else []


def alvos_de_remocao(entrada):
    """Arquivos que esta chamada apaga ou tira do lugar: rm, Remove-Item e a origem do mv.
    Interessa so para area imutavel, onde apagar e tao proibido quanto editar."""
    if ((entrada or {}).get("tool_name") or "") not in ("Bash", "PowerShell"):
        return []
    comando = ((entrada or {}).get("tool_input") or {}).get("command") or ""
    varredura = sem_corpo_de_heredoc(comando)
    achados = []
    for m in _REMOCAO.finditer(varredura):
        achados += [a for a in m.group(1).split() if not a.startswith("-")]
    for m in re.finditer(r"\bmv\b((?:\s+(?:\"[^\"]+\"|'[^']+'|[^\s;|&()<>]+))+)", varredura):
        args = [a for a in m.group(1).split() if not a.startswith("-")]
        achados += args[:-1]
    achados += _alvos_powershell(varredura, _PS_REMOCAO, {"move-item"}, origem=True)
    return _limpos(expandir_variaveis(comando, achados))


def conteudo_escrito(entrada):
    """O texto que esta chamada pretende gravar. No shell e o comando inteiro, porque o
    conteudo costuma estar embutido nele (heredoc, echo, printf)."""
    nome = (entrada or {}).get("tool_name") or ""
    ti = (entrada or {}).get("tool_input") or {}
    if not isinstance(ti, dict):
        return ""
    if nome in ("Bash", "PowerShell"):
        return ti.get("command") or ""
    partes = [ti.get("content"), ti.get("new_string"), ti.get("new_source")]
    for ed in ti.get("edits") or []:
        if isinstance(ed, dict):
            partes.append(ed.get("new_string"))
    return "\n".join(p for p in partes if isinstance(p, str))


def area(rel):
    """A pasta de primeiro nivel do arquivo, ou "raiz"."""
    return rel.split("/", 1)[0] if "/" in rel else "raiz"


def absoluto(bruto, base):
    """Caminho absoluto de um destino bruto, resolvido contra `base` quando relativo."""
    caminho = normalizar(bruto)
    if not caminho:
        return ""
    if not os.path.isabs(caminho):
        caminho = os.path.join(base, caminho)
    return os.path.abspath(caminho)


# --- regua da barreira: o que e fora do git, o que e imutavel --------------------------------

def _prefixos(lista):
    saida = []
    for p in lista or []:
        p = str(p).strip().replace("\\", "/").lstrip("./")
        if p:
            saida.append(p if p.endswith("/") else p + "/")
    return saida


def fora_do_git_por_config(rel, barreira):
    """O caminho cai numa area declarada fora do git (padrao mais barreira.fora_do_git)?"""
    prefixos = set(FORA_DO_GIT) | set(_prefixos((barreira or {}).get("fora_do_git")))
    return any(rel == p.rstrip("/") or rel.startswith(p) for p in prefixos)


def ignorado_pelo_git(rel, raiz):
    """O .gitignore cobre o caminho? Pergunta ao proprio git, que conhece a regra melhor que
    qualquer copia dela. Sem git, ou fora de repositorio, a resposta e nao."""
    try:
        import subprocess
        r = subprocess.run(["git", "check-ignore", "-q", "--", rel], cwd=raiz,
                           capture_output=True, timeout=3)
        return r.returncode == 0
    except Exception:
        return False


def fora_do_git(rel, raiz, barreira):
    if fora_do_git_por_config(rel, barreira):
        return True
    return bool((barreira or {}).get("usar_gitignore", True)) and ignorado_pelo_git(rel, raiz)


def area_imutavel(rel, barreira):
    """O prefixo imutavel que contem o caminho, ou vazio. O LEIA-ME da pasta fica de fora,
    porque explicar a pasta nao e mexer no que entrou nela."""
    if rel.rsplit("/", 1)[-1].upper() == "LEIA-ME.MD":
        return ""
    for p in _prefixos((barreira or {}).get("areas_imutaveis")):
        if rel.startswith(p):
            return p
    return ""


def fonte_imutavel(caminho_abs, barreira):
    """A fonte declarada (pasta absoluta da maquina) que contem o caminho, ou vazio."""
    for fonte in (barreira or {}).get("fontes_imutaveis") or []:
        fonte = normalizar(str(fonte))
        if not fonte:
            continue
        fonte = os.path.abspath(fonte)
        try:
            if os.path.commonpath([os.path.normcase(caminho_abs), os.path.normcase(fonte)]) == os.path.normcase(fonte):
                return fonte
        except ValueError:  # drive diferente
            continue
    return ""


def dentro_do_log(rel):
    """O caminho e o log bruto? Ele e escrito so pelos hooks, e editado a mao deixa de provar
    o que aconteceu."""
    return any(rel == p or rel.startswith(p + "/") for p in (LOG_REL, LOG_LEGADO))


# --- log bruto ------------------------------------------------------------------------------

def arquivos_de_log(raiz, dia, nome=None):
    """Os arquivos de log de um dia que existem, do novo lugar e do legado."""
    arquivo = nome or (dia + ".jsonl")
    saida = []
    for base in (LOG_REL, LOG_LEGADO):
        p = os.path.join(raiz, *base.split("/"), arquivo)
        if os.path.isfile(p):
            saida.append(p)
    return saida


def ler_log(raiz, dia, nome=None):
    """Todas as linhas validas do log de um dia, nos dois lugares."""
    linhas = []
    for p in arquivos_de_log(raiz, dia, nome):
        try:
            with io.open(p, encoding="utf-8") as fh:
                for bruta in fh:
                    try:
                        linhas.append(json.loads(bruta))
                    except ValueError:
                        continue
        except OSError:
            continue
    return linhas


def _sem_segredo(valor):
    if isinstance(valor, str):
        return mascarar_segredos(valor)[0]
    if isinstance(valor, dict):
        return {k: _sem_segredo(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_sem_segredo(v) for v in valor]
    return valor


def gravar_no_log(raiz, linhas, nome=None):
    """Acrescenta linhas no log do dia em local/.log/. Nunca levanta erro.

    Todo texto passa pela mascara de segredo antes de gravar: o log fica fora do git, mas
    mesmo assim ele nunca guarda chave crua, porque o log e lido por skill que escreve texto
    que sai."""
    if not linhas:
        return
    try:
        destino = os.path.join(dir_log(raiz), nome or (datetime.now().strftime("%Y-%m-%d") + ".jsonl"))
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        with io.open(destino, "a", encoding="utf-8") as fh:
            for linha in linhas:
                fh.write(json.dumps(_sem_segredo(linha), ensure_ascii=False) + "\n")
    except Exception:
        pass


def arquivo_de_pedidos(dia):
    """Nome do log de pedidos de um dia. Mora separado do log de escrita para quem le o log de
    escrita (daily, semanal, cobranca) nao tropecar em linha de outro formato."""
    return dia + "-pedidos.jsonl"


def dias_com_log(raiz):
    """Datas (AAAA-MM-DD) que tem log de escrita, nos dois lugares."""
    dias = set()
    for base in (LOG_REL, LOG_LEGADO):
        pasta = os.path.join(raiz, *base.split("/"))
        try:
            for nome in os.listdir(pasta):
                if nome.endswith(".jsonl") and re.match(r"^\d{4}-\d{2}-\d{2}\.jsonl$", nome):
                    dias.add(nome[:10])
        except OSError:
            continue
    return dias


# --- dia fechado ----------------------------------------------------------------------------

_FRONTMATTER = re.compile(r"^---\s*\n(.*?)\n---", re.S)


def frontmatter(caminho):
    """Os campos do frontmatter de um markdown, como texto. Dict vazio se nao houver."""
    try:
        with io.open(caminho, encoding="utf-8", errors="replace") as fh:
            inicio = fh.read(4000)
    except OSError:
        return {}
    m = _FRONTMATTER.match(inicio.lstrip("﻿"))
    if not m:
        return {}
    campos = {}
    for linha in m.group(1).splitlines():
        if ":" in linha:
            chave, valor = linha.split(":", 1)
            campos[chave.strip()] = valor.strip()
    return campos


def dia_fechado(caminho):
    return frontmatter(caminho).get("fechado", "").lower() in ("true", "sim", "yes")


# --- execucao que nunca derruba -------------------------------------------------------------

def executar(main):
    """Roda o main de um hook. Erro proprio vira saida 0 e uma linha em erros-hooks.log, sem o
    conteudo da chamada, para o defeito aparecer sem expor nada."""
    try:
        codigo = main()
    except SystemExit:
        raise
    except Exception as erro:
        try:
            raiz = os.path.abspath(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
            destino = os.path.join(dir_log(raiz), "erros-hooks.log")
            os.makedirs(os.path.dirname(destino), exist_ok=True)
            with io.open(destino, "a", encoding="utf-8") as fh:
                fh.write("%s %s %s\n" % (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                                         os.path.basename(sys.argv[0]), type(erro).__name__))
        except Exception:
            pass
        codigo = 0
    sys.exit(codigo or 0)


def ler_entrada():
    """O JSON do evento pela entrada padrao. Dict vazio quando nao vem nada legivel."""
    try:
        dados = json.load(sys.stdin)
        return dados if isinstance(dados, dict) else {}
    except Exception:
        return {}
