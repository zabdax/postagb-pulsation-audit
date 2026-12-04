# Contributing

This repository is the reproducibility package for a submitted manuscript.
Its frozen inputs and outputs are fixed by design, so the most useful
contributions are independent checks.

## Reporting a problem

* **A check or rerun does not reproduce.** Open a
  [reproduction issue](https://github.com/zabdax/postagb-pulsation-audit/issues/new?template=reproduction.yml)
  with the exact command, its full output and your environment.
* **A number, table or figure looks wrong.** Open a
  [scientific issue](https://github.com/zabdax/postagb-pulsation-audit/issues/new?template=scientific.yml).
  [`docs/NUMBERS.md`](docs/NUMBERS.md) shows how each core number is computed,
  which usually makes the question precise.

## What can and cannot change

| Path | Policy |
|---|---|
| `data/`, `results/v37/`, `pipeline/kaggle_q1_postagb_pipeline_v37.py` | Frozen and checksummed. Changed only to correct an error, with the reason recorded. |
| `results/validation_v37_stress/` | Stress-audit record that feeds the manuscript. Changed only together with a manuscript revision. |
| `scripts/`, `tests/`, `docs/` | Open to fixes. `python scripts/check_reproducibility.py` must still pass. |
| `pipeline/history/`, `pilot/` | Historical record; not edited. |

## Before opening a pull request

```bash
python scripts/check_reproducibility.py   # must print REPRODUCIBILITY CHECK: PASS
python -m pytest tests/                   # if likelihood code or tests changed
```

CI runs the first command on every push and pull request.
