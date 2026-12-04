# RESEARCH SPEC v3: Locked preregistration protocol

Project: archival time-domain astrophysics study of Galactic PPNe, post-AGB and post-RGB stars.
Status: FROZEN and SIGNED OFF at Gate 0 with the five amendments below. No compute had been run at sign-off. No numbers in this document are measured results.

## 1. Verdict of the analysis and verification phase

The v3 mission is scientifically aligned with the completed deep-research audit and is approved for execution subject to the corrections recorded here. Five parallel verification sweeps used the vault, primary papers, and the open web. Their reports are in `docs/audit_subagents/`. The full independent analysis is in `docs/PROTOCOL_ANALYSIS_v3.md`.

The scientific direction is confirmed: retire the per-star M1/M2 classifier, the measured-Q catalog, and any claim of new nonadiabatic theory; execute a preregistered, stratified identifiability and calibration audit whose headline is an empirical resolution boundary and calibrated upper/lower limits. Nulls are first-class results.

### Corrections frozen into this spec

1. Zalewski nonadiabatic equations. Freeze the two distinct identities: total power `P + Delta B = 2 Re(sigma) E_kin`, and exchange power `Q_ex = P_ex + Delta B = 2 gamma chi_eff E_kin` with `chi_eff = N_eff/N_in = 1 + (N_c + N_ha + N_sg)/N_in` and `N_sg = 0` for radial modes. Journal name is Acta Astronomica. Treat all six papers as unreplicated preprints with zero citations as of the audit date; do not claim theoretical priority or physical reality of anomalous excited modes.
2. M4 kernel. celerite2 has no Matérn-5/2 term. Use `Matern32Term` (Matérn-3/2) or `RealTerm` (DRW/exponential). "Matérn-5/2" is removed from the protocol.
3. Damping-rate parameterization. Kyutoku 2026 (arXiv:2607.05486) recommends damping rate over damping time for likelihood-geometry bias, and explicitly states this does not mitigate the Bayesian prior bias. Use both the damping-rate parameterization and an explicit defensible prior. Do not state that reparameterization removes prior-gradient bias.
4. Gonzalez-Santamaria 2024. The input catalog was 146; 28 were removed for being too hot or having uncertain central-source identification, leaving 118; 69 were confirmed. "118 reliable astrometry" is incorrect wording.
5. Kluska 2022. The 85 objects are post-AGB binaries with circumbinary discs, not all disc-population post-AGB stars.
6. Hillwig 2026. The 119 objects are post-AGB objects retained after exclusions; Table 2 lists spectral types, Teff, luminosities and radii as PPN-core proxies. It is a 2026 preprint, not peer reviewed.
7. Castro-Ginard 2024. Sky-varying threshold gives 74,785 candidates versus 55,754 for fixed RUWE > 1.4, about 34 percent more. "25 percent more" is only the fraction of the sky-varying sample missed by the fixed cut.
8. Gold/Silver RUWE tiers are a protocol-internal design choice, not a published result from Castro-Ginard. Present them as such.
9. ZTF. Main survey cadence is approximately three days (Bellm 2019); two days applies only to Phase II. Saturation is 12.5 to 13.2 mag from the ZTF Science Data System Explanatory Supplement. The declination cut of -28 degrees is footprint shorthand; the survey-design cut is -31 degrees for field centres. Cite the correct sources.
10. PLC coefficients. The exact coefficients -3.59, 18.79 and mu_LMC = 18.49 are from the Mohorian 2025 PhD thesis (arXiv:2510.21070), not Manick 2018. Manick 2018 defines WI = V - 2.55(V-I) but gives different PLC fits. Attribute each correctly.
11. Drift ranges. Quiescent drift extends from about 1e-8 to 6e-3 d/yr, not 1e-3. Thermal-pulse rates of 0.6 to 5 d/yr are confirmed. The R Hya value -0.58 d/yr is quoted by Fadeyev from Zijlstra et al. 2002, not measured by Fadeyev. Joyce 2024 gives -0.493 +/- 0.011 d/yr and disagrees with Fadeyev on R Hya's mass.
12. Percy 2007 and Turner 2009 have no formal per-star tables. Turner 2009 is a four-page proceedings with figures only; per-star values live in Percy 2007 prose. Record this as an audited absence, not a retrieval task with a guaranteed output.
13. Survey/QC provenance. ATLAS two-unit configuration is era-specific (2018 to 2020). TESS CROWDSAP >= 0.80 is a published heuristic from FFI target selection, not a mandated cut. The 80-epoch and 5x-period thresholds are preregistered project rules, not sourced standards. ASAS-SN 16 arcsec is PSF FWHM with an 8 arcsec neighbour-flux radius, not an aperture. BJD TDB is a published standard; ZTF timestamps are heliocentric, so conversion is mandatory.
14. AASTeX. Use aastex701.cls. The `arxiv` class option does not exist. Use `preprint`, `linenumbers`, `twocolumn`. Abstract limit 250 words (150 for RNAAS). Use at most six keywords with real UAT numeric IDs from astrothesaurus.org, not twelve. For the final manuscript use author-year natbib with a real .bib file and aasjournalv7.bst; numeric [N] citations with a manual thebibliography are reproducible but not AAS compliant. v7.0.2 exists as of 2026-06-01; the frozen build version is decided at Gate 4. Zero em dashes remains a user style rule.

## 1a. Gate 0 signed-off amendments (frozen)

1. M2 primary parameterization. dynesty evidence uses ONE primary parameterization: inverse quality factor kappa = 1/Q in [0, 2] with a Half-Normal prior (sigma_kappa = 0.5). This nests the coherent limit kappa -> 0 without a truncation wall at Q_res and permits recovery of injected Q in {15, 50, 200}. The bounded/truncated Q priors move to a labeled sensitivity_priors block. Q_res applies only in post-processing to flag unresolved posteriors as lower limits.
2. M0 split and hot bounds. M0_stationary_single has K = 1; M1_stationary_multimode has K in {2, 3}. Hot period bounds become [0.05, min(100, T_base / 5)] days, matching H4 search to 100 d.
3. M3 drift prior. One deterministic primary prior: symmetric signed log-uniform |Pdot| in [1e-4, 5.0] d/yr, paired with a profile-likelihood 95 percent upper-limit scan to 1e-5 d/yr for nulls. The old split-regime form and the 6e-3 to 0.6 d/yr gap are closed.
4. Routing and thresholds. faint_south router added for g >= 13.0 mag and dec <= -28 deg using ASAS-SN SP2, ATLAS, OGLE and ASAS-3. Warm_A_Transition tier added for 8500 < Teff < 10000 K. H4 detection rule is deterministic: Q_5% >= 15 OR Q_lower_limit >= 10.
5. H1 gate scope. T_base >= 6.4 Q_95% P0 certifies a resolved finite-Q M2 pass only. It must not block an M1 pass that clears T_base >= 2.5 T_beat, calibrated Delta ln Z, the pi/2 amplitude-phase lag and two non-crossing WWZ ridges; otherwise emit a Q lower limit.

These amendments are in force in config/cuts_v3.yaml and config/priors_v3.yaml, both marked frozen_signed_off.

## 2. Non-negotiable framing and priority rules

- Disclaim theoretical priority. Cite and disclaim the 2026 nonadiabatic preprints. Use the exact equations in section 1.
- Report Q and Gamma_c/Gamma_s strictly as model-comparison descriptors conditional on the assumed driving model. Cumulative work integrals remain spatial localization diagnostics only.
- Zero pre-baked results. No measured periods, period ratios, Q values or drift rates may appear in any proposal text or abstract before programmatic outputs exist.
- Nulls are first-class results. Every INCONCLUSIVE verdict, unresolved Q lower limit and hot-end null upper limit is a primary deliverable.
- Freeze before production. `config/cuts_v3.yaml` and `config/priors_v3.yaml` are locked at Gate 0. No post-hoc changes after inspecting population outputs.
- Mandatory Stop/Go pauses. Present diagnostic summaries and wait for explicit sign-off at Gates 0 through 4. No silent scope or statistical substitutions.
- Local archival discipline. Cache all raw catalogs, light curves, reference papers and exact survey window functions under versioned `data/raw/` and `docs/references/`.
- Programmatic number binding. Every numerical claim in the final manuscript is exported from `src/05_adjudication.py` into `paper/macros.tex`. Zero hardcoded numbers in LaTeX prose or tables.

## 3. Repository structure and environment

The workspace is `postagb-pulsation-audit/` under the project root, with `docs/`, `config/`, `data/raw/`, `data/processed/`, `src/`, `results/run0_pilot/`, `results/posteriors/`, `results/calibration/`, `paper/`, `paper/figures/`, `docs/references/`, `docs/audit_subagents/`.

Python stack: astropy, astroquery, gaiadr3_zeropoint, pyasassn, lsdb or IRSA ZTF API tools, lightkurve, celerite2, dynesty, scipy, scikit-learn.

## 4. Technical specification by stage

### Phase 0, highest priority: window-function injection pilot (`src/00_run0_injection_pilot.py`)

Execute first, after Gate 1 approval. Use exact real stitched timestamps and noise for five Hrivnak anchors (IRAS 22272+5435, IRAS 07134+1005, IRAS 19500-1709, IRAS 22223+4327, IRAS 05341+0852) via ASAS-SN v1.0 ML saturated photometry plus ASAS-3 and Hrivnak legacy tables, and two to three fainter ZTF targets with g >= 13.0 mag and dec > -28 deg.

Injections on those exact timestamps, gaps, survey boundaries and errors:
- M2 damped single mode: 50 realizations per star at Q in {5, 15, 50, 200}.
- M1 coherent doublet: P2/P1 = 1.05, A2/A1 in {0.3, 0.5, 0.8}.
- M3 secular drift: Pdot in {-0.2, -0.5, -1.5} d/yr plus low-amplitude quiescent benchmarks.
- Eddington-Plakidis random walks: epsilon/P in {0.002, 0.005, 0.0136, 0.020, 0.050}, covering A5-F2, RV Tau/SRd and Mira classes, because F-G post-AGB epsilon/P is unmeasured.

Four pilot deliverables:
- Empirical Q completeness curve tested against Q_res ~ 0.16 t_obs/P.
- Evidence-decision ROC on Delta ln Z_(M1-M2) holding M1 false positives below 1 percent, guarding against GP signal absorption.
- WWZ false-alarm surface calibrated on the exact seasonal window, never white-noise F-distribution thresholds.
- Target-matched 99th-percentile spurious |Pdot|_min floor.

Also verify legacy GLS pre-whitening reproduces the five anchor primary periods within 2 percent and benchmark dynesty plus celerite2 runtime per star.

### Stage 1: classification-first, six-axis stratified catalog (`src/01_catalog.py`)

Merge Torun, Oudmaijer 2022, Gonzalez-Santamaria 2024, Kluska 2022, Hrivnak Papers I-X and Hillwig 2026 Table 2. Apply Gaia DR3 parallax zero-point correction and Bailer-Jones distances. Exclude L > 3e4 Lsun or R > 200 Rsun interlopers. Apply both fixed Gold/Silver RUWE tiers and the sky-varying HEALPix level-5 threshold. Never treat low RUWE as proof of singleness.

Luminosity: prefer Wesenheit PLC over single-epoch SED because Teff swings dominate SED error. Freeze the equation and its source as corrected in section 1. Hold 1000 to 2500 Lsun ambiguous unless propagated uncertainty is below 500 Lsun. Report class stability under both 1000 and 2500 Lsun cuts.

Tag all six axes: sed_class, rv_tau_flag, period_regime (4 d and 20 d separators), baseline_metrics, ruwe_tier, teff_regime.

### Stage 2: saturation-aware photometry and QC (`src/02_photometry.py`)

Route: g < 11.8 to ASAS-SN v1.0 ML saturated photometry plus ASAS-3 and Hrivnak tables; 11.8 <= g < 13.0 to ASAS-SN SP2 and ATLAS forced photometry with saturated ZTF epochs masked; g >= 13.0 to ZTF DR23/DR24 with catflags == 0 plus SP2 and ATLAS; Tier C to TESS 2-min SPOC and FFI via lightkurve.

QC: BJD TDB timestamps; drop streams with fewer than 80 clean epochs or baseline below five candidate periods; keep every survey and band tagged; Gaia neighbour crowding screens with 16 arcsec FWHM and 8 arcsec flux radius; TESS CROWDSAP >= 0.80 as a preregistered heuristic.

### Stage 3: revised four-model engine (`src/03_modeling.py`)

Joint hierarchical likelihood with per-band zero-points, amplitude scalings, jitter and a slow baseline term for power above 400 d. Use dynesty nested sampling, GLS pre-whitening to S/N >= 4, WWZ ridge tracking, and Breger/Pamyatnykh plus Bowman amplitude-phase lag tracking. Do not use double Lomb-Scargle as an M1/M2 discriminant.

M1: K = 1,2,3 sinusoids with ordered log-uniform periods.
M2: celerite2 SHO with primary parameter kappa = 1/Q in [0, 2] under a Half-Normal prior (sigma = 0.5); bounded/truncated Q priors are sensitivity checks only; Q_res applies in post-processing to flag unresolved posteriors as lower limits.
M3: chirped sinusoid with quiescent and thermal-pulse drift regimes, Lombard-Koen D_i statistic for short periods, and multi-mode drift consistency check.
M4: celerite2 Matern32Term or DRW with timescale bounded by the observing window.

### Stage 4: full-sample injection recovery (`src/04_injection_recovery.py`)

Scale the Phase 0 protocol to every vetted star's exact empirical timestamps. Produce per-star completeness curves, evidence-decision thresholds at below 1 percent M1 false positives, window-calibrated WWZ false-alarm surfaces and 99th-percentile drift floors.

### Stage 5: preregistered adjudication and macro lock (`src/05_adjudication.py`)

H1: M0 (K=1) and M1 (K=2,3) are fitted separately. M1 PASS requires T_base >= 2.5 T_beat, calibrated Delta ln Z, pi/2 amplitude-phase lag and two non-crossing WWZ ridges. The T_base >= 6.4 Q_95% P0 gate certifies a resolved finite-Q M2 pass only, never blocks a qualified M1 pass. Otherwise INCONCLUSIVE or Q LOWER_LIMIT. Report Q(Teff) pooled and stratified, stratified primary.

H2: hierarchical log P(log L, log Teff) stratified by sed_class, rv_tau_flag, RUWE tiers and both luminosity boundaries, reporting sample loss.

H3: default NULL. PASS requires Delta ln Z, Pdot < 0 at 3 sigma, clearance of the injected 99th-percentile floor, Lombard-Koen where relevant, and consistent drift across modes. Otherwise 95 percent upper limits against Miller Bertolami 2016.

H4: preregistered contested null. Search to about 100 d. Detection requires two-sector stability, calibrated Delta ln Z, and Q_5% >= 15 OR Q_lower_limit >= 10. Publish upper limits on the coherent pulsator fraction.

### Stage 6: figures and AASTeX build (`src/06_figures.py`, `paper/`)

Six figures and three tables as specified in the mission. Main cool-sample paper plus separated hot TESS companion RNAAS. Use at most six real UAT concepts, author-year natbib with official .bst, programmatic macros, zero em dashes. Convert tables exceeding 200 rows to MRT.

## 5. Staged execution order and Stop/Go gates

Gate 0 (current): configs and spec drafted. STOP for approval before any compute.
Gate 1: Run 0 injection pilot plus five verification sweeps (the sweeps are complete and filed in docs/audit_subagents/). Report legacy period recovery within 2 percent, ML scatter below 0.05 mag, empirical Q_res curve, calibrated Delta ln Z_crit, and verification findings. STOP.
Gate 2: Run 1 stratified catalog and photometry QC. Report surviving counts across all axes and RUWE tiers, verifying at least 25 Tier A and 12 Tier B or pricing exact loss. STOP.
Gate 3: Run 2 production inference and calibration with per-star Parquet checkpointing. Report ESS > 500, converged ln Z, locked calibration matrices. STOP before adjudication.
Gate 4: Run 3 adjudication, figures and AASTeX build. Report PASS/FAIL/LIMIT/INCONCLUSIVE counts and zero-hardcoded-number macro audit.

No gate may be passed without explicit user sign-off.
