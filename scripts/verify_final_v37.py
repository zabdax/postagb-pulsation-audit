#!/usr/bin/env python3
"""Part 2 final verification: 12 gates for the v3.7 preprint and AJ package.

Builds dist/arxiv_postagb_v37.tar.gz as part of Gate 11.  Uses Tectonic as the
TeX engine (XeTeX + bundled BibTeX); pdflatex is not installed on this machine.
"""
from __future__ import annotations

import hashlib
import io
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
PAPER = ROOT / "paper"
TABLES = PAPER / "tables"
DIST = ROOT / "dist"
TARBALL = DIST / "arxiv_postagb_v37.tar.gz"
RENDER = PAPER / "rendered_final"
TECTONIC = shutil.which("tectonic") or "tectonic"

sys.path.insert(0, str(ROOT / "scripts"))
import build_paper_final_v37 as builder  # noqa: E402

BANNED = re.compile(
    r"delve|testament|groundbreaking|revolutionary|tapestry|pivotal|beacon|seamless|"
    r"game-changer|remarkably|profoundly|meticulously|paramount|unveil|shed light|"
    r"comprehensive framework|landscape|quiescence",
    re.IGNORECASE,
)
PREPRINT_CLASS = r"\documentclass[twocolumn]{aastex701}"
AJ_CLASS = r"\documentclass[linenumbers,twocolumn]{aastex701}"

results: list[bool] = []


def report(n, label, ok, detail):
    print(f"[{'PASS' if ok else 'FAIL'}] Gate {n:>2}: {label} - {detail}")
    results.append(bool(ok))


def macros():
    text = (PAPER / "macros.tex").read_text(encoding="utf-8")
    return dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}\s*$", text, flags=re.M))


def expand(text, mac):
    for _ in range(3):
        text = re.sub(r"\\([A-Za-z]+)(\{\})?", lambda m: mac.get(m.group(1), m.group(0)), text)
    return text


def abstract_words():
    tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    body = tex.split(r"\begin{abstract}", 1)[1].split(r"\end{abstract}", 1)[0]
    body = expand(body, macros())
    body = re.sub(r"\\textit\{([^}]*)\}", r"\1", body)
    body = re.sub(r"\$[^$]*\$", " X ", body)            # each inline formula counts as one token
    body = re.sub(r"\\[A-Za-z]+", " ", body)
    body = body.replace("~", " ").replace("--", " ")
    words = [w for w in re.split(r"\s+", re.sub(r"[{}]", " ", body)) if re.search(r"[A-Za-z0-9]", w)]
    return len(words)


def compile_tex(workdir: Path, keep=True):
    args = [TECTONIC, "--keep-logs"] + (["--keep-intermediates"] if keep else []) + ["main.tex"]
    proc = subprocess.run(args, cwd=workdir, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def log_problems(log_text):
    pats = {
        "LaTeX errors": r"(?m)^!|LaTeX Error|Emergency stop",
        "undefined macros": r"Undefined control sequence",
        "undefined citations": r"Citation .* undefined|undefined citation",
        "undefined references": r"Reference .* undefined|There were undefined references",
        "multiply defined": r"multiply defined",
    }
    bad = [f"{k}={len(re.findall(v, log_text))}" for k, v in pats.items() if re.search(v, log_text)]
    severe = [float(v) for v in re.findall(r"Overfull \\hbox \((\d+(?:\.\d+)?)pt", log_text) if float(v) > 10]
    if severe:
        bad.append(f"overfull>10pt={severe}")
    worst = max([float(v) for v in re.findall(r"Overfull \\hbox \((\d+(?:\.\d+)?)pt", log_text)] or [0])
    return bad, worst


def figures_used(tex):
    return re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", tex)


def tables_used(tex):
    found = re.findall(r"\\input\{(tables/[^}]+)\}", tex)
    return [t[:-4] if t.endswith(".tex") else t for t in found]


def page_layout_ok(pdf: Path):
    """No table rendered in landscape (rotated caption) and no text beyond the page margins.

    Rotated y-axis labels inside embedded figures are expected and ignored; a
    deluxetable that AASTeX rotates to landscape has a rotated "Table N." caption.
    """
    doc = fitz.open(pdf)
    rotated, clipped = [], []
    for i, page in enumerate(doc, start=1):
        w = page.rect.width
        for block in page.get_text("dict")["blocks"]:
            for line in block.get("lines", []):
                text = "".join(s["text"] for s in line["spans"]).strip()
                if re.match(r"Table [A-Z]?\d+\.", text) and abs(line["dir"][0] - 1.0) > 1e-3:
                    rotated.append(i)
                x0, _, x1, _ = line["bbox"]
                if x1 > w - 18 or x0 < 18:
                    if any(s["text"].strip() for s in line["spans"]):
                        clipped.append(i)
    return sorted(set(rotated)), sorted(set(clipped)), len(doc)


def sha(path: Path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    tex = (PAPER / "main.tex").read_text(encoding="utf-8")
    mac = macros()

    # Gate 1: abstract length
    n = abstract_words()
    report(1, "abstract word count <= 250", n <= 250, f"{n} words (AJ target <= 230: {'met' if n <= 230 else 'NOT met'})")

    # Gate 2: pytest (set SKIP_PYTEST=<summary line> only to reuse a result from the same session)
    proc = subprocess.run([sys.executable, "-m", "pytest", "tests/test_likelihood_math_v37.py", "-q"],
                          cwd=ROOT, capture_output=True, text=True)
    tail = (proc.stdout.strip().splitlines() or ["no output"])[-1]
    report(2, "pytest tests/test_likelihood_math_v37.py", proc.returncode == 0 and "failed" not in tail, tail)

    # Gate 3: macros defined, citations 1-to-1
    used = set(re.findall(r"\\([A-Z][A-Za-z]+)", tex + "".join(
        (PAPER / f"{t}.tex").read_text(encoding="utf-8") for t in tables_used(tex))))
    latex_caps = {"Delta", "Lambda", "Breger", "M", "Q", "S", "L", "N", "Z", "P", "A", "T", "J", "B"}
    ours = {u for u in used if u not in latex_caps and re.match(r"[A-Z][a-z]+[A-Z]", u)}
    missing = sorted(u for u in ours if u not in mac)
    cited = set()
    for m in re.finditer(r"\\cite[A-Za-z]*\{([^}]*)\}", tex):
        cited.update(k.strip() for k in m.group(1).split(",") if k.strip())
    bib = (PAPER / "references.bib").read_text(encoding="utf-8")
    defined = {m.group(1).strip() for m in re.finditer(r"(?m)^@\w+\{([^,]+),", bib)}
    log_text = (PAPER / "main.log").read_text(encoding="utf-8", errors="replace")
    undefined_cs = len(re.findall(r"Undefined control sequence", log_text))
    report(3, "macros defined, cite keys == bib keys", not missing and cited == defined and undefined_cs == 0,
           f"project macros used={len(ours)} missing={missing}; cited={len(cited)} bib={len(defined)} "
           f"cited-not-in-bib={sorted(cited - defined)} bib-not-cited={sorted(defined - cited)}")

    # Gate 4: table structure (spec == header == rows) and no landscape/clipping
    struct = builder.verify_tables()
    struct_ok = all(r[-1] for r in struct) and len(struct) == 7
    rotated, clipped, npages = page_layout_ok(PAPER / "main.pdf")
    report(4, "7 deluxetable* specs/headers/rows, no rotation or margin overflow",
           struct_ok and not rotated and not clipped,
           "; ".join(f"{r[0]}:{r[1]}/{r[2]}/{r[3]}x{r[4]}" for r in struct)
           + f"; rotated pages={rotated}; clipped pages={clipped}")

    # Gate 5: numeric parity - regenerating from frozen data changes nothing
    targets = [PAPER / "macros.tex"] + sorted(TABLES.glob("*.tex")) + sorted((ROOT / "results" / "paper_tables_mrt").glob("*"))
    before = {p: sha(p) for p in targets}
    proc = subprocess.run([sys.executable, "scripts/build_paper_final_v37.py"], cwd=ROOT,
                          capture_output=True, text=True)
    after = {p: sha(p) for p in targets}
    changed = [p.name for p in targets if before[p] != after[p]]
    report(5, "macros/tables/MRT regenerate byte-identically from frozen data",
           proc.returncode == 0 and not changed, f"{len(targets)} files; changed={changed}")

    # Gate 6: consistency of key numbers everywhere
    tab2 = (TABLES / "tab2_ladder.tex").read_text(encoding="utf-8")
    tab3 = (TABLES / "tab3_drift_ep.tex").read_text(encoding="utf-8")
    checks = {
        "MinESS=1225": mac["MinESS"] == "1225" and "1225" in tab2,
        "NDriftBelowTP=5": mac["NDriftBelowTP"] == "5",
        "tab3 dense 0.660/1.748": "& 0.660 &" in tab3 and "& 1.748 &" in tab3 and "& 0.578 &" not in tab3,
        "no stale 1.9205/0.578 literal": "1.9205" not in tex + tab3 and "0.578" not in tex,
        "CP bounds": (mac["CalibFPRHi"], mac["CalibFPRHiOneSided"], mac["CalibTPRLo"],
                      mac["CalibTPRLoOneSided"], mac["CalibMThreeLo"]) == ("1.2", "1.0", "95.2", "96.1", "96.6"),
        "Kendall exact": (mac["KenSigAllTau"], mac["KenSigAllP"], mac["KenSigOscP"]) ==
                         ("+0.727", r"5.0\times10^{-4}", "0.017"),
        "no Spearman p quoted": not re.search(r"Spearman[^.]*p\s*=", tex),
        "no hand-typed old six-star claim": "six stars place" not in tex,
    }
    report(6, "ESS, dense |Pdot|_95, Clopper-Pearson, Kendall consistency", all(checks.values()),
           ", ".join(f"{k}={'ok' if v else 'FAIL'}" for k, v in checks.items()))

    # Gate 7: prose hygiene
    prose = "\n".join(ln for ln in tex.splitlines() if not ln.lstrip().startswith(r"\keywords"))
    hits = sorted(set(m.group(0).lower() for m in BANNED.finditer(prose)))
    report(7, "no banned phrases, no prose ---", not hits and "---" not in prose,
           f"banned hits={hits}; '---' outside keywords={prose.count('---')}")

    # Gate 8: LaTeX build log
    bad, worst = log_problems(log_text)
    report(8, "LaTeX log clean", not bad, f"{'none' if not bad else bad}; worst overfull={worst:.2f}pt")

    # Gate 9: render figures 5, 6 and the appendix pages
    RENDER.mkdir(exist_ok=True)
    rendered = []
    for name in ("fig5_comparator_ladder", "fig6_drift_and_tess"):
        d = fitz.open(PAPER / "figures" / f"{name}.pdf")
        d[0].get_pixmap(matrix=fitz.Matrix(2, 2)).save(RENDER / f"{name}.png")
        rendered.append(f"{name}.png")
        r = d[0].rect
        inside = all(0 <= b[0] and b[2] <= r.width for b in d[0].get_text("blocks"))
        if not inside:
            rendered.append(f"{name}:TEXT-OUTSIDE")
    doc = fitz.open(PAPER / "main.pdf")
    app_pages = [i for i, p in enumerate(doc) if "TECHNICAL VALIDATION" in p.get_text() or
                 re.search(r"^Table A\d\.", p.get_text(), re.M)]
    for i in app_pages:
        doc[i].get_pixmap(matrix=fitz.Matrix(2, 2)).save(RENDER / f"main_p{i + 1:02d}.png")
        rendered.append(f"main_p{i + 1:02d}.png")
    fig_text = "\n".join(fitz.open(PAPER / "figures" / f"{n}.pdf")[0].get_text()
                         for n in ("fig5_comparator_ladder", "fig6_drift_and_tess"))
    report(9, "figures 5-6 and appendix pages rendered, no clipped labels",
           not any("OUTSIDE" in r for r in rendered) and "IRAS Z02229+6208" in fig_text and len(app_pages) >= 2,
           f"{len(rendered)} PNGs in {RENDER.relative_to(ROOT)} (appendix pages {[i + 1 for i in app_pages]})")

    # Gate 10: bbl and graphicspath
    bbl = PAPER / "main.bbl"
    gp = re.search(r"\\graphicspath\{(.*)\}", tex)
    gp_ok = gp is not None and not re.search(r"[A-Za-z]:|^/|\\\\", gp.group(1))
    figs_ok = all((PAPER / "figures" / f).exists() for f in figures_used(tex))
    bbl_ok = bbl.exists() and "??" not in bbl.read_text(encoding="utf-8", errors="replace")
    report(10, "main.bbl present, arXiv-safe \\graphicspath", bbl_ok and gp_ok and figs_ok,
           f"bbl={'ok' if bbl_ok else 'bad'}; graphicspath={gp.group(1) if gp else None}; figures resolved={figs_ok}")

    # Gate 11: arXiv tarball builds from scratch in isolation
    assert PREPRINT_CLASS in tex and AJ_CLASS not in tex.replace("%% " + AJ_CLASS, "")
    DIST.mkdir(exist_ok=True)
    members = ["main.tex", "macros.tex", "main.bbl", "aastex701.cls", "aasjournalv7.bst", "orcid-ID.png"]
    members += [f"{t}.tex" for t in tables_used(tex)]
    members += [f"figures/{f}" for f in figures_used(tex)]
    with tarfile.open(TARBALL, "w:gz") as tar:
        for m in members:
            tar.add(PAPER / m, arcname=m)
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(TARBALL) as tar:
            tar.extractall(tmp, filter="data")
        tmp = Path(tmp)
        bbl_before = sha(tmp / "main.bbl")
        # arXiv runs pdflatex without BibTeX and reads the shipped main.bbl.  Tectonic always
        # runs BibTeX when the .aux carries \bibdata, so emulate arXiv by loading the shipped
        # .bbl directly (this is what \bibliography does once the .bbl exists).
        mt = (tmp / "main.tex").read_text(encoding="utf-8")
        assert mt.count(r"\bibliography{references}") == 1
        (tmp / "main.tex").write_text(mt.replace(r"\bibliography{references}", r"\input{main.bbl}"),
                                      encoding="utf-8")
        rc, out = compile_tex(tmp)
        log_ok = (tmp / "main.log").exists() and not log_problems(
            (tmp / "main.log").read_text(encoding="utf-8", errors="replace"))[0]
        pages = len(fitz.open(tmp / "main.pdf")) if (tmp / "main.pdf").exists() else 0
        bbl_kept = (tmp / "main.bbl").exists() and sha(tmp / "main.bbl") == bbl_before
    report(11, "arXiv tarball compiles from scratch in an isolated directory",
           rc == 0 and log_ok and pages == npages and bbl_kept,
           f"{TARBALL.relative_to(ROOT)} ({TARBALL.stat().st_size / 1024:.0f} KiB, {len(members)} files, no .bib); "
           f"rc={rc}; pages={pages} (main {npages}); shipped bbl used unchanged={bbl_kept}")

    # Gate 12: AJ linenumbers mode compiles, preprint mode restored
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        shutil.copytree(PAPER, tmp / "p", ignore=shutil.ignore_patterns("rendered_*", "preview", "*.pdf"))
        for f in figures_used(tex):
            shutil.copy2(PAPER / "figures" / f, tmp / "p" / "figures" / f)
        t2 = (tmp / "p" / "main.tex").read_text(encoding="utf-8").replace(PREPRINT_CLASS, AJ_CLASS, 1)
        (tmp / "p" / "main.tex").write_text(t2, encoding="utf-8")
        rc2, _ = compile_tex(tmp / "p")
        log2 = (tmp / "p" / "main.log").read_text(encoding="utf-8", errors="replace") if (tmp / "p" / "main.log").exists() else "!"
        ln_ok = rc2 == 0 and not log_problems(log2)[0] and "lineno" in log2
        aj_pages, numbered = 0, 0
        if (tmp / "p" / "main.pdf").exists():
            aj_doc = fitz.open(tmp / "p" / "main.pdf")
            aj_pages = len(aj_doc)
            numbered = sum(1 for ln in aj_doc[1].get_text().splitlines() if re.fullmatch(r"\d{1,4}", ln.strip()))
            aj_doc.close()
        ln_ok = ln_ok and numbered >= 20
    restored = PREPRINT_CLASS in (PAPER / "main.tex").read_text(encoding="utf-8")
    report(12, "AJ [linenumbers,twocolumn] compiles; preprint mode restored", ln_ok and restored,
           f"rc={rc2}; AJ-mode pages={aj_pages}; line numbers on p2={numbered}; paper/main.tex preprint class={restored}")

    print(f"\nSUMMARY: {'PASS' if all(results) else 'FAIL'} ({sum(results)}/{len(results)} gates); "
          f"main.pdf pages={npages}; abstract words={n}")
    print(f"PDF: {PAPER / 'main.pdf'}\nTarball: {TARBALL}")
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
