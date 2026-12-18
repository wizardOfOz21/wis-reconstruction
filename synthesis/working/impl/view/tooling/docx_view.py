"""Editable coursework view. Pandoc converts LaTeX math to Office Math."""
import hashlib
import io
from pathlib import Path
import re
import tempfile

import pymupdf
import pypandoc
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

VIEW = Path(__file__).resolve().parents[1]
MODEL = VIEW.parent / "model"
SRC = MODEL / "coursework"
TARGET = VIEW / "build/coursework.docx"
STAMP = TARGET.parent / "_cache/coursework.docx.sha256"


def prepare():
    names = re.findall(r"\\input\{(sections/[^}]+)\}", (SRC/"full.tex").read_text())
    text = "\n\n".join((SRC/(name+".tex")).read_text() for name in names)
    text = re.sub(r"\\input\{figures/pavilions\}", "", text)
    text = re.sub(r"\\pavilions\{.*?\}|\\begin\{tikzpicture\}.*?\\end\{tikzpicture\}",
                  "FIGUREHERE", text, flags=re.S)
    text = re.sub(r"\\weightedpath\{[^}]+\}\{(.+)\}",
                  r"FIGUREHERE\n\n\\figurecaption{\1}", text)
    figures = iter(range(1, 100))
    text = re.sub(r"\\figurecaption\{(.+)\}",
                  lambda m: f"\n\nРисунок {next(figures)}. {m[1]}\n\n", text)
    labels = {}
    def equation(m):
        number = len(labels) + 1
        labels[m[1]] = number
        if m[1] == "eq:optimization":
            return "\n\nWIDESCHEME\n\n"
        return r"\[" + m[2] + rf"\qquad ({number})\]"
    text = re.sub(r"\\begin\{equation\}\s*\\label\{([^}]+)\}(.*?)\\end\{equation\}",
                  equation, text, flags=re.S)
    text = re.sub(r"\\eqref\{([^}]+)\}", lambda m: f"({labels[m[1]]})", text)
    def example(m):
        linebreak = "\\\\\n"
        return ("\n\nВходной файл\n\n"+m[1].replace(",", linebreak)+"\n\nРезультат\n\n"
                +m[2]+linebreak+m[3]+"\n\n")
    text = re.sub(r"\\ioexample\{([^}]+)\}\{(.+)\}\{(.+)\}", example, text)
    text = text.replace(r"\problemstree", "\n\nTREEHERE\n\n")
    keys = re.findall(r"\\bibitem\{([^}]+)\}", text)
    numbers = {key: i for i, key in enumerate(keys, 1)}
    text = re.sub(r"\\renewcommand\{\\refname\}.*?\\begin\{thebibliography\}\{\d+\}",
                  r"\\partheading{Список литературы}", text, flags=re.S)
    text = re.sub(r"\\bibitem\{([^}]+)\}\s*", lambda m: f"\n\n{numbers[m[1]]}. ", text)
    def citation(m):
        note = f", {m[1]}" if m[1] else ""
        return f"[{numbers[m[2]]}{note}]"
    text = re.sub(r"\\cite(?:\[([^\]]*)\])?\{([^}]+)\}", citation, text)
    text = text.replace(r"\end{thebibliography}", "")
    text = text.replace(r"\protect\newline", "").replace(r"\clearpage", "\n\nPAGEBREAKHERE\n\n")
    text = text.replace(r"\partheading", r"\section*")
    text = re.sub(r"\\verbatiminput\{([^}]+)\}", lambda m: "\n\n\\begin{verbatim}\n"
                  +(MODEL/"code/src"/m[1]).read_text()+"\n\\end{verbatim}\n", text)
    for cmd in ("begingroup","endgroup","begin{center}","end{center}","smallskip","medskip"):
        text = text.replace("\\"+cmd, "\n")
    text = text.replace(r"\par", "\n\n").replace(r"r@{\quad}p{13cm}", "rl")
    text = text.replace(r"\\[4pt]", r"\\")
    # Preserve nesting in pseudocode across Pandoc line breaks.
    text = re.sub(r"\\hspace\*\{(\d+)em\}", lambda m: "~" * (4 * int(m[1])), text)
    counts = [0,0]
    def heading(m):
        level = int(bool(m[1]))
        counts[level] += 1
        if not level:
            counts[1] = 0
        return m[0] + ".".join(map(str, counts[:level+1])) + ". "
    return re.sub(r"\\(sub)?section\{", heading, text)


def artwork(pdf):
    figures = []
    for page in pdf:
        captions = [b for b in page.get_text("blocks") if re.match(r"Рисунок \d+\.", b[4])]
        if not captions:
            continue
        shapes = page.cluster_drawings()
        for block in captions:
            if "Задачи о взвешенном независимом множестве" in block[4]:
                continue
            box = max((b for b in shapes if b.width>100 and 0 < block[1]-b.y1 < 50),
                      key=lambda b:b.y1)
            figures.append((page, box + (-5,-3,5,block[1]-box.y1-2)))
    return iter(figures)


def insert_image(p, page, box):
    pix = page.get_pixmap(clip=box, dpi=270)
    p.clear().add_run().add_picture(io.BytesIO(pix.tobytes("png")), width=Pt(min(448, box.width)))
    p.paragraph_format.keep_with_next = True


def front(doc, pdf):
    anchor = doc.paragraphs[0]
    for page in (pdf[0], pdf[1]):
        last = 56
        lines = {}
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                for span in line["spans"]:
                    lines.setdefault(round(span["origin"][1]), []).append(span)
        for i,(y,spans) in enumerate(sorted(lines.items())):
            p = anchor.insert_paragraph_before(style="Normal")
            fmt = p.paragraph_format
            fmt.page_break_before = i == 0 and page.number == 1
            fmt.first_line_indent = Pt(0)
            fmt.space_before = Pt(max(0,y-last-16)*.87)
            fmt.space_after = Pt(0)
            fmt.line_spacing = Pt(15)
            last = y
            centered = len(spans)==1 and abs((spans[0]["bbox"][0]+spans[-1]["bbox"][2])/2-312)<5
            p.alignment = 1 if centered else 0
            end = 85
            for span in spans:
                gap = span["bbox"][0]-end
                if gap > 14 and not centered:
                    if p.text and (p.text.endswith(("«", "»", "(")) or "кафедрой" in p.text):
                        p.add_run("_"*max(2,int(gap/6)-1))
                    elif not p.text and gap > 30:
                        pass
                    fmt.tab_stops.add_tab_stop(Pt(span["bbox"][0]-85))
                    p.add_run("\t")
                elif gap > 3 and p.text:
                    p.add_run(" ")
                if "(подпись" in span["text"]:
                    run = p.add_run(span["text"])
                    run.underline = True
                else:
                    run = p.add_run(span["text"])
                run.bold = "Bold" in span["font"]
                run.font.size = Pt(span["size"]*.94)
                end = span["bbox"][2]
    p = anchor.insert_paragraph_before("Оглавление", style="Heading 1")
    p.paragraph_format.page_break_before = True
    p.alignment=1
    p.runs[0].bold=True
    headings = [p.text for p in doc.paragraphs if p.style.name.startswith("Heading")][1:]
    for title,(level,_,num) in zip(headings,pdf.get_toc(),strict=True):
        p = anchor.insert_paragraph_before(style="Normal")
        p.alignment = 0
        fmt = p.paragraph_format
        fmt.first_line_indent = Pt(0)
        fmt.left_indent = Cm(.55*(level-1))
        fmt.space_before = Pt(6 if level==1 else 1)
        fmt.tab_stops.add_tab_stop(Cm(15.9), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        run=p.add_run(title+"\t"+str(num))
        run.bold=level==1
        if level>1:
            run.font.size=Pt(11)
    anchor.paragraph_format.page_break_before = True
    # Start numbering with the contents, leaving the two forms unnumbered.
    from copy import deepcopy
    toc = next(p for p in doc.paragraphs if p.text=="Оглавление")
    toc.paragraph_format.page_break_before=False
    toc._p.getprevious().get_or_add_pPr().append(deepcopy(doc.sections[0]._sectPr))
    footer=doc.sections[-1].footer
    footer.is_linked_to_previous=False
    p=footer.paragraphs[0]
    p.alignment=1
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    p._p.append(field)

def format_body(doc, pdf):
    # SuperDoc drops m:oMathPara on save. Keep equations in centered Word paragraphs.
    for block in doc.element.xpath("//w:p/m:oMathPara"):
        for equation in block.findall(qn("m:oMath")):
            block.addprevious(equation)
        block.getparent().remove(block)
    for t in doc.element.xpath("//m:t"):
        if t.text == "\\":
            t.text = "∖"
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin, sec.right_margin = Cm(3), Cm(2)
    sec.top_margin, sec.bottom_margin = Cm(2), Cm(2.3)
    for name,size in [("Normal",12),("Heading 1",15),("Heading 2",14),("Verbatim Char",10)]:
        font = doc.styles[name].font
        font.name = "Courier New" if name=="Verbatim Char" else "Times New Roman"
        font.size = Pt(size)
        font.color.rgb = RGBColor.from_string("000000")
    normal = doc.styles["Normal"].paragraph_format
    normal.line_spacing = 1.0
    normal.space_after = normal.space_before = Pt(0)
    images = artwork(pdf)
    br = False
    for p in doc.paragraphs:
        if p.text=="PAGEBREAKHERE":
            br = True
            p._p.getparent().remove(p._p)
            continue
        style = p.style.name
        fmt = p.paragraph_format
        fmt.page_break_before = br
        br = False
        if style.startswith("Heading"):
            fmt.space_before,fmt.space_after = Pt(6),Pt(5)
            fmt.keep_with_next = True
            p.alignment = 1
            for r in p.runs:
                r.bold=True
            continue
        p.style="Normal"
        if style=="Source Code":
            for run in p.runs:
                run.font.name = "Courier New"
                run.font.size = Pt(9)
            fmt.line_spacing = Pt(10.4)
            continue
        if p.text=="FIGUREHERE":
            insert_image(p,*next(images))
        elif p.text=="TREEHERE":
            title = "WIS — задача принятия решения"
            caption = "Задачи о взвешенном независимом множестве"
            page, = [page for page in pdf if page.search_for(caption)]
            root = page.search_for(title)[-1]
            bottom = page.search_for(caption)[-1].y0
            box = pymupdf.Rect(root)
            for x0, y0, x1, y1, *_ in page.get_text("words"):
                if root.y0 <= (y0 + y1) / 2 < bottom:
                    box |= pymupdf.Rect(x0, y0, x1, y1)
            insert_image(p, page, box + (-2, -1, 2, 2))
            fmt.right_indent = sec.left_margin - sec.right_margin
            p.alignment = 1
            continue
        elif p.text.startswith("Рисунок ") and "Задачи о взвешенном" in p.text:
            fmt.right_indent = sec.left_margin - sec.right_margin
            p.alignment = 1
            continue
        elif p.text=="WIDESCHEME":
            page, = [page for page in pdf if page.search_for("произвольный выбор")]
            label = page.search_for("произвольный выбор")[-1]
            insert_image(p,page,pymupdf.Rect(84,label.y0-3,540,label.y0+32))
        elif re.match(r"(Рисунок|Таблица) \d+\.",p.text):
            for r in p.runs:
                r.font.size=Pt(11)
            fmt.keep_with_next=p.text.startswith("Таблица")
            fmt.space_after=Pt(4)
        elif style=="Block Text":
            fmt.left_indent = Cm(1)
            fmt.space_before=fmt.space_after=Pt(4)
            continue
        elif p.text.endswith(".ts)") or p.text in ("Входной файл","Результат"):
            for run in p.runs:
                run.bold=True
            fmt.keep_with_next=True
        elif not p.text or re.fullmatch(r"\d+(?:\n[\d,]*)+", p.text):
            fmt.space_before=fmt.space_after=Pt(3)
        else:
            p.alignment=3
            fmt.first_line_indent=Cm(1.25)
            continue
        p.alignment=1
    widths={5:[2.6,3.4,2.9,3.7,3.4],4:[4,4,4,4],2:[2.5,13.5]}
    for t in doc.tables:
        t.autofit=False
        for col,w in zip(t.columns,widths[len(t.columns)]):
            col.width=Cm(w)
            for i,cell in enumerate(col.cells):
                cell.width=Cm(w)
                for p in cell.paragraphs:
                    p.style="Normal"
                    p.alignment=0 if w>10 else 1
                    p.paragraph_format.space_before=Pt(2)
                    p.paragraph_format.space_after=Pt(2)
                    for r in p.runs:
                        r.font.size=Pt(12)
                        r.bold=i==0


def digest():
    return hashlib.sha256(TARGET.read_bytes()).hexdigest() if TARGET.exists() else None


def main():
    before=digest()
    if before and (not STAMP.exists() or STAMP.read_text().strip()!=before):
        raise SystemExit("DOCX изменён вручную. Сначала перенесите правки в LaTeX.")
    STAMP.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STAMP.parent) as tmp:
        out=Path(tmp)/TARGET.name
        pypandoc.convert_text(prepare(),"docx",format="latex",outputfile=str(out))
        doc=Document(out)
        with pymupdf.open(str(TARGET.with_suffix(".pdf"))) as pdf:
            format_body(doc,pdf)
            front(doc,pdf)
        doc.save(out)
        check=Document(out)
        print("DOCX:",len(check.element.xpath("//m:oMath")),"формул,",len(check.tables),
              "таблиц,",len(check.inline_shapes),"изображений")
        if before!=digest():
            raise SystemExit("DOCX изменился во время сборки.")
        out.replace(TARGET)
        STAMP.write_text(digest()+"\n")


if __name__=="__main__":
    main()

