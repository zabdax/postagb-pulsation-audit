# Reproducing the results

There are four levels. Each one trusts less than the one before it.

| Level | What it proves | Time | Needs |
|---|---|---|---|
| **0. Checksums** | The data, pipeline and frozen results are exactly what was published. | seconds | Python (or `sha256sum`) |
| **1. Numbers** | Every number, table and figure in the paper follows from the frozen results. | ~1 min | `numpy pandas pyarrow scipy` (+ `matplotlib` for figures) |
| **2. Manuscript** | The PDF builds cleanly and passes the 12-gate submission check. | ~5 min | Tectonic + `pymupdf` + `pytest` |
| **3. Full rerun** | The frozen results follow from the raw photometry under the stated models. | ~1.2 h on 15 runners | GitHub Actions (or ~12 h on 4 cores) |

```bash
git clone https://github.com/zabdax/postagb-pulsation-audit
cd postagb-pulsation-audit
python -m pip install -r requirements.txt
```

## Level 0: checksums

```bash
python scripts/checksums.py --check
# or, without Python:
(cd data && sha256sum -c SHA256SUMS) && (cd results/v37 && sha256sum -c SHA256SUMS) && (cd pipeline && sha256sum -c SHA256SUMS)
```

## Level 1: numbers, tables and figures

```bash
python scripts/check_reproducibility.py   # checksums + byte-identical macros/tables + ledger
python scripts/polish_figures_v37.py      # redraws paper/figures/*.pdf from results/v37/
python scripts/make_numbers_ledger.py     # rewrites docs/NUMBERS.md
```

`check_reproducibility.py` regenerates `paper/macros.tex`,
`paper/tables/tab{1..4}_*.tex`, the appendix tables `tabA{1..3}_*.tex` and the
machine-readable tables in `results/paper_tables_mrt/` from `results/v37/` and
`results/validation_v37_stress/`, and requires them to be byte-identical to the committed files. It always restores the committed bytes
afterwards. The same check runs in CI on every push
([`.github/workflows/verify.yml`](../.github/workflows/verify.yml)).

The figure script recomputes only display quantities: per-band detrended
residuals and the WWZ display maps, using a fixed seed. It never refits a
model. Expect visually identical PDFs. PDF bytes can differ between
matplotlib versions because of embedded metadata.

## Level 2: manuscript

```bash
cd paper
tectonic main.tex
cd ..
python scripts/verify_final_v37.py
```

`verify_final_v37.py` runs twelve gates:

1. abstract length (AJ limit 250 words)
2. independent likelihood tests (`pytest tests/test_likelihood_math_v37.py`)
3. every macro defined; cited keys equal BibTeX keys
4. all seven `deluxetable*` specs, headers and rows; no rotated or clipped pages
5. macros, tables and MRT files regenerate byte-identically from frozen data
6. ESS, dense-grid drift limits, Clopper-Pearson and exact Kendall consistency
7. prose hygiene
8. LaTeX log clean (worst overfull box under 10 pt)
9. figures 5-6 and appendix pages render without clipped labels
10. `main.bbl` present and an arXiv-safe `\graphicspath`
11. the arXiv tarball compiles from scratch in an isolated directory
12. the AJ `[linenumbers,twocolumn]` mode compiles, then preprint mode is restored

It writes page renders to `paper/rendered_final/` and the arXiv tarball to
`dist/arxiv_postagb_v37.tar.gz`; both are git-ignored. Tectonic is required
(the script calls it directly).

`scripts/verify_gate4_v37.py` is the earlier ten-gate check of the pre-audit
build. It is kept for the record; its Gate 4 compares against the pre-audit
macros and is expected to fail on the final manuscript.

## Level 3: full rerun

### On GitHub Actions (recommended)

1. Fork this repository.
2. Actions tab → **Run pipeline v3.7 (full rerun)** → *Run workflow*.
3. When it finishes, download `q1_postagb_deliverables.zip` and compare it
   with the frozen copy:

```bash
python scripts/compare_rerun.py path/to/extracted/q1_postagb_deliverables
```

The workflow is [`.github/workflows/run_pipeline_v37.yml`](../.github/workflows/run_pipeline_v37.yml).
It is the workflow that produced the frozen results, with the data path
changed from the zip to the versioned `data/bundle/` folder.

### Locally

```bash
python pipeline/kaggle_q1_postagb_pipeline_v37.py --stage all
# or stage by stage, as in CI:
python pipeline/kaggle_q1_postagb_pipeline_v37.py --stage prepare
python pipeline/kaggle_q1_postagb_pipeline_v37.py --stage cool --shard-idx 0 --num-shards 1
python pipeline/kaggle_q1_postagb_pipeline_v37.py --stage calib --window-idx 0 --part-idx 0   # repeat for windows 0-2, parts 0-1
python pipeline/kaggle_q1_postagb_pipeline_v37.py --stage tess
python pipeline/kaggle_q1_postagb_pipeline_v37.py --stage assemble
```

Run these from the repository root. The pipeline finds the bundle by
searching for `catalog/master_catalog.csv` below the working directory, and
writes everything to `q1_postagb_output/`, which is git-ignored.

### What to expect from a rerun

* **Cool stars and calibration**: same seeds, same prepared light curves.
  Differences come only from library versions (for example, a different
  `dynesty` release changes the sampling path). Log-evidence differences of
  a few tenths are normal nested-sampling noise. Every verdict in the paper
  uses |ΔlnZ| ≥ 5, and most margins exceed 20.
* **Prepare stage**: if VizieR, IRSA or MAST change their holdings, the
  prepared state can differ. To reproduce the frozen cool-star fits exactly,
  restore `results/v37/prepared/` into `q1_postagb_output/prepared/` before
  running `cool` and `calib`. That is what the `use_frozen_prepared`
  input of the rerun workflow does (tick it when you click *Run workflow*).
* **TESS**: see [PROVENANCE.md](PROVENANCE.md#what-is-not-frozen).
