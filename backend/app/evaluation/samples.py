"""Rend les échantillons fictifs en PDF natifs ou numérisés."""

import argparse
import html
import json
from pathlib import Path

import pymupdf

CORPUS = Path(__file__).resolve().parents[3] / "samples" / "corpus.json"


def load_corpus():
    """Lit le jeu de référence versionné."""
    return json.loads(CORPUS.read_text(encoding="utf-8"))


def render(row, raster=False):
    """Compose une pièce dans le gabarit indiqué, avec routage RTL."""
    layouts = {
        "classic": (55, 60, 14),
        "ledger": (90, 85, 19),
        "letter": (45, 135, 15),
        "boxed": (35, 35, 16),
        "compact": (80, 45, 13),
        "reverse": (65, 110, 17),
    }
    x, y, size = layouts[row["layout"]]
    direction = "rtl" if row["language"] == "ar" else "ltr"
    lines = row["text"].splitlines()
    markup = f'<div dir="{direction}"><h1>{html.escape(lines[0])}</h1>'
    markup += "".join(f"<p>{html.escape(line)}</p>" for line in lines[1:]) + "</div>"
    css = f"body {{font-family: sans-serif; font-size:{size}pt;}} p {{margin:0 0 .8em;}} h1 {{font-size:1.35em;}}"
    with pymupdf.open() as pdf:
        pdf.set_metadata({"title": row["id"], "subject": "DocuFlow AI · Synthetic sample"})
        page = pdf.new_page(width=595, height=842)
        if row["layout"] == "boxed":
            page.draw_rect(pymupdf.Rect(20, 20, 575, 822), color=(0.1, 0.35, 0.5), width=1)
        page.insert_htmlbox(pymupdf.Rect(x, y, 595 - x, 820), markup, css=css)
        if not raster:
            return pdf.tobytes(garbage=4, deflate=True)
        image = page.get_pixmap(matrix=pymupdf.Matrix(2, 2))
        with pymupdf.open() as scan:
            scan.set_metadata({"title": row["id"], "subject": "DocuFlow AI · Synthetic sample (raster)"})
            target = scan.new_page(width=595, height=842)
            target.insert_image(target.rect, pixmap=image)
            return scan.tobytes(garbage=4, deflate=True)


def main():
    """Écrit seulement les PDF demandés dans le répertoire de sortie."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raster", action="store_true")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    for row in load_corpus():
        (args.output / (row["id"] + ".pdf")).write_bytes(render(row, args.raster))
    print(f"{len(load_corpus())} PDF synthétiques dans {args.output}")


if __name__ == "__main__":
    main()
