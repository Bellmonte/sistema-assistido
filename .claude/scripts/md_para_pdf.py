#!/usr/bin/env python3
"""Conversor de documento: markdown para .docx e, com --pdf, para PDF.

Modulo opcional `pdf` (sistema/config.json, modulos.pdf). Serve ao documento que sai para outra
pessoa, pela .claude/rules/documento-que-sai.md: o markdown continua sendo a fonte versionada, e o
.docx ou o PDF e o arquivo entregue, gerado de novo sempre que a fonte muda.

Dependencias, declaradas:
- python-docx, obrigatoria (python -m pip install python-docx). Sem ela o script para com essa
  mesma instrucao e nao gera nada;
- para o PDF, uma de duas: o Microsoft Word, no Windows, que exporta o PDF com o sumario
  atualizado; ou o LibreOffice, em qualquer sistema (soffice). O motor sai de modulos.pdf.motor
  (auto tenta o Word e depois o LibreOffice). Sem nenhum dos dois, o .docx fica pronto ao lado da
  fonte, e a mensagem diz o que faltou.

    python .claude/scripts/md_para_pdf.py <fonte.md> [saida.docx] [--pdf] [--motor auto|word|libreoffice]
        [--sem-capa] [--sem-sumario] [--autor "..."] [--cargo "..."] [--versao N] [--data DD-MM-AAAA]
        [--classificacao "..."]

O que o markdown pode ter: titulo de nivel 1 a 4, paragrafo, negrito, italico, codigo em linha e
em bloco, lista com marcador e numerada, citacao, regua, tabela, imagem (![legenda](caminho), com
caminho relativo ao .md), quebra de pagina (<!-- quebra -->) e troca de orientacao
(<!-- paisagem --> e <!-- retrato -->). O frontmatter e ignorado. O primeiro titulo de nivel 1 vira
o titulo da capa. Corpo justificado, tabela alinhada a esquerda, linha de tabela que nao parte entre
paginas e cabecalho que se repete. Cada linha de citacao vira um paragrafo proprio.

Saida: 0 gerado, 2 falta dependencia ou a fonte nao abre, 3 o .docx saiu e o PDF nao (o motivo vai
na tela). Com o modulo desligado, diz isso e sai 0 sem gerar nada.
"""
import argparse
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "hooks"))
import _config  # noqa: E402

MODULO = "pdf"
INSTALAR = "python -m pip install python-docx"
COR_TITULO = (0x2E, 0x3A, 0x46)   # grafite azulado, sem marca de ninguem
COR_CORPO = (0x26, 0x26, 0x26)
COR_SUAVE = (0x6B, 0x72, 0x80)


def raiz():
    # CADERNO_RAIZ existe para a bateria de teste rodar contra um caderno de mentira
    return os.path.abspath(os.environ.get("CADERNO_RAIZ") or os.path.join(AQUI, "..", ".."))


def tem_python_docx():
    return importlib.util.find_spec("docx") is not None


# --- montagem do .docx ----------------------------------------------------------------------

def converter(fonte, destino, opcoes):
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    def campo(paragrafo, instrucao, provisorio):
        run = paragrafo.add_run()
        for tipo, texto in (("begin", None), ("instr", instrucao), ("separate", None), ("texto", provisorio),
                            ("end", None)):
            if tipo == "instr":
                el = OxmlElement("w:instrText")
                el.set(qn("xml:space"), "preserve")
                el.text = texto
            elif tipo == "texto":
                el = OxmlElement("w:t")
                el.text = texto
            else:
                el = OxmlElement("w:fldChar")
                el.set(qn("w:fldCharType"), tipo)
            run._r.append(el)

    def inline(paragrafo, texto):
        for pedaco in re.split(r"(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*|_[^_]+_)", texto):
            if not pedaco:
                continue
            if pedaco.startswith("**") and pedaco.endswith("**"):
                paragrafo.add_run(pedaco[2:-2]).bold = True
            elif pedaco.startswith("`") and pedaco.endswith("`"):
                run = paragrafo.add_run(pedaco[1:-1])
                run.font.name = "Consolas"
            elif (pedaco[0] in "*_") and pedaco.endswith(pedaco[0]) and len(pedaco) > 2:
                paragrafo.add_run(pedaco[1:-1]).italic = True
            else:
                paragrafo.add_run(re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"\1 (\2)", pedaco))

    def linha_nao_parte(linha, cabecalho=False):
        tr_pr = linha._tr.get_or_add_trPr()
        el = OxmlElement("w:cantSplit")
        tr_pr.append(el)
        if cabecalho:
            el = OxmlElement("w:tblHeader")
            tr_pr.append(el)

    def tabela(doc, linhas):
        celulas = [[c.strip() for c in l.strip().strip("|").split("|")] for l in linhas]
        celulas = [c for c in celulas if not all(set(x) <= set("-: ") for x in c)]
        if not celulas:
            return
        colunas = max(len(c) for c in celulas)
        t = doc.add_table(rows=0, cols=colunas)
        t.style = "Table Grid"
        for i, valores in enumerate(celulas):
            linha = t.add_row()
            linha_nao_parte(linha, cabecalho=(i == 0))
            for j in range(colunas):
                par = linha.cells[j].paragraphs[0]
                par.alignment = WD_ALIGN_PARAGRAPH.LEFT
                inline(par, valores[j] if j < len(valores) else "")
                if i == 0:
                    for run in par.runs:
                        run.bold = True
        doc.add_paragraph()

    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = opcoes["fonte"]
    estilo.font.size = Pt(11)
    estilo.font.color.rgb = RGBColor(*COR_CORPO)
    padroes = doc.styles.element.find(qn("w:docDefaults"))
    if padroes is not None:
        rpr = padroes.find(qn("w:rPrDefault")).find(qn("w:rPr"))
        idioma = OxmlElement("w:lang")
        idioma.set(qn("w:val"), "pt-BR")
        rpr.append(idioma)
    for nivel in range(1, 5):
        h = doc.styles["Heading %d" % nivel]
        h.font.name = opcoes["fonte"]
        h.font.color.rgb = RGBColor(*COR_TITULO)

    with io.open(fonte, encoding="utf-8-sig") as fh:
        texto = fh.read()
    texto = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", texto, flags=re.S)
    linhas = texto.splitlines()
    titulo = next((l[2:].strip() for l in linhas if l.startswith("# ")), os.path.splitext(os.path.basename(fonte))[0])

    secao = doc.sections[0]
    rodape = secao.footer.paragraphs[0]
    rodape.alignment = WD_ALIGN_PARAGRAPH.CENTER
    partes = [x for x in (opcoes["autor"], opcoes["cargo"], opcoes["classificacao"]) if x]
    if partes:
        rodape.add_run(" · ".join(partes) + " · ")
    rodape.add_run("Página ")
    campo(rodape, "PAGE", "1")
    for run in rodape.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(*COR_SUAVE)

    if opcoes["capa"]:
        for _ in range(8):
            doc.add_paragraph()
        p = doc.add_paragraph()
        run = p.add_run(titulo)
        run.bold, run.font.size, run.font.color.rgb = True, Pt(26), RGBColor(*COR_TITULO)
        meta = []
        if opcoes["autor"]:
            meta.append("Elaborado por %s" % opcoes["autor"])
        if opcoes["cargo"]:
            meta.append(opcoes["cargo"])
        meta.append("Versão %s · %s" % (opcoes["versao"], opcoes["data"]))
        if opcoes["classificacao"]:
            meta.append(opcoes["classificacao"])
        for m in meta:
            run = doc.add_paragraph().add_run(m)
            run.font.color.rgb = RGBColor(*COR_SUAVE)
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
    if opcoes["sumario"]:
        run = doc.add_paragraph().add_run("Sumário")  # fora dos estilos de titulo, para nao entrar nele mesmo
        run.bold, run.font.size, run.font.color.rgb = True, Pt(16), RGBColor(*COR_TITULO)
        campo(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\u', "O sumário é atualizado ao abrir no editor.")
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    paragrafo, buffer_tabela, em_codigo, pulou_titulo = [], [], False, False

    def soltar_paragrafo():
        if paragrafo:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            inline(p, " ".join(x.strip() for x in paragrafo))
            paragrafo.clear()

    def soltar_tabela():
        if buffer_tabela:
            tabela(doc, list(buffer_tabela))
            buffer_tabela.clear()

    pasta_fonte = os.path.dirname(os.path.abspath(fonte))
    for linha in linhas:
        crua = linha.rstrip()
        if crua.startswith("```"):
            soltar_paragrafo()
            soltar_tabela()
            em_codigo = not em_codigo
            continue
        if em_codigo:
            run = doc.add_paragraph().add_run(crua)
            run.font.name, run.font.size = "Consolas", Pt(9)
            continue
        if crua.strip().startswith("|"):
            soltar_paragrafo()
            buffer_tabela.append(crua)
            continue
        soltar_tabela()
        marca = crua.strip().lower()
        if marca in ("<!-- quebra -->", "<!-- paisagem -->", "<!-- retrato -->"):
            soltar_paragrafo()
            if marca == "<!-- quebra -->":
                doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            else:
                nova = doc.add_section(WD_SECTION.NEW_PAGE)
                paisagem = marca == "<!-- paisagem -->"
                largura, altura = sorted((nova.page_width, nova.page_height), reverse=paisagem)
                nova.orientation = WD_ORIENT.LANDSCAPE if paisagem else WD_ORIENT.PORTRAIT
                nova.page_width, nova.page_height = largura, altura
            continue
        if not crua.strip():
            soltar_paragrafo()
            continue
        m = re.match(r"^(#{1,4})\s+(.*)$", crua)
        if m:
            soltar_paragrafo()
            nivel = len(m.group(1))
            if nivel == 1 and opcoes["capa"] and not pulou_titulo and m.group(2).strip() == titulo:
                pulou_titulo = True  # o titulo ja esta na capa
                continue
            doc.add_paragraph(m.group(2).strip(), style="Heading %d" % nivel)
            continue
        if re.match(r"^\s*(---|\*\*\*|___)\s*$", crua):
            soltar_paragrafo()
            borda = OxmlElement("w:pBdr")
            baixo = OxmlElement("w:bottom")
            for chave, valor in (("w:val", "single"), ("w:sz", "6"), ("w:space", "1"), ("w:color", "9CA3AF")):
                baixo.set(qn(chave), valor)
            borda.append(baixo)
            doc.add_paragraph()._p.get_or_add_pPr().append(borda)
            continue
        img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)\s*$", crua.strip())
        if img:
            soltar_paragrafo()
            caminho = os.path.join(pasta_fonte, img.group(2))
            if os.path.isfile(caminho):
                doc.add_picture(caminho, width=Cm(15))
                doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            if img.group(1):
                legenda = doc.add_paragraph()
                legenda.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = legenda.add_run(img.group(1))
                run.italic, run.font.size = True, Pt(9)
            continue
        lista = re.match(r"^\s*([-*]|\d+[.)])\s+(.*)$", crua)
        if lista:
            soltar_paragrafo()
            estilo_lista = "List Number" if lista.group(1)[0].isdigit() else "List Bullet"
            inline(doc.add_paragraph(style=estilo_lista), lista.group(2))
            continue
        if crua.lstrip().startswith(">"):
            soltar_paragrafo()
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Cm(1)
            inline(p, crua.lstrip()[1:].strip())
            for run in p.runs:
                run.italic = True
            continue
        paragrafo.append(crua)
    soltar_paragrafo()
    soltar_tabela()
    os.makedirs(os.path.dirname(os.path.abspath(destino)), exist_ok=True)
    doc.save(destino)


# --- exportacao para PDF ----------------------------------------------------------------------

def pelo_word(docx, pdf):
    if os.name != "nt":
        return "o Word só exporta no Windows"
    script = (
        "$ErrorActionPreference='Stop';"
        "try { $w = New-Object -ComObject Word.Application } catch { exit 9 };"
        "$w.Visible = $false;"
        "try { $d = $w.Documents.Open('%s', $false, $true);"
        " foreach ($t in $d.TablesOfContents) { $t.Update() };"
        " $d.ExportAsFixedFormat('%s', 17); $d.Close(0) } finally { $w.Quit() }"
        % (docx.replace("'", "''"), pdf.replace("'", "''")))
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, timeout=180, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as erro:
        return "o PowerShell não rodou (%s)" % type(erro).__name__
    if r.returncode == 9:
        return "o Word não está instalado nesta máquina"
    if r.returncode != 0 or not os.path.isfile(pdf):
        return "o Word não conseguiu exportar (código %s)" % r.returncode
    return ""


def achar_soffice(configurado):
    if configurado:
        return configurado if os.path.isfile(configurado) else ""
    for nome in ("soffice", "libreoffice"):
        achado = shutil.which(nome)
        if achado:
            return achado
    for candidato in (r"C:\Program Files\LibreOffice\program\soffice.exe",
                      "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if os.path.isfile(candidato):
            return candidato
    return ""


def pelo_libreoffice(docx, pdf, configurado):
    soffice = achar_soffice(configurado)
    if not soffice:
        return ("não achei o LibreOffice em %s" % configurado) if configurado else "o LibreOffice não está instalado"
    pasta = tempfile.mkdtemp(prefix="pdf-")
    try:
        r = subprocess.run([soffice, "--headless", "--convert-to", "pdf", "--outdir", pasta, docx],
                           capture_output=True, timeout=180, stdin=subprocess.DEVNULL)
        gerado = os.path.join(pasta, os.path.splitext(os.path.basename(docx))[0] + ".pdf")
        if r.returncode != 0 or not os.path.isfile(gerado):
            return "o LibreOffice não conseguiu converter (código %s)" % r.returncode
        shutil.move(gerado, pdf)
        return ""
    except (OSError, subprocess.TimeoutExpired) as erro:
        return "o LibreOffice não rodou (%s)" % type(erro).__name__
    finally:
        shutil.rmtree(pasta, ignore_errors=True)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    a = argparse.ArgumentParser(description="Markdown para .docx e PDF.")
    a.add_argument("fonte")
    a.add_argument("saida", nargs="?", default="")
    a.add_argument("--pdf", action="store_true")
    a.add_argument("--motor", choices=("auto", "word", "libreoffice"), default="")
    a.add_argument("--sem-capa", action="store_true")
    a.add_argument("--sem-sumario", action="store_true")
    for nome in ("autor", "cargo", "versao", "data", "classificacao"):
        a.add_argument("--" + nome, default=None)
    args = a.parse_args(argv)

    r = raiz()
    cfg = _config.carregar(r)
    if not _config.modulo_ligado(cfg, MODULO):
        print("O módulo pdf está desligado (modulos.pdf.ligado em sistema/config.json). Nada foi gerado.")
        return 0
    if not tem_python_docx():
        print("Falta a dependência python-docx, e nada foi gerado. Instale com:  %s" % INSTALAR)
        return 2
    if not os.path.isfile(args.fonte):
        print("Não achei a fonte %s." % args.fonte)
        return 2
    p = _config.modulo(cfg, MODULO)
    opcoes = {
        "fonte": p.get("fonte") or "Calibri",
        "capa": bool(p.get("capa", True)) and not args.sem_capa,
        "sumario": bool(p.get("sumario", True)) and not args.sem_sumario,
        "autor": args.autor if args.autor is not None else (p.get("autor") or ""),
        "cargo": args.cargo if args.cargo is not None else (p.get("cargo") or ""),
        "classificacao": args.classificacao if args.classificacao is not None else (p.get("classificacao") or ""),
        "versao": args.versao or "1",
        "data": args.data or datetime.now().strftime("%d-%m-%Y"),
    }
    base = os.path.splitext(os.path.abspath(args.fonte))[0]
    docx = os.path.abspath(args.saida) if args.saida else base + ".docx"
    if args.pdf:
        docx_final = docx
        docx = os.path.join(tempfile.mkdtemp(prefix="docx-"), os.path.basename(docx_final))
    converter(args.fonte, docx, opcoes)
    if not args.pdf:
        print("Gerado %s." % docx)
        return 0

    pdf = os.path.splitext(docx_final)[0] + ".pdf"
    motor = args.motor or str(p.get("motor") or "auto")
    tentativas = ["word", "libreoffice"] if motor == "auto" else [motor]
    motivos = []
    for m in tentativas:
        motivo = pelo_word(docx, pdf) if m == "word" else pelo_libreoffice(docx, pdf, p.get("libreoffice") or "")
        if not motivo:
            shutil.rmtree(os.path.dirname(docx), ignore_errors=True)
            print("Gerado %s, exportado pelo %s." % (pdf, "Word" if m == "word" else "LibreOffice"))
            return 0
        motivos.append(motivo)
    shutil.move(docx, docx_final)
    shutil.rmtree(os.path.dirname(docx), ignore_errors=True)
    print("O PDF não saiu: %s. O .docx ficou pronto em %s, e abre em qualquer editor que exporte PDF. "
          "Para o PDF sair direto, instale o Word (Windows) ou o LibreOffice (qualquer sistema), ou "
          "aponte modulos.pdf.libreoffice para o soffice." % ("; ".join(motivos), docx_final))
    return 3


if __name__ == "__main__":
    sys.exit(main())
