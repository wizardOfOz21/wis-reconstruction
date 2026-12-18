"""Build an editable Pages view from the same section list as the PDF."""
from hashlib import sha256
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from pages import Document, WD_ALIGN_PARAGRAPH
from pypandoc import get_pandoc_path

VIEW = Path(__file__).resolve().parents[1]
MODEL = VIEW.parent / "model/coursework"
TARGET = VIEW / "build/coursework.pages"
STAMP = TARGET.parent / "_cache" / (TARGET.name + ".sha256")


def paragraphs():
    source = (VIEW / "src/pages/layout.tex").read_text() + (MODEL / "content.tex").read_text()
    text = subprocess.run(
        [get_pandoc_path(), "-f", "latex", "-t", "plain", "--wrap=none", "--fail-if-warnings"],
        cwd=MODEL, input=source, text=True, stdout=subprocess.PIPE, check=True,
    ).stdout
    chapter = section = figure = 0
    for line in text.splitlines():
        if not line.strip():
            continue
        if line.startswith("CHAPTER "):
            chapter += 1
            section = 0
            yield "Heading", f"{chapter}. {line[8:]}"
        elif line.startswith("SUBHEAD "):
            section += 1
            yield "Heading 2", f"{chapter}.{section}. {line[8:]}"
        elif line.startswith("PATHWEIGHTS "):
            weights = line.split(maxsplit=1)[1].split(",")
            yield "Graph", " ── ".join(f"({w})" for w in weights)
        elif line.startswith("Рисунок. "):
            figure += 1
            yield "Caption", f"Рисунок {figure}. {line[9:]}"
        else:
            line = line.replace("^(*)", "⁎").replace("_(n)", "ₙ").replace("_(i)", "ᵢ")
            yield "Body", line


def fingerprint():
    if TARGET.is_dir():
        raise SystemExit("Pages сохранён как пакет. Сначала перенесите авторские правки в модель.")
    if not TARGET.exists() or not TARGET.stat().st_size:
        return None
    return sha256(TARGET.read_bytes()).hexdigest()


def main():
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    before = fingerprint()
    if before and (not STAMP.exists() or STAMP.read_text().strip() != before):
        raise SystemExit("Pages изменён вручную. Перенесите правки в модель и переместите оригинал перед сборкой.")
    doc = Document()
    rows = list(paragraphs())
    if not rows:
        raise SystemExit("Пустая модель. Сборка отменена.")
    for style, text in rows:
        p = doc.add_paragraph(text, style="Body" if style == "Graph" else style)
        if style in ("Graph", "Caption"):
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    with TemporaryDirectory(dir=TARGET.parent) as tmp:
        output = Path(tmp) / TARGET.name
        doc.save(str(output))
        actual = [p.text for p in Document(str(output)).paragraphs if p.text]
        if actual != [text for _, text in rows]:
            raise SystemExit("После записи Pages текст изменился. Сборка отменена.")
        if fingerprint() != before:
            raise SystemExit("Pages изменился во время сборки. Файл сохранён без изменений.")
        digest = sha256(output.read_bytes()).hexdigest()
        if digest != before:
            output.replace(TARGET)
            STAMP.write_text(digest + "\n")
    print(f"{TARGET.name}: {len(rows)} абзацев")


if __name__ == "__main__":
    main()
