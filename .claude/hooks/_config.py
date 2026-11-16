#!/usr/bin/env python3
"""Leitura dos parametros do sistema, com sobreposicao por maquina.

Os hooks e os scripts leem daqui em vez de guardar valor fixo no codigo. A ordem de leitura e:

1. PADRAO, abaixo, que garante que tudo funciona mesmo sem arquivo nenhum;
2. sistema/config.json, versionado, com a explicacao de cada secao em `_leia_me`;
3. sistema/config.local.json, fora do git, com o que muda de uma maquina para outra.

Cada camada sobrepoe a anterior chave a chave, entao o config.local.json so precisa ter o que
difere. Texto aceita ~ e variavel de ambiente (%USERPROFILE% no Windows, $HOME no resto).

Falha em silencio de proposito: um config com virgula sobrando nao pode derrubar a sessao. Quem
aponta o defeito e o verificar.cmd, pela funcao `problemas`.
"""
import copy
import json
import os
import re

PADRAO = {
    "abertura": {
        "git_pull": True,
        "git_pull_tempo_limite_seg": 20,
        "gravar_painel": True,
        "dias_para_esquecida": 21,
        "teto_esquecidas_no_painel": 8,
        "janela_sem_narrativa_dias": 7,
        "dias_para_parada": 5,
    },
    "gavetas": {
        "TSK": "Tasks de sprint",
        "INC": "Incidentes",
        "BI": "Projetos de BI",
        "APP": "Aplicação",
    },
    "registro": {
        "repo_trabalho": "",
        "extensoes": [".md", ".py", ".html", ".json", ".tmdl", ".dax", ".sql", ".yml", ".yaml"],
        "janela_confirmacao_seg": 90,
        "varrer_apos_comando": True,
        "areas_varridas": ["demandas", "conhecimento", "gerencial", "diario", "contexto",
                           "entrada", "sistema", ".claude"],
        "teto_varredura_seg": 2,
        "log_interacao": True,
        "trecho_do_pedido_caracteres": 90,
        "diario_automatico": True,
        "diario_teto_arquivos": 12,
    },
    "cobranca_diario": {
        "ligada": True,
        "minimo_de_escritas": 3,
        "areas": ["demandas", "conhecimento", "gerencial", ".claude"],
    },
    "barreira": {
        "ligada": True,
        "fora_do_git": ["local/", "espelho/"],
        "usar_gitignore": True,
        "areas_imutaveis": ["entrada/"],
        "fontes_imutaveis": [],
        "dados_pessoais": {
            "ligado": True,
            "cpf": True,
            "cnpj": False,
            "email": True,
            "telefone": True,
            "saude": False,
            "emails_permitidos": ["@exemplo.com", "@exemplo.com.br", "@example.com",
                                  "@example.org", "@example.net", "@users.noreply.github.com"],
            "padroes_extras": [],
        },
    },
    "fechamento": {
        "plano_do_dia": "gerencial/dia/{data}.md",
        "secao_do_plano": "Hoje",
    },
    "ritmo": {
        "pasta_briefing": "gerencial/briefing",
        "prioridades_max": 3,
        "grade_semanal": False,
        "janela_escorregou_dias": 14,
        "escorregou_vira_pergunta": 3,
        "janela_prazo_dias": 7,
    },
    "revisao": {
        "pasta": "gerencial/revisao",
        "incluir_notas": True,
        "repeticoes_para_decisao": 3,
    },
    "frentes": {
        "powerbi": True,
        "aplicacao": True,
    },
    "modulos": {
        "iniciativas": {"ligado": False, "limite_wip": 2, "indice": "IDEIAS.md",
                        "pasta_paginas": "gerencial/iniciativas"},
        "fechamento_iniciativa": {"ligado": False, "exigir_veredito_qa": True},
        "horas": {"ligado": False, "intervalo_max_min": 30, "minimo_por_bloco_min": 15,
                  "apontamento": "gerencial/horas/apontamento.md", "pasta": "gerencial/horas"},
        "bpmn": {"ligado": False, "pasta_saida": "gerencial/processos"},
        "pdf": {"ligado": False, "autor": "", "cargo": "", "classificacao": "Uso interno",
                "fonte": "Calibri", "capa": True, "sumario": True, "motor": "auto",
                "libreoffice": ""},
        "infografico": {"ligado": False, "largura_px": 1080, "escala": 2},
        "prazos": {"ligado": True, "antecedencia_dias": 3},
        "cientista": {"ligado": False},
    },
    "metodo": {
        "teto_linhas_claude_md": 120,
        "teto_linhas_memoria": 200,
    },
    "atualizacao": {
        "repositorio_github": "Bellmonte/sistema-assistido",
        "branch": "main",
        "remoto_git": "upstream",
    },
}

ARQUIVOS = ("config.json", "config.local.json")


def _expandir(valor):
    if isinstance(valor, str):
        return os.path.expanduser(os.path.expandvars(valor))
    if isinstance(valor, list):
        return [_expandir(v) for v in valor]
    if isinstance(valor, dict):
        return {k: _expandir(v) for k, v in valor.items()}
    return valor


def _mesclar(base, extra):
    for chave, valor in extra.items():
        if isinstance(valor, dict) and isinstance(base.get(chave), dict):
            _mesclar(base[chave], valor)
        else:
            base[chave] = valor
    return base


def _ler(caminho):
    with open(caminho, encoding="utf-8-sig") as fh:
        dados = json.load(fh)
    if not isinstance(dados, dict):
        raise ValueError("o arquivo precisa ser um objeto JSON, entre chaves")
    return dados


def carregar(raiz):
    """Config efetivo da maquina: padrao, config.json e config.local.json, nessa ordem."""
    cfg = copy.deepcopy(PADRAO)
    for nome in ARQUIVOS:
        caminho = os.path.join(raiz, "sistema", nome)
        if not os.path.isfile(caminho):
            continue
        try:
            _mesclar(cfg, _ler(caminho))
        except Exception:
            continue
    return _expandir(cfg)


def secao(cfg, nome):
    """Uma secao sem as chaves de explicacao (`_leia_me` e afins)."""
    return {k: v for k, v in (cfg.get(nome) or {}).items() if not str(k).startswith("_")}


def modulo(cfg, nome):
    """Parametros de um modulo opcional, ja com o padrao, e com `ligado` sempre presente.

    Aceita a forma curta `"horas": true` no config, que liga o modulo com os parametros padrao.
    """
    saida = copy.deepcopy(PADRAO["modulos"].get(nome) or {"ligado": False})
    valor = (cfg.get("modulos") or {}).get(nome)
    if isinstance(valor, bool):
        saida["ligado"] = valor
    elif isinstance(valor, dict):
        saida.update({k: v for k, v in valor.items() if not str(k).startswith("_")})
    saida["ligado"] = bool(saida.get("ligado"))
    return saida


def modulo_ligado(cfg, nome):
    return modulo(cfg, nome)["ligado"]


def repo_trabalho(cfg):
    """Caminho do repositorio de codigo coberto pelo log, se houver.

    Vale o config (de preferencia o config.local.json, porque o caminho e da maquina). A
    variavel CADERNO_REPO_TRABALHO continua aceita para quem ja usava assim.
    """
    valor = (cfg.get("registro") or {}).get("repo_trabalho") or os.environ.get("CADERNO_REPO_TRABALHO", "")
    return os.path.expanduser(os.path.expandvars(valor)) if valor else ""


def problemas(raiz):
    """Lista de defeitos nos arquivos de config, em portugues, para o verificar mostrar."""
    saida = []
    for nome in ARQUIVOS:
        caminho = os.path.join(raiz, "sistema", nome)
        if not os.path.isfile(caminho):
            if nome == "config.json":
                saida.append("falta o sistema/config.json")
            continue
        try:
            dados = _ler(caminho)
        except ValueError as erro:
            saida.append("sistema/%s com erro de formato (%s). Costuma ser vírgula sobrando ou "
                         "faltando." % (nome, erro))
            continue
        except OSError as erro:
            saida.append("não consegui abrir sistema/%s (%s)" % (nome, erro))
            continue
        for chave, valor in dados.items():
            if chave.startswith("_"):
                continue
            if chave not in PADRAO:
                saida.append("sistema/%s tem a seção '%s', que nenhum hook lê (erro de digitação?)"
                             % (nome, chave))
            elif isinstance(PADRAO[chave], dict) and not isinstance(valor, dict):
                saida.append("sistema/%s: a seção '%s' devia ser um objeto entre chaves" % (nome, chave))
        modulos = dados.get("modulos")
        for nome_mod, valor in (modulos.items() if isinstance(modulos, dict) else ()):
            if str(nome_mod).startswith("_"):
                continue
            if nome_mod not in PADRAO["modulos"]:
                saida.append("sistema/%s tem o módulo '%s', que não existe (os módulos são: %s)"
                             % (nome, nome_mod, ", ".join(PADRAO["modulos"])))
            elif not isinstance(valor, (bool, dict)):
                saida.append("sistema/%s: o módulo '%s' devia ser true, false ou um objeto entre chaves"
                             % (nome, nome_mod))
        pessoais = (dados.get("barreira") or {}).get("dados_pessoais") if isinstance(dados.get("barreira"), dict) else None
        if isinstance(pessoais, dict):
            for item in pessoais.get("padroes_extras") or []:
                try:
                    re.compile(item["regex"])
                except Exception:
                    saida.append("sistema/%s: o padrão extra %s em barreira.dados_pessoais não é uma "
                                 "expressão regular válida, e a barreira vai ignorá-lo"
                                 % (nome, json.dumps(item, ensure_ascii=False)[:80]))
    return saida
