# Repository status

| Item | Status |
|---|---|
| Authoritative pipeline | `pipeline/kaggle_q1_postagb_pipeline_v37.py` (v3.7) only |
| Authoritative results | `results/v37/` (47 files, byte-identical to Actions run 47267449760) |
| Historical pipelines | `pipeline/history/` v3.3, v3.4, v3.6: kept for transparency, used for no number |
| Pilot | `pilot/`: Gate 1 pre-registration pilot, stopped by design, used for no number |
| Manuscript | `paper/main.tex`, submitted to AJ; numbers and tables generated from `results/v37/` |
| CI | `verify.yml` runs checksums and byte-identical regeneration on every push |

The pipeline file keeps its original name (`kaggle_...`) because it was first
written for Kaggle Notebooks; the published run used GitHub Actions.
