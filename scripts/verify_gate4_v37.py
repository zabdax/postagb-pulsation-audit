#!/usr/bin/env python3
"""Deterministic Gate 4 verification for the locked v3.7 manuscript build."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import fitz
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
BASE = ROOT / "results" / "v37"
SCRIPTS = ROOT / "scripts"
LOG = PAPER / "main.log"


def report(n, label, ok, detail):
    print(f"[{'PASS' if ok else 'FAIL'}] Gate {n}: {label} - {detail}")
    return ok


def abstract_words():
    text = (PAPER / "main.tex").read_text(encoding="utf-8")
    body = text.split(r"\begin{abstract}", 1)[1].split(r"\end{abstract}", 1)[0]
    body = re.sub(r"\\[A-Za-z]+(?:\s*\{[^{}]*\})?", " ", body)
    body = re.sub(r"[^A-Za-z0-9.+-]+", " ", body)
    return len(body.split())


def citation_keys():
    text = (PAPER / "main.tex").read_text(encoding="utf-8")
    cited = set()
    for match in re.finditer(r"\\cite[A-Za-z]*\{([^}]*)\}", text):
        cited.update(k.strip() for k in match.group(1).split(",") if k.strip())
    bib = (PAPER / "references.bib").read_text(encoding="utf-8")
    defined = set(
        m.group(1).strip()
        for m in re.finditer(r"(?m)^@\w+\{([^,]+),", bib)
    )
    return cited, defined


def table_check():
    specs = {
        "tab1_sample": "llrrrrrrrrll",
        "tab2_ladder": "lrrrrcrcrl",
        "tab3_drift_ep": "lrrrrrrrrrr",
        "tab4_tess": "lrrrrlrrrrcc",
    }
    details = []
    ok = True
    for name, spec in specs.items():
        text = (PAPER / "tables" / f"{name}.tex").read_text(encoding="utf-8")
        first = text.splitlines()[0]
        found = first.split("{", 2)[2].split("}", 1)[0]
        body = text.split(r"\startdata", 1)[1].split(r"\enddata", 1)[0]
        rows = [
            line for line in body.splitlines()
            if line.strip() and not line.strip().startswith(r"\hline")
        ]
        counts = [len(line.split(" & ")) for line in rows]
        current = found == spec and len(spec) == counts[0] and all(
            count == len(spec) for count in counts
        )
        details.append(f"{name}:{len(spec)}/{counts[0]}/{sorted(set(counts))}")
        ok &= current
    return ok, "; ".join(details)


def numeric_parity():
    """Check the generated macros and table ESS values against locked CSV data."""
    sys.path.insert(0, str(SCRIPTS))
    import audit_and_build_v37_paper as builder

    data = builder.load()
    expected = builder.compute_macros(data)
    macro_text = (PAPER / "macros.tex").read_text(encoding="utf-8")
    actual = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", macro_text))
    macro_ok = all(actual.get(k) == str(v) for k, v in expected.items())

    cool = data["cool"]
    table_text = (PAPER / "tables" / "tab2_ladder.tex").read_text(encoding="utf-8")
    ess_values = [
        int(value)
        for value in re.findall(
            r"\s&\s(\d{3,4})\s&\s(?:Oscillatory|Red-noise|Aperiodic|Damped)",
            table_text,
        )
    ]
    expected_ess = sorted(int(round(v)) for v in cool["min_ess"])
    table_ok = sorted(ess_values) == expected_ess
    return macro_ok and table_ok, (
        f"macros={'exact' if macro_ok else 'drift'}; "
        f"tab2 ESS={'exact' if table_ok else 'drift'}"
    )


def build_log_check():
    text = LOG.read_text(encoding="utf-8", errors="replace")
    bad_patterns = {
        "LaTeX errors": r"(?m)^!|LaTeX Error|Emergency stop",
        "undefined macros": r"Undefined control sequence",
        "undefined citations": r"undefined citation|Citation .* undefined",
        "undefined references": r"undefined references|Reference .* undefined",
        "multiply defined": r"multiply defined",
        "severe overfull boxes": r"Overfull \\hbox \((\d+(?:\.\d+)?)pt\)",
    }
    failures = []
    for label, pattern in bad_patterns.items():
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if label == "severe overfull boxes":
            severe = [float(v) for v in matches if float(v) > 10.0]
            if severe:
                failures.append(f"{label}={severe}")
        elif matches:
            failures.append(f"{label}={len(matches)}")
    return not failures, "none" if not failures else ", ".join(failures)


def render_check():
    out = PAPER / "rendered_gate4"
    out.mkdir(exist_ok=True)
    files = [PAPER / "main.pdf"] + sorted((PAPER / "figures").glob("fig*.pdf"))
    expected_figs = {f"fig{i}_{suffix}.pdf" for i, suffix in [
        (1, "hrd_stratified"), (2, "case_study_3star"),
        (3, "injection_calibration"), (4, "sigma_Q_coherence"),
        (5, "comparator_ladder"), (6, "drift_and_tess"),
    ]}
    present_figs = {p.name for p in (PAPER / "figures").glob("fig*.pdf")}
    if expected_figs != present_figs or not (PAPER / "main.pdf").exists():
        return False, "missing main.pdf or one of six figure PDFs"
    extracted = {}
    pages = 0
    for source in files:
        doc = fitz.open(source)
        pages += len(doc)
        text = "\n".join(page.get_text() for page in doc)
        extracted[source.name] = text
        stem = source.stem
        for index, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            pix.save(out / f"{stem}_p{index:02d}.png")
        doc.close()
    figure_text = "\n".join(extracted[p.name] for p in files[1:])
    clean_text = not re.search(r"\\%|\\textit\{", figure_text)
    fig2_text = extracted.get("fig2_case_study_3star.pdf", "")
    clip_in_figure = "clip" in fig2_text.lower()
    main_tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    clip_in_caption = "clip" in main_tex.lower()
    gate7_ok = clean_text and not clip_in_figure and clip_in_caption
    return gate7_ok, (
        f"rendered {pages} pages; figure text clean={clean_text}; "
        f"fig2 clip note in caption={clip_in_caption}; figure clip absent={not clip_in_figure}"
    )


def main():
    results = []
    words = abstract_words()
    results.append(report(1, "abstract word count", words <= 250, f"{words} words"))

    cited, defined = citation_keys()
    log_ok, log_detail = build_log_check()
    bib_ok = cited == defined and (PAPER / "main.bbl").exists() and "??" not in (
        PAPER / "main.bbl"
    ).read_text(encoding="utf-8", errors="replace")
    results.append(report(
        2, "macros and bibliography", log_ok and bib_ok,
        f"bib keys cited={len(cited)} defined={len(defined)}; {log_detail}; "
        f"bbl={'present' if (PAPER / 'main.bbl').exists() else 'missing'}",
    ))

    table_ok, table_detail = table_check()
    results.append(report(3, "table column counts", table_ok, table_detail))

    parity_ok, parity_detail = numeric_parity()
    results.append(report(4, "locked-data numeric parity", parity_ok, parity_detail))

    prose = (PAPER / "main.tex").read_text(encoding="utf-8")
    banned = re.compile(
        r"delve|testament|groundbreaking|revolutionary|tapestry|pivotal|"
        r"beacon|seamless|game-changer|remarkably|profoundly|meticulously|"
        r"paramount|unveil|shed light|comprehensive framework|landscape|\brobust\b",
        re.IGNORECASE,
    )
    prose_without_keywords = "\n".join(
        line for line in prose.splitlines() if not line.lstrip().startswith(r"\keywords")
    )
    prose_ok = not banned.search(prose_without_keywords) and "---" not in prose_without_keywords
    results.append(report(5, "prose hygiene", prose_ok, "no banned filler or prose ---"))
    results.append(report(6, "LaTeX build log", log_ok, log_detail))

    render_ok, render_detail = render_check()
    results.append(report(7, "PDF rendering and figure text", render_ok, render_detail))
    results.append(report(8, "main.bbl", (PAPER / "main.bbl").exists(), str(PAPER / "main.bbl")))
    results.append(report(9, "AASTeX venue block", (
        r"\documentclass[twocolumn]{aastex701}" in prose
        and r"\submitjournal{AJ}" in prose
        and r"\bibliographystyle{aasjournalv7}" in prose
    ), "class, AJ submission, and aasjournalv7 present"))
    results.append(report(10, "compiled manuscript", (PAPER / "main.pdf").exists(),
                          f"{len(fitz.open(PAPER / 'main.pdf')) if (PAPER / 'main.pdf').exists() else 0} pages"))
    passed = all(results)
    print(f"\nSUMMARY: {'PASS' if passed else 'FAIL'} ({sum(results)}/10 gates)")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
