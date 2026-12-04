# Machine-readable tables (paper v3.7 final)

Regenerate with `python scripts/build_paper_final_v37.py` (no model refits).

| File | Paper table | Generating script | Source data |
|---|---|---|---|
| `table1_sample.csv` | Table 1 | `scripts/build_paper_final_v37.py` (via `audit_and_build_v37_paper.py`) | `results/v37/results/cool_sample_results.csv` |
| `table2_ladder.csv` | Table 2 | same | `results/v37/results/cool_sample_results.csv` |
| `table3_drift_ep.csv` | Table 3 | same | `results/v37/results/cool_sample_results.csv`, `ep_floors_summary.csv`; dense bound from `results/validation_v37_stress/profile_pdot_constant_check.csv` |
| `table4_tess.csv` | Table 4 | same | `results/v37/results/tess_hot_census.csv` |
| `tableA1_period_window.csv` | Table A1 | same (Audit 2 data from `scripts/audit_period_windows_v37.py`) | `results/validation_v37_stress/period_window_audit.csv` |
| `tableA2_stress_grid.csv` | Table A2 | same (Audit 3 data from `scripts/audit_expanded_calib_v37.py`) | `results/validation_v37_stress/expanded_calibration_summary.csv` |
| `tableA3_alt_models.csv` | Table A3 | same (Audit 4 data from `scripts/audit_alt_models_v37.py`) | `results/validation_v37_stress/alt_models_osc6.csv` |

Provenance:
- Locked v3.7 pipeline outputs: GitHub Actions run `47267449760` (`pipeline/kaggle_q1_postagb_pipeline_v37.py`).
- Stress audit (Audits 2-4): GitHub Actions run `47367107582` (`zabdax/postagb-pulsation-audit-compute`, branch `stress-audit-v37`, commit `0aacb8d`).
- Audit 1 dense profile grid: `tests/test_likelihood_math_v37.py::test_profile_pdot_ul95_constant_and_table3_impact`.

Table 3 carries both bounds: `pdot_ul95_dense2001_dpyr` (used in the paper) and
`pdot_ul95_grid121_locked_dpyr` (locked v3.7 121-point grid value, superseded).
Clopper-Pearson intervals in Table A2 are exact two-sided 95% intervals.
