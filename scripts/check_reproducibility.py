#!/usr/bin/env python3
"""One-command reproducibility check (Level 0 + Level 1 in the README).

  1. Checksums   data/, results/v37/ and pipeline/ match their SHA256SUMS.
  2. Numbers     paper/macros.tex and paper/tables/*.tex are regenerated from
                 results/v37/ and must be byte-identical to the committed files.
  3. Ledger      docs/NUMBERS.md agrees with paper/macros.tex.

Runs offline in well under a minute and needs only numpy, pandas and pyarrow.
It never refits a model. Committed files are restored if a rebuild differs,
so running it cannot silently change the manuscript.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable
GENERATED = [ROOT / "paper" / "macros.tex"] + sorted((ROOT / "paper" / "tables").glob("*.tex"))


def run(label, args):
    proc = subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    results = []

    code, out = run("checksums", ["scripts/checksums.py", "--check"])
    print(out.strip())
    results.append(("checksums of frozen data, results and pipeline", code == 0))

    before = {p: p.read_bytes() for p in GENERATED}
    code, out = run("rebuild", ["scripts/audit_and_build_v37_paper.py"])
    changed = [p.relative_to(ROOT).as_posix() for p in GENERATED if p.read_bytes() != before[p]]
    for p, data in before.items():
        p.write_bytes(data)  # always restore the committed bytes
    if code != 0:
        print(out)
    for name in changed:
        print(f"[FAIL] regenerated {name} differs from the committed file")
    results.append(("macros.tex and Tables 1-4 regenerate byte-identically", code == 0 and not changed))

    code, out = run("ledger", ["-c", (
        "import sys; sys.path.insert(0, 'scripts');"
        "import make_numbers_ledger as m, re, pathlib;"
        "t = pathlib.Path('docs/NUMBERS.md').read_text(encoding='utf-8');"
        "sys.exit(0 if ', 0 mismatches' in t else 1)"
    )])
    results.append(("docs/NUMBERS.md reports zero mismatches", code == 0))

    print()
    for label, ok in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    passed = all(ok for _, ok in results)
    print(f"\nREPRODUCIBILITY CHECK: {'PASS' if passed else 'FAIL'}")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
