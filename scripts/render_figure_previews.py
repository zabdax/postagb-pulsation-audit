#!/usr/bin/env python3
"""Render the six manuscript figures (paper/figures/*.pdf) to PNG previews in
docs/figures/ for the README. The PDFs remain the figures of record."""
from pathlib import Path

import fitz  # pymupdf

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "paper" / "figures"
OUT = ROOT / "docs" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

for pdf in sorted(SRC.glob("fig*.pdf")):
    page = fitz.open(pdf)[0]
    scale = 1400 / page.rect.width  # ~1400 px wide, crisp on GitHub
    page.get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(OUT / f"{pdf.stem}.png")
    print(f"wrote docs/figures/{pdf.stem}.png")
