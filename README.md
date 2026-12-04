<div align="center">

# Stochastic Damping, Mode Identifiability, and Secular Period-Drift Limits Across Post-AGB Evolution

**Reproducibility package for the manuscript submitted to *The Astronomical Journal***

[![verify](https://github.com/zabdax/postagb-pulsation-audit/actions/workflows/verify.yml/badge.svg)](https://github.com/zabdax/postagb-pulsation-audit/actions/workflows/verify.yml)
[![pipeline](https://img.shields.io/badge/pipeline-v3.7%20frozen-1f6feb)](pipeline/)
[![compute run](https://img.shields.io/badge/compute%20run-47267449760-2ea44f)](https://github.com/zabdax/postagb-pulsation-audit-compute/actions/runs/47267449760)
[![numbers](https://img.shields.io/badge/manuscript%20numbers-87%20traced-8250df)](docs/NUMBERS.md)
[![license](https://img.shields.io/badge/license-MIT-lightgrey)](LICENSE)
[![python](https://img.shields.io/badge/python-3.11%2B-3776ab)](requirements.txt)

[Results](#headline-results) ·
[Figures](#figures) ·
[Check it in one command](#check-it-in-one-command) ·
[Pipeline](#how-the-numbers-are-made) ·
[Repository map](#repository-map) ·
[Provenance](docs/PROVENANCE.md) ·
[Cite](#citation)

</div>

---

We compare six generative models for long-baseline optical variability in
**12 cool post-AGB stars**, calibrate the comparison on the stars' own
observing windows with **558 injected synthetic light curves**, look for
secular period drift, and run a **18-star TESS census** of hot post-AGB
central stars. Every number in the paper is produced by one frozen pipeline
run, and every one of them can be traced back to a file in this repository.

> [!IMPORTANT]
> **What is authoritative.** Only pipeline **v3.7** and its frozen outputs in
> [`results/v37/`](results/v37/) feed the manuscript. Earlier pipeline
> versions are kept in [`pipeline/history/`](pipeline/history/) for
> transparency and are not used for any number. See [`REPO_STATUS.md`](REPO_STATUS.md).

## Headline results

| Question | Answer | Where |
|---|---|---|
| Can the ladder tell a stationary doublet from a damped oscillator on real windows? | Yes: **0.0 % false positives, 100.0 % true positives** at ΔlnZ<sub>crit</sub> = +5.0 over 558 injections (1,116 fits) | Fig. 1, §4 |
| Do any cool stars pulse as stationary or smoothly modulated beating? | **No, 12 / 12** reject both (ΔlnZ(M₁−M₂) from −19 to −1,776) | Table 2 |
| What are they instead? | **6** oscillatory damped (SHO) · **4** damped-border · **2** aperiodic red noise | Table 2, Fig. 5 |
| How coherent are the oscillatory ones? | σ₅₀ = 0.030–0.100 mag; Q₅₀ = 1.81–6.35 for five resolved stars, one lower limit Q > 6.1 | Fig. 4 |
| Is any secular period drift detected? | **None** clears the drift gate; **6 / 12** have 95 % upper limits below the 0.6 d yr⁻¹ thermal-pulse regime (tightest 0.039 d yr⁻¹) | Table 3, Fig. 6 |
| Do hot central stars keep coherent pulsations in TESS? | **17 / 18** null; 5 with 99.9 % limits below 10 mmag; BD+13 2491 is an unverified QLP candidate (P = 2.628 d, 1.73 mmag) | Table 4, Fig. 6 |
| Are the verdicts robust? | **0 flips** across 53 preprocessing variants; no fit hit the call limit; minimum ESS 1,225 | §5 |

<details>
<summary><b>Per-star verdicts (Table 2, abridged)</b></summary>

ΔlnZ values are log-evidence differences; positive favours the first model.
Q₅₀ is the median damping quality factor with its 95 % interval;
Q<sub>res</sub> is the window's resolution limit.

| Star | ΔlnZ(M₁−M₂) | ΔlnZ(M₂−M₄) | Q₅₀ [95 % CI] | Q<sub>res</sub> | σ₅₀ (mag) | Class |
|---|---:|---:|---|---:|---:|---|
| IRAS 22223+4327 | −895.7 | +38.9 | 3.58 [2.35, 5.25] | 6.63 | 0.048 | Oscillatory SHO |
| IRAS 04296+3429 | −133.4 | +35.3 | 6.35 [3.91, 10.31] | 12.22 | 0.040 | Oscillatory SHO |
| IRAS 23304+6147 | −197.2 | +29.3 | 4.82 (> 6.1) | 6.13 | 0.036 | Oscillatory SHO (Q lower limit) |
| IRAS 19500−1709 | −542.8 | +20.6 | 2.12 [1.42, 2.98] | 16.52 | 0.030 | Oscillatory SHO |
| IRAS 22272+5435 | −1489.0 | +19.5 | 1.81 [1.22, 2.57] | 4.35 | 0.100 | Oscillatory SHO |
| AFGL 2688 | −272.7 | +8.3 | 1.90 [1.21, 3.00] | 8.31 | 0.034 | Oscillatory SHO |
| IRAS Z02229+6208 | −443.1 | +2.9 | 1.36 [0.91, 2.21] | 3.01 | 0.146 | Damped border |
| IRAS 07134+1005 | −376.3 | +0.4 | 1.32 [0.88, 1.94] | 10.06 | 0.048 | Damped border |
| IRAS 05113+1347 | −87.3 | +0.4 | 1.80 [0.96, 3.72] | 4.81 | 0.178 | Damped border |
| IRAS 05341+0852 | −19.2 | −0.7 | 2.09 [0.93, 5.24] | 8.88 | 0.021 | Damped border |
| IRAS 20000+3239 | −56.4 | −63.1 | 0.66 [0.51, 0.95] | 2.24 | 0.346 | Aperiodic M₄ |
| IRAS 21289+5815 | −1776.5 | −417.4 | 0.50 [0.50, 0.51] | 2.45 | 0.993 | Aperiodic M₄ |

Full table: [`paper/tables/tab2_ladder.tex`](paper/tables/tab2_ladder.tex) ·
raw values: [`results/v37/results/cool_sample_results.csv`](results/v37/results/cool_sample_results.csv).
</details>

<details>
<summary><b>The six-model ladder</b></summary>

All models are fitted jointly to every photometric band of a star, using
linear-Gaussian marginal likelihoods (M₀, M₁, M₁,AM, M₃) or `celerite2`
Gaussian processes (M₂, M₄) and `dynesty` nested sampling (250 live points, up to 2.5 M likelihood calls,
seed 20261202).

| Model | Name | What it says about the star |
|---|---|---|
| M₀ | Single periodic + harmonic | One coherent sinusoid at P₁ plus its 2/P₁ harmonic (single-mode, non-sinusoidal pulsation). |
| M₁ | Stationary doublet | Two strictly coherent, constant-amplitude sinusoids at P₁ and P₂ (classical beating). |
| M₁,AM | Amplitude-modulated doublet | The doublet with a smooth quadratic amplitude envelope on the primary mode. |
| M₂ | Damped oscillator (SHO) | A stochastically driven, damped oscillation (`celerite2` SHOTerm) with quality factor Q. |
| M₃ | Linear period-drift chirp | One coherent mode whose period changes linearly in time, Ṗ ∈ ±[10⁻⁴, 5] d yr⁻¹. |
| M₄ | Matérn-3/2 red noise | Aperiodic correlated variability with no preferred period. |

Every model also carries per-band zero points, per-band jitter and per-band
amplitude scales. A star is *oscillatory* when ΔlnZ(M₂−M₄) ≥ +5,
*aperiodic* when it is ≤ −5, and *damped-border* in between. Q is *resolved*
when its 95th percentile lies below the window's Q<sub>res</sub>.
</details>

## Figures

Click a thumbnail for the full-resolution preview. The vector PDFs in
[`paper/figures/`](paper/figures/) are the figures of record.

<table>
<tr>
<td width="33%" align="center"><a href="docs/figures/fig3_injection_calibration.png"><img src="docs/figures/fig3_injection_calibration.png" alt="Figure 1"></a><br><b>Fig. 1</b> Injection-recovery calibration</td>
<td width="33%" align="center"><a href="docs/figures/fig1_hrd_stratified.png"><img src="docs/figures/fig1_hrd_stratified.png" alt="Figure 2"></a><br><b>Fig. 2</b> Sample on the HR diagram</td>
<td width="33%" align="center"><a href="docs/figures/fig2_case_study_3star.png"><img src="docs/figures/fig2_case_study_3star.png" alt="Figure 3"></a><br><b>Fig. 3</b> Three-star case study with WWZ maps</td>
</tr>
<tr>
<td align="center"><a href="docs/figures/fig4_sigma_Q_coherence.png"><img src="docs/figures/fig4_sigma_Q_coherence.png" alt="Figure 4"></a><br><b>Fig. 4</b> Amplitude–coherence plane</td>
<td align="center"><a href="docs/figures/fig5_comparator_ladder.png"><img src="docs/figures/fig5_comparator_ladder.png" alt="Figure 5"></a><br><b>Fig. 5</b> Model-ladder evidence</td>
<td align="center"><a href="docs/figures/fig6_drift_and_tess.png"><img src="docs/figures/fig6_drift_and_tess.png" alt="Figure 6"></a><br><b>Fig. 6</b> Drift limits and TESS census</td>
</tr>
</table>

<details>
<summary>File names vs. manuscript figure numbers</summary>

The pipeline names figures in the order it makes them; the manuscript
orders them for the reader.

| Manuscript | File |
|---|---|
| Figure 1 | `fig3_injection_calibration.pdf` |
| Figure 2 | `fig1_hrd_stratified.pdf` |
| Figure 3 | `fig2_case_study_3star.pdf` |
| Figure 4 | `fig4_sigma_Q_coherence.pdf` |
| Figure 5 | `fig5_comparator_ladder.pdf` |
| Figure 6 | `fig6_drift_and_tess.pdf` |
</details>

## Check it in one command

```bash
git clone https://github.com/zabdax/postagb-pulsation-audit
cd postagb-pulsation-audit
python -m pip install numpy pandas pyarrow scipy
python scripts/check_reproducibility.py
```

```text
[PASS] checksums of frozen data, results and pipeline
[PASS] macros.tex and Tables 1-4 regenerate byte-identically
[PASS] docs/NUMBERS.md reports zero mismatches

REPRODUCIBILITY CHECK: PASS
```

This runs offline in seconds and never refits a model. It verifies the
SHA-256 of all 87 checksummed files, regenerates every manuscript number and
table from the frozen CSVs, and requires them to match the committed files
byte for byte. The same check runs in CI on every push.

<details>
<summary><b>All four reproduction levels</b></summary>

| Level | What it proves | Time | Command |
|---|---|---|---|
| 0. Checksums | Data, pipeline and results are exactly what was published. | seconds | `python scripts/checksums.py --check` |
| 1. Numbers | Every number, table and figure follows from the frozen results. | < 1 min | `python scripts/check_reproducibility.py` |
| 2. Manuscript | The PDF builds and passes the 10-gate submission check. | ~1 min | `cd paper && tectonic main.tex && cd .. && python scripts/verify_gate4_v37.py` |
| 3. Full rerun | The frozen results follow from the raw photometry. | ~1.2 h on 15 runners | Actions → **Run pipeline v3.7 (full rerun)**, then `python scripts/compare_rerun.py <rerun>` |

Step-by-step instructions, expected differences and local commands:
[`docs/REPRODUCING.md`](docs/REPRODUCING.md).
</details>

<details>
<summary><b>Where does a specific number come from?</b></summary>

[`docs/NUMBERS.md`](docs/NUMBERS.md) lists all 87 macros the manuscript
prints. For each one it gives the value, how many times the text uses it,
the source CSV, and the exact pandas expression that computes it, copied
from the code by AST so it cannot drift. For example:

| Macro | Value | Expression (abridged) |
|---|---|---|
| `\CalibMFPR` | 0.0 | share of injected M₂ fits with ΔlnZ(M₁−M₂) ≥ crit |
| `\NOscillatoryVsRedNoise` | 6 | stars with ΔlnZ(M₂−M₄) ≥ 5 |
| `\DriftULMin` | 0.039 | minimum of `pdot_ul95_dpyr` |
| `\NHotNulls` | 17 | TESS targets with `detections == 0` |
</details>

## How the numbers are made

```mermaid
flowchart LR
    subgraph IN["Inputs (frozen, checksummed)"]
        A1["Hrivnak VizieR<br/>B V Rc photometry"]
        A2["ZTF DR24<br/>zg zr zi"]
        A3["ASAS-SN SP2<br/>V g"]
        A4["Gaia DR3 RUWE<br/>Kluska 2022 SEDs"]
        A5["TESS SPOC / QLP"]
    end
    A1 & A2 & A3 & A4 --> P["prepare<br/>12 cool stars"]
    A5 --> T["tess<br/>18 hot stars"]
    P --> C["cool ×6 shards<br/>6-model ladder<br/>dynesty + celerite2"]
    P --> K["calib ×6<br/>558 injections<br/>3 real windows"]
    C & K & T --> S["assemble"]
    S --> R[("results/v37/<br/>47 files")]
    R --> M["scripts/build_paper_final_v37.py<br/>macros + Tables 1-4, A1-A3"]
    V[("results/validation_v37_stress/")] --> M
    R --> F["scripts/polish_figures_v37.py<br/>Figures 1-6"]
    M & F --> PDF["paper/main.pdf"]
```

The compute ran on GitHub Actions as a 15-job matrix in 1 h 12 min
([run 47267449760](https://github.com/zabdax/postagb-pulsation-audit-compute/actions/runs/47267449760)).
Its deliverables artifact was downloaded fresh and all 47 files are
byte-identical to [`results/v37/`](results/v37/). The input bundle, the
pipeline source and the artifact digest are each pinned by SHA-256 in
[`docs/PROVENANCE.md`](docs/PROVENANCE.md).

## Repository map

```text
postagb-pulsation-audit/
├── pipeline/                     the analysis code
│   ├── kaggle_q1_postagb_pipeline_v37.py   v3.7: produced every published number
│   ├── history/                  v3.3, v3.4, v3.6 + CHANGELOG.md (not used for numbers)
│   └── SHA256SUMS
├── data/                         frozen inputs (checksummed)
│   ├── bundle/kaggle_bundle/     catalog (422 rows), 12 cool + 7 TESS light curves, configs
│   └── raw/                      raw archive pulls the bundle was built from
├── acquisition/                  scripts that built data/bundle from the archives
├── results/v37/                  frozen pipeline outputs (47 files, checksummed)
│   ├── results/                  cool_sample_results.csv, injection_calibration.csv, ...
│   ├── checkpoints/              per-star posterior summaries (JSON)
│   ├── prepared/                 exact light curves the fits used
│   └── figures/, paper/          pipeline-drawn figures and macros (pre-polish)
├── paper/                        manuscript: main.tex, macros.tex, tables/, figures/, main.pdf
├── scripts/                      paper build, figure polish, checks, ledger, rerun comparison
├── docs/
│   ├── PROVENANCE.md             verified chain from raw data to PDF
│   ├── REPRODUCING.md            four reproduction levels
│   ├── NUMBERS.md                every manuscript number traced to data
│   ├── figures/                  PNG previews for this README
│   └── protocol/                 pre-registered research spec and analysis protocol
├── pilot/                        Gate 1 pre-registration pilot (stopped by design)
├── config/                       cuts and priors (copies of the bundle's config/)
├── .github/workflows/            verify.yml (every push), run_pipeline_v37.yml (full rerun)
├── CITATION.cff · LICENSE · requirements.txt · REPO_STATUS.md
```

Data, pilot, and pipeline history details are documented in
[`data/README.md`](data/README.md), [`pilot/README.md`](pilot/README.md), and
[`pipeline/history/CHANGELOG.md`](pipeline/history/CHANGELOG.md).

## Data sources

All inputs are public archival data. Please also cite the original surveys:
Hrivnak et al. photometry (VizieR J/ApJ/901/9, J/AJ/162/248, J/ApJ/939/32,
J/AJ/167/30, J/ApJ/805/78), the Zwicky Transient Facility (DR24 via IRSA),
ASAS-SN Sky Patrol v2, *Gaia* DR3, Kluska et al. (2022, J/A+A/658/A36) and
*TESS* (MAST; SPOC and QLP). Details and per-file provenance:
[`data/README.md`](data/README.md).

## Citation

If you use this code, data bundle or the frozen results, please cite the
manuscript and this repository (GitHub's **Cite this repository** button
reads [`CITATION.cff`](CITATION.cff)):

```bibtex
@article{Shaad2026postagb,
  author  = {Shaad, Zubayer Hasan},
  title   = {Stochastic Damping, Mode Identifiability, and Secular Period-Drift
             Limits Across Post-AGB Evolution},
  journal = {The Astronomical Journal},
  year    = {2026},
  note    = {submitted; code and data: https://github.com/zabdax/postagb-pulsation-audit}
}
```

## License

Code and documentation: [MIT](LICENSE). Archival data keep the terms of
their original archives. `paper/aastex701.cls` and `paper/aasjournalv7.bst`
are the AAS's files under the LaTeX Project Public License.
