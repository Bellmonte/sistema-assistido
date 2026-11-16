#!/usr/bin/env python3
"""Infografico de uma pagina, com paleta neutra, a partir de um JSON.

Modulo opcional `infografico` (sistema/config.json, modulos.infografico). O modelo fixo mora em
.claude/skills/infografico/modelo.html, com a paleta em variaveis CSS e sem marca de ninguem, e o
exemplo ficticio ao lado dele. A descricao:

    {
      "titulo": "...", "subtitulo": "...",                         subtitulo opcional
      "numeros": [{"valor": "38%", "rotulo": "..."}],              de 0 a 4
      "blocos": [{"titulo": "...", "texto": "..."}],               de 0 a 6
      "passos": ["...", "..."],                                    opcional
      "rodape": "Fonte: ..."                                       opcional
    }

    python .claude/scripts/infografico.py <descricao.json> [--saida peca.html] [--png] [--altura N]

Sai sempre o HTML autocontido, que abre em qualquer navegador. Com --png, o Edge ou o Chrome da
maquina, em modo sem janela, tira a foto em modulos.infografico.escala vezes a resolucao; sem
navegador, o HTML fica pronto e a mensagem diz o que faltou. A altura do PNG e estimada pelo
conteudo, e --altura corrige quando a peca cortar ou sobrar. Confira a imagem a olho antes de
entregar.

Saida: 0 gerado, 2 descricao com problema, 3 HTML gerado e PNG nao. Com o modulo desligado, diz
isso e sai 0 sem gerar nada.
"""
import argparse
import html
import io
import json
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _config  # noqa: E402

MODULO = "infografico"
MODELO = os.path.join(AQUI, "..", "skills", "infografico", "modelo.html")
NAVEGADORES = ("msedge", "chrome", "google-chrome", "chromium", "chromium-browser")
CAMINHOS_WINDOWS = (r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def e(texto):
    return html.escape(str(texto or ""), quote=True)


def conferir(desc):
    problemas = []
    if not isinstance(desc, dict):
        return ["a descrição precisa ser um objeto JSON, entre chaves"]
    if not str(desc.get("titulo") or "").strip():
        problemas.append("falta o título")
    if len(desc.get("numeros") or []) > 4:
        problemas.append("são no máximo 4 números, para a peça continuar legível")
    if len(desc.get("blocos") or []) > 6:
        problemas.append("são no máximo 6 blocos, o resto vai para outra peça")
    for n, item in enumerate(desc.get("numeros") or [], 1):
        if not isinstance(item, dict) or not item.get("valor") or not item.get("rotulo"):
            problemas.append("o número %d precisa de valor e rótulo" % n)
    for n, item in enumerate(desc.get("blocos") or [], 1):
        if not isinstance(item, dict) or not item.get("titulo"):
            problemas.append("o bloco %d precisa de título" % n)
    return problemas


def montar(desc, largura):
    with io.open(MODELO, encoding="utf-8") as fh:
        modelo = fh.read()
    numeros = "".join('<div class="numero"><div class="valor">%s</div><div class="rotulo">%s</div></div>'
                      % (e(n["valor"]), e(n["rotulo"])) for n in desc.get("numeros") or [])
    blocos = "".join('<section class="bloco"><h2>%s</h2><p>%s</p></section>'
                     % (e(b["titulo"]), e(b.get("texto", ""))) for b in desc.get("blocos") or [])
    passos = "".join("<li>%s</li>" % e(p) for p in desc.get("passos") or [])
    trocas = {
        "{{titulo}}": e(desc["titulo"]),
        "{{subtitulo}}": '<p class="subtitulo">%s</p>' % e(desc["subtitulo"]) if desc.get("subtitulo") else "",
        "{{numeros}}": '<div class="numeros">%s</div>' % numeros if numeros else "",
        "{{blocos}}": '<div class="blocos">%s</div>' % blocos if blocos else "",
        "{{passos}}": '<ol class="passos">%s</ol>' % passos if passos else "",
        "{{rodape}}": "<footer>%s</footer>" % e(desc["rodape"]) if desc.get("rodape") else "",
        "{{largura}}": str(int(largura)),
    }
    for marca, valor in trocas.items():
        modelo = modelo.replace(marca, valor)
    return modelo


def altura_estimada(desc):
    altura = 200 + (60 if desc.get("subtitulo") else 0)
    if desc.get("numeros"):
        altura += 200
    altura += ((len(desc.get("blocos") or []) + 1) // 2) * 190
    altura += len(desc.get("passos") or []) * 72 + (40 if desc.get("passos") else 0)
    return altura + (80 if desc.get("rodape") else 0)


def achar_navegador():
    for nome in NAVEGADORES:
        achado = shutil.which(nome)
        if achado:
            return achado
    if os.name == "nt":
        for caminho in CAMINHOS_WINDOWS:
            if os.path.isfile(caminho):
                return caminho
    return ""


def foto(html_path, png_path, largura, altura, escala):
    navegador = achar_navegador()
    if not navegador:
        return "não achei Edge nem Chrome nesta máquina"
    url = "file:///" + os.path.abspath(html_path).replace("\\", "/").lstrip("/")
    try:
        subprocess.run([navegador, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        "--force-device-scale-factor=%s" % escala, "--window-size=%d,%d" % (largura, altura),
                        "--screenshot=%s" % os.path.abspath(png_path), url],
                       capture_output=True, timeout=90, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as erro:
        return "o navegador não rodou (%s)" % type(erro).__name__
    return "" if os.path.isfile(png_path) else "o navegador não gravou a imagem"


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Infográfico de uma página com paleta neutra.")
    a.add_argument("descricao")
    a.add_argument("--saida", default="")
    a.add_argument("--png", action="store_true")
    a.add_argument("--altura", type=int, default=0)
    args = a.parse_args(argv)
    r = raiz()
    cfg = _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        print("O módulo infografico está desligado (modulos.infografico.ligado em sistema/config.json). "
              "Nada foi gerado.")
        return 0
    try:
        with io.open(args.descricao, encoding="utf-8-sig") as fh:
            desc = json.load(fh)
    except (OSError, ValueError) as erro:
        print("Não consegui ler a descrição %s (%s)." % (args.descricao, erro))
        return 2
    problemas = conferir(desc)
    if problemas:
        print("A descrição tem %d problema(s), e nada foi gerado:" % len(problemas))
        for p in problemas:
            print("- " + p)
        return 2
    p = _config.modulo(cfg, MODULO)
    largura = int(p.get("largura_px") or 1080)
    saida = os.path.abspath(args.saida or os.path.splitext(args.descricao)[0] + ".html")
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    with io.open(saida, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(montar(desc, largura))
    if not args.png:
        print("Gerado %s. Para a imagem, rode de novo com --png." % saida)
        return 0
    png = os.path.splitext(saida)[0] + ".png"
    motivo = foto(saida, png, largura, args.altura or altura_estimada(desc), p.get("escala") or 2)
    if motivo:
        print("O PNG não saiu: %s. O HTML ficou pronto em %s, e o print pode ser tirado do navegador."
              % (motivo, saida))
        return 3
    print("Gerado %s e %s. Confira a imagem a olho antes de entregar." % (saida, png))
    return 0


if __name__ == "__main__":
    sys.exit(main())
