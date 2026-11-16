#!/usr/bin/env python3
"""Hook PreToolUse: barreira de escrita do caderno.

A regua e sobre sair, e nao sobre ver. Ler qualquer coisa na maquina continua livre; o que esta
barreira segura e a gravacao, antes que ela aconteca. Ela recusa, e so isto:

1. destino com variavel que o hook nao consegue resolver (o caminho avaliado nao existiria);
2. escrita, remocao ou movimento dentro de uma fonte declarada em barreira.fontes_imutaveis, que
   e a pasta de onde se migra: copia-se para dentro do caderno e trabalha-se na copia;
3. escrita no log bruto (local/.log/), que e escrito so pelos hooks;
4. arquivo com `fechado: true` no frontmatter, que e o dia ja fechado;
5. em area imutavel (barreira.areas_imutaveis, por padrao entrada/): editar, apagar ou mover o
   que ja entrou. Arquivo novo entra; o que entrou nao muda;
6. segredo com valor literal indo para caminho versionado;
7. dado pessoal de terceiro (CPF, e-mail, telefone e o que o config ligar) indo para caminho
   versionado.

Fora do git (local/, espelho/, o que barreira.fora_do_git listar e o que o .gitignore cobrir) os
itens 6 e 7 nao valem: ali e onde se trabalha com o material real.

Cobre Write, Edit, MultiEdit, NotebookEdit, Bash e PowerShell. No shell a deteccao e por padrao,
e o limite dela esta escrito em .claude/rules/seguranca.md. A trava do .githooks/pre-commit e a
rede embaixo.

Marcadores de excecao, so para linha de exemplo em documentacao: `allowlist-secret` para segredo e
`allowlist-pessoal` para dado pessoal.

No shell, este hook tambem anota a hora em que o comando comecou, para o log_acao.py achar depois,
pela data de modificacao, o que um script gravou sem dizer o caminho.

Exit 2 recusa a chamada e devolve a mensagem para o Claude. Erro do proprio hook libera.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _comum  # noqa: E402
import _config  # noqa: E402
import _dados_pessoais  # noqa: E402


def recusar(texto):
    sys.stderr.write("[BLOQUEADO] " + texto.strip() + "\n")
    return 2


def resolver(bruto, raiz, bases):
    """(relativo ao caderno, absoluto) para cada base possivel. O relativo vem vazio quando o
    destino cai fora do caderno."""
    saida = []
    for base in bases:
        abso = _comum.absoluto(bruto, base)
        if abso:
            saida.append((_comum.relativo(abso, raiz), abso))
    return saida


def main():
    entrada = _comum.ler_entrada()
    raiz = _comum.raiz_do_projeto(entrada)
    ferramenta = entrada.get("tool_name") or ""
    if ferramenta in ("Bash", "PowerShell"):
        _comum.marcar_inicio_do_comando(entrada, raiz)

    cfg = _config.carregar(raiz)
    barreira = _config.secao(cfg, "barreira")
    if not barreira.get("ligada", True):
        return 0

    escritas = _comum.alvos_de_escrita(entrada)
    remocoes = _comum.alvos_de_remocao(entrada)
    if not escritas and not remocoes:
        return 0

    bases = _comum.bases_de_resolucao(entrada, raiz)
    versionados = []

    for bruto, remove in [(a, False) for a in escritas] + [(a, True) for a in remocoes]:
        if _comum.tem_variavel_nao_resolvida(bruto):
            return recusar(
                "destino com variável que a barreira não resolve: %s\nA variável não foi "
                "atribuída neste mesmo comando, então o caminho avaliado não existe. Use caminho "
                "absoluto literal, ou escreva por Write e Edit." % bruto)

        for rel, abso in resolver(bruto, raiz, bases):
            fonte = _comum.fonte_imutavel(abso, barreira)
            if fonte:
                return recusar(
                    "%s cai dentro de uma fonte imutável (%s).\nA fonte não é editada, apagada "
                    "nem movida enquanto a migração não for validada. Copie para dentro do "
                    "caderno e trabalhe na cópia. Se a intenção era gravar no caderno, o shell "
                    "pode estar parado em outra pasta: use caminho absoluto." % (bruto, fonte))
            if not rel:
                continue  # fora do caderno: temporario, /dev/null, outra pasta da maquina

            if _comum.dentro_do_log(rel):
                return recusar(
                    "%s é o log bruto do caderno. Quem escreve ali são os hooks, e o log editado "
                    "à mão deixa de provar o que aconteceu. Correção vai na narrativa do diário."
                    % rel)

            if os.path.isfile(abso) and rel.lower().endswith(".md") and _comum.dia_fechado(abso):
                return recusar(
                    "%s está fechado (fechado: true no frontmatter) e não é mais reescrito. O "
                    "que faltou entra no diário do dia seguinte, citando este." % rel)

            imutavel = _comum.area_imutavel(rel, barreira)
            if imutavel and (remove or os.path.exists(abso)):
                return recusar(
                    "%s está em área imutável (%s). O que entra ali entra uma vez e não é "
                    "editado, apagado nem movido. Arquivo novo pode entrar; o trabalho derivado "
                    "vai para a demanda ou para conhecimento/." % (rel, imutavel))

            if not remove and not _comum.fora_do_git_por_config(rel, barreira):
                versionados.append(rel)

    if not versionados:
        return 0

    texto = _comum.conteudo_escrito(entrada)
    segredo = _comum.linhas_com_segredo(texto)
    pessoais = _dados_pessoais.achados(texto, _dados_pessoais.regras(barreira.get("dados_pessoais")))
    if not segredo and not pessoais:
        return 0

    # So agora pergunta ao git, que custa um processo: o .gitignore pode liberar o destino.
    versionados = [r for r in dict.fromkeys(versionados) if not _comum.fora_do_git(r, raiz, barreira)]
    if not versionados:
        return 0
    destino = ", ".join(versionados[:3])

    if segredo:
        return recusar(
            "possível segredo com valor literal indo para caminho versionado (%s), em %d "
            "linha(s).\nTroque o valor por <TOKEN> ou <SECRET>, leia de variável de ambiente, ou "
            "grave em local/, que fica fora do git. Linha de exemplo em documentação leva o "
            "marcador allowlist-secret." % (destino, len(segredo)))

    tipos = sorted({t for t, _ in pessoais})
    amostras = ", ".join(sorted({a for _, a in pessoais})[:3])
    return recusar(
        "dado pessoal de terceiro indo para caminho versionado (%s): %s (%s).\nTire o dado, "
        "troque por exemplo fictício ou agregado, ou passe o texto por "
        "python .claude/scripts/mascarar.py. Material bruto mora em local/. Linha de exemplo em "
        "documentação leva o marcador allowlist-pessoal." % (destino, ", ".join(tipos), amostras))


if __name__ == "__main__":
    _comum.executar(main)
