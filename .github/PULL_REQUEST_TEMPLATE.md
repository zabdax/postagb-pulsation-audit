## Summary

<!-- What changes and why. -->

## Frozen material

- [ ] This change does not touch `data/`, `results/v37/`, `results/validation_v37_stress/` or `pipeline/kaggle_q1_postagb_pipeline_v37.py`.
- [ ] If it does, the reason is explained above and the SHA256SUMS manifests are updated deliberately.

## Checks

- [ ] `python scripts/check_reproducibility.py` passes
- [ ] `python -m pytest tests/` passes (if likelihood code or tests changed)
- [ ] `python scripts/verify_final_v37.py` passes (if `paper/` changed)
