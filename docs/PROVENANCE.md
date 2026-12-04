# Provenance of every published number

This document records where the frozen results in [`results/v37/`](../results/v37/)
came from and how each link of the chain was verified. All checks below were
run on 2026-12-04 and can be repeated with the commands shown.

## The chain

```mermaid
flowchart LR
    A["data/bundle/kaggle_bundle/<br/>24 files"] -- "zipped as<br/>postagb-q1-data.zip<br/>sha256 9dbe759f…" --> B["compute repo<br/>commit e2feee0"]
    P["pipeline/<br/>kaggle_q1_postagb_pipeline_v37.py<br/>sha256 4807793e…"] --> B
    B -- "workflow_dispatch" --> C["GitHub Actions<br/>run 47267449760<br/>15 jobs, all success"]
    C -- "artifact<br/>q1_postagb_deliverables.zip" --> D["results/v37/<br/>47 files"]
    D -- "scripts/build_paper_final_v37.py" --> E["paper/macros.tex<br/>paper/tables/*.tex"]
    V["results/validation_v37_stress/"] -- "scripts/build_paper_final_v37.py" --> E
    D -- "scripts/polish_figures_v37.py" --> F["paper/figures/*.pdf"]
    E --> G["paper/main.pdf"]
    F --> G
```

| Link | Identifier | How it was verified |
|---|---|---|
| Input data bundle | `postagb-q1-data.zip`, SHA-256 `9dbe759f7ef331b1d6ba2ae1a6c72780adb809dba8c61847fd491ca4feb71cac` | Same hash as the zip committed in [`zabdax/postagb-pulsation-audit-compute@e2feee0`](https://github.com/zabdax/postagb-pulsation-audit-compute/tree/e2feee0bd3da9d74dc05618cf8ae998c1abc3d99). All 24 members are byte-identical to the extracted copy in `data/bundle/kaggle_bundle/`. |
| Pipeline code | `kaggle_q1_postagb_pipeline_v37.py`, SHA-256 (LF) `4807793eb4b1ba5b…` (full hash in [`pipeline/SHA256SUMS`](../pipeline/SHA256SUMS)) | Identical, after line-ending normalisation, to the blob in the compute repo at commit `e2feee0`. The same holds for v3.3, v3.4 and v3.6 in `pipeline/history/`. |
| Compute run | GitHub Actions run [`47267449760`](https://github.com/zabdax/postagb-pulsation-audit-compute/actions/runs/47267449760), head SHA `e2feee0`, Python 3.11, `ubuntu-latest` | `gh run view 47267449760 -R zabdax/postagb-pulsation-audit-compute`: conclusion `success`; jobs listed below. |
| Deliverables | Artifact `q1_postagb_deliverables.zip`, digest `sha256:a0afe6485d5d37cf5769068950023275b13b9af44917dab5e219599ab7293fa8`, 706,952 bytes | Downloaded fresh with `gh run download 47267449760 -n q1_postagb_deliverables.zip`. All 47 files are byte-identical to `results/v37/` (manifest: [`results/v37/SHA256SUMS`](../results/v37/SHA256SUMS)). |
| Manuscript numbers | `paper/macros.tex` (257 macros), Tables 1-4 and A1-A3, MRT tables | `python scripts/check_reproducibility.py` regenerates them from `results/v37/` and `results/validation_v37_stress/` byte-identically. Ledger of the 87 core v3.7 macros: [`NUMBERS.md`](NUMBERS.md). |
| Manuscript figures | `paper/figures/fig1…fig6.pdf` | Redrawn by `scripts/polish_figures_v37.py` from `results/v37/` only (display-only changes; no model refit). |

Actions artifacts expire after the repository's retention period, so the
artifact digest above is the durable record. The per-file manifest in
`results/v37/SHA256SUMS` is what you verify against today.

## Compute run 47267449760, job by job

| Job | Matrix | Started (UTC) | Finished (UTC) | Artifact |
|---|---|---|---|---|
| prepare | — | 04:33:37 | 04:38:53 | `prepared-state` |
| tess | — | 04:38:55 | 04:43:16 | `tess-results` |
| cool | shard 0-5 (2 stars each) | 04:38:55 | 04:44:04 to 04:54:59 | `cool-shard-0` … `cool-shard-5` |
| calib | window 0-2 × part 0-1 | 04:38:55 | 04:54:53 to 05:44:30 | `calib-w*-p*` |
| assemble | — | 05:44:32 | 05:45:18 | `q1_postagb_deliverables.zip`, `q1_postagb_audit_summary` |

Total wall time: 1 h 12 min on 15 GitHub-hosted runners. Seeds are fixed in
the pipeline (`CONFIG["seed"] = 20261202`, with fixed offsets per stage), and
each cool shard and calibration part is deterministic given its inputs.

## Earlier runs (not used for any number)

| Run | Pipeline | Outcome | Why it is not used |
|---|---|---|---|
| Actions `47038219178` (commit `d99d38a`) | v3.3, single job | failure | The next commit records the fixes: "fix gp.sample, parallel calibration, SP2 masking". |
| Actions `47165706427` (commit `60db1ae`) | v3.4, single job | cancelled | Replaced by the parallel matrix workflow (v3.6). |
| Actions `47259344580` (commit `4a49085`) | v3.6, matrix | success | Superseded by v3.7 ("6 cool shards, uncapped convergence, fixed TESS"): `maxcall` raised to 2.5 M with zero truncations, and TESS timestamp and sector deduplication handling corrected. |
| Gate 1 pilot (local) | `pilot/src/` | stopped by design | Pre-registration pilot; see [`pilot/README.md`](../pilot/README.md). |

Raw downloads from the superseded runs are kept on the author's machine but
are deliberately not published, to avoid two sets of numbers circulating.

## What is not frozen

* **TESS light curves beyond the bundle.** `data/bundle/kaggle_bundle/lightcurves_tess/`
  holds 7 cached targets. The `tess` stage also downloads additional `Tier_C`
  targets live through `lightkurve` (18 analysed in total). A rerun today
  could see reprocessed MAST products. The frozen census is
  `results/v37/results/tess_hot_census.csv`.
* **ZTF and VizieR queries in `prepare`.** The pipeline queries IRSA and
  VizieR for targets that are not already cached. The prepared state the run
  actually used is frozen in `results/v37/prepared/` (catalog plus the 12
  cool light curves as parquet), and every downstream number derives from it.
* **Package versions.** The run installed the latest PyPI releases on
  2026-12-04 (unpinned). `requirements.txt` gives the lower bounds verified
  locally.
