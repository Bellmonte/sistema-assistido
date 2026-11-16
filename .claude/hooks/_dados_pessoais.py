#!/usr/bin/env python3
"""Deteccao e mascara de dado pessoal (LGPD) no texto que vai para o caderno ou sai dele.

Um modulo so, usado em dois pontos: a barreira de escrita (guarda_escrita.py), que bloqueia o
dado indo para caminho versionado, e a mascara de saida (.claude/scripts/mascarar.py), que troca
o dado antes de o texto sair por outro canal. Os dois enxergam a mesma coisa.

Os padroes preferem perder um caso a travar o trabalho com falso positivo:

- CPF e CNPJ so contam quando passam no digito verificador, formatados ou com rotulo ("CPF:");
  numero solto de onze digitos fica de fora, porque codigo de pedido tambem tem onze digitos;
- e-mail so conta quando e de terceiro: dominio de exemplo, endereco permitido no config,
  "git@" de remoto e nome de arquivo como "icone@2x.png" ficam de fora;
- telefone so conta com DDD entre parenteses ou com +55, que e o jeito de escrever telefone e
  nao o de escrever um numero qualquer.

A extensao de saude (cartao SUS pelo digito verificador, carteirinha, nome rotulado de paciente
ou beneficiario, data de nascimento rotulada) vem desligada e liga em
barreira.dados_pessoais.saude, no sistema/config.json. Padrao proprio do seu dominio entra em
barreira.dados_pessoais.padroes_extras, com nome e expressao regular.

Marcador de excecao: linha com `allowlist-pessoal` e ignorada, para exemplo em documentacao.
"""
import re

MARCADOR = "allowlist-pessoal"

PADRAO_REGRAS = {
    "ligado": True,
    "cpf": True,
    "cnpj": False,
    "email": True,
    "telefone": True,
    "saude": False,
    "emails_permitidos": ["@exemplo.com", "@exemplo.com.br", "@example.com", "@example.org",
                          "@example.net", "@users.noreply.github.com"],
    "padroes_extras": [],
}

# Mascara de saida liga tudo: mascarar a mais nunca vaza nada.
TUDO = dict(PADRAO_REGRAS, cpf=True, cnpj=True, email=True, telefone=True, saude=True)


def _cpf_valido(d):
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10) % 11 % 10 != int(d[n]):
            return False
    return True


def _cnpj_valido(d):
    if len(d) != 14 or d == d[0] * 14:
        return False
    for n, pesos in ((12, [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]),
                     (13, [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2])):
        resto = sum(int(d[i]) * pesos[i] for i in range(n)) % 11
        if (0 if resto < 2 else 11 - resto) != int(d[n]):
            return False
    return True


def _cns_valido(d):
    """Cartao Nacional de Saude: 15 digitos, comeca com 1, 2, 7, 8 ou 9, e a soma ponderada de
    15 ate 1 e divisivel por 11."""
    if len(d) != 15 or d[0] not in "12789":
        return False
    return sum(int(x) * (15 - i) for i, x in enumerate(d)) % 11 == 0


def _digitos(texto):
    return re.sub(r"\D", "", texto)


_CPF_FORMATADO = re.compile(r"(?<![\d.])(\d{3})\.\d{3}\.\d{3}-(\d{2})(?![\d-])")
_CPF_ROTULADO = re.compile(r"(?i)\bcpf\b\s*(?:n[ºo°.]*)?\s*[:=#-]?\s*(\d{11})\b")
_CNPJ = re.compile(r"(?<![\d.])(\d{2})\.\d{3}\.\d{3}/\d{4}-(\d{2})(?![\d-])")
_EMAIL = re.compile(r"(?<![\w.+-])([A-Za-z0-9._%+-]+)@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.([A-Za-z]{2,}))\b")
_TELEFONE = re.compile(r"(?<![\w(])((?:\+55\s?\(?\d{2}\)?|\(\d{2}\))\s?)(9?\d{4})[-\s]?(\d{4})(?!\d)")
_CNS = re.compile(r"(?<!\d)(\d{3}[ .]?\d{4}[ .]?\d{4}[ .]?\d{4})(?!\d)")
_CARTEIRINHA = re.compile(
    r"(?i)\b(carteirinha|cart[aã]o do benefici[aá]rio|matr[ií]cula do benefici[aá]rio)"
    r"\b\s*(?:n[ºo°.]*)?\s*[:=#-]?\s*\d[\d .-]{7,}")
_NOME_ROTULADO = re.compile(
    r"(?i)\b(benefici[aá]ri[oa]|paciente|titular|dependente)\s*[:=-]\s*"
    r"[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+(?:\s+(?:d[aeo]s?\s+)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ][a-záéíóúâêôãõç]+)+")
_NASCIMENTO = re.compile(
    r"(?i)\b(data de nascimento|nascimento|dt[_ ]?nasc)\s*[:=-]\s*\d{2}[/-]\d{2}[/-]\d{4}")

# Terminacao que e extensao de arquivo e nao dominio: "icone@2x.png", "foto@capa.jpg".
_EXTENSOES = {"png", "jpg", "jpeg", "gif", "svg", "webp", "ico", "md", "json", "py", "js", "ts",
              "css", "html", "txt", "csv", "pdf", "tmdl", "dax", "sql", "yml", "yaml", "xml",
              "zip", "lock", "map"}


def regras(cfg_secao=None):
    """As regras efetivas: o padrao, com o que vier do config por cima."""
    efetivas = dict(PADRAO_REGRAS)
    for chave, valor in (cfg_secao or {}).items():
        if not str(chave).startswith("_"):
            efetivas[chave] = valor
    return efetivas


def _email_permitido(usuario, dominio, extensao, permitidos):
    if extensao.lower() in _EXTENSOES or usuario.lower() in ("git", "noreply", "no-reply"):
        return True
    endereco = ("%s@%s" % (usuario, dominio)).lower()
    for p in permitidos or []:
        p = str(p).strip().lower()
        if not p:
            continue
        if p.startswith("@"):
            if dominio.lower() == p[1:] or dominio.lower().endswith("." + p[1:]):
                return True
        elif endereco == p:
            return True
    return False


def _extras(r):
    saida = []
    for item in r.get("padroes_extras") or []:
        try:
            saida.append((str(item.get("nome") or "padrão do config"), re.compile(item["regex"])))
        except Exception:
            continue  # expressao invalida: o verificar aponta, a barreira segue
    return saida


def achados(texto, r=None):
    """Lista de (tipo, amostra mascarada). Nunca devolve o valor inteiro."""
    r = r or PADRAO_REGRAS
    if not r.get("ligado", True):
        return []
    extras = _extras(r)
    resultado = []
    for linha in (texto or "").splitlines():
        if MARCADOR in linha.lower():
            continue
        if r.get("cpf"):
            for m in _CPF_FORMATADO.finditer(linha):
                if _cpf_valido(_digitos(m.group(0))):
                    resultado.append(("CPF", m.group(1) + ".xxx.xxx-" + m.group(2)))
            for m in _CPF_ROTULADO.finditer(linha):
                if _cpf_valido(m.group(1)):
                    resultado.append(("CPF", m.group(1)[:3] + "xxxxxx" + m.group(1)[-2:]))
        if r.get("cnpj"):
            for m in _CNPJ.finditer(linha):
                if _cnpj_valido(_digitos(m.group(0))):
                    resultado.append(("CNPJ", m.group(1) + ".xxx.xxx/xxxx-" + m.group(2)))
        if r.get("email"):
            for m in _EMAIL.finditer(linha):
                if not _email_permitido(m.group(1), m.group(2), m.group(3), r.get("emails_permitidos")):
                    resultado.append(("e-mail", m.group(1)[:2] + "***@" + m.group(2)))
        if r.get("telefone"):
            for m in _TELEFONE.finditer(linha):
                resultado.append(("telefone", m.group(1).strip() + " xxxx-" + m.group(3)))
        if r.get("saude"):
            for m in _CNS.finditer(linha):
                if _cns_valido(_digitos(m.group(1))):
                    resultado.append(("cartão SUS", m.group(1)[:3] + " xxxx xxxx xxxx"))
            for m in _CARTEIRINHA.finditer(linha):
                resultado.append(("carteirinha", m.group(1) + ": xxxx"))
            for m in _NOME_ROTULADO.finditer(linha):
                resultado.append(("nome de " + m.group(1).lower(), m.group(1) + ": <nome>"))
            for m in _NASCIMENTO.finditer(linha):
                resultado.append(("data de nascimento", m.group(1) + ": xx/xx/xxxx"))
        for nome, padrao in extras:
            for _ in padrao.finditer(linha):
                resultado.append((nome, "<%s>" % nome))
    return resultado


def mascarar(texto, r=None):
    """Texto com o dado pessoal mascarado, e a contagem por tipo.

    A mascara e parcial de proposito, preservando comeco e fim (123.xxx.xxx-09,
    (11) xxxxx-4321, fu***@dominio): quem recebe costuma ja ter o dado e precisa conferir que a
    linha fala da pessoa certa. Mascara parcial e dado tratado, e nao anonimizado."""
    r = r or TUDO
    contagem = {}

    def conta(tipo):
        contagem[tipo] = contagem.get(tipo, 0) + 1

    extras = _extras(r)
    linhas = (texto or "").split("\n")
    for i, linha in enumerate(linhas):
        if MARCADOR in linha.lower():
            continue

        def cpf(m):
            if _cpf_valido(_digitos(m.group(0))):
                conta("CPF")
                return m.group(1) + ".xxx.xxx-" + m.group(2)
            return m.group(0)

        def cpf_rot(m):
            if _cpf_valido(m.group(1)):
                conta("CPF")
                return m.group(0).replace(m.group(1), m.group(1)[:3] + "xxxxxx" + m.group(1)[-2:])
            return m.group(0)

        def cnpj(m):
            if _cnpj_valido(_digitos(m.group(0))):
                conta("CNPJ")
                return m.group(1) + ".xxx.xxx/xxxx-" + m.group(2)
            return m.group(0)

        def email(m):
            if _email_permitido(m.group(1), m.group(2), m.group(3), r.get("emails_permitidos")):
                return m.group(0)
            conta("e-mail")
            usuario = m.group(1)
            visivel = usuario[:2] if len(usuario) > 3 else usuario[:1]
            return "%s%s@%s" % (visivel, "*" * max(len(usuario) - len(visivel), 1), m.group(2))

        def telefone(m):
            conta("telefone")
            return "%s%s-%s" % (m.group(1), "x" * len(m.group(2)), m.group(3))

        def cns(m):
            if _cns_valido(_digitos(m.group(1))):
                conta("cartão SUS")
                return "<CNS>"
            return m.group(0)

        if r.get("cpf"):
            linha = _CPF_ROTULADO.sub(cpf_rot, _CPF_FORMATADO.sub(cpf, linha))
        if r.get("cnpj"):
            linha = _CNPJ.sub(cnpj, linha)
        if r.get("email"):
            linha = _EMAIL.sub(email, linha)
        if r.get("telefone"):
            linha = _TELEFONE.sub(telefone, linha)
        if r.get("saude"):
            linha = _CNS.sub(cns, linha)
            for padrao, troca, tipo in ((_CARTEIRINHA, r"\1: <CARTEIRINHA>", "carteirinha"),
                                        (_NOME_ROTULADO, r"\1: <NOME>", "nome rotulado"),
                                        (_NASCIMENTO, r"\1: <DATA>", "data de nascimento")):
                linha, n = padrao.subn(troca, linha)
                if n:
                    contagem[tipo] = contagem.get(tipo, 0) + n
        for nome, padrao in extras:
            linha, n = padrao.subn("<%s>" % nome.upper(), linha)
            if n:
                contagem[nome] = contagem.get(nome, 0) + n
        linhas[i] = linha
    return "\n".join(linhas), contagem


def padroes_invalidos(r):
    """Nomes dos padroes extras do config cuja expressao nao compila, para o verificar."""
    ruins = []
    for item in (r or {}).get("padroes_extras") or []:
        try:
            re.compile(item["regex"])
        except Exception:
            ruins.append(str((item or {}).get("nome") if isinstance(item, dict) else item))
    return ruins
