# Independent analysis of the v3 mission protocol

Status: preliminary. Final verdict pending the five parallel verification sweeps and internet checks.

## Overall assessment

The v3 protocol is strongly aligned with the completed deep-research audit. It permanently retires the rejected v1/v2 framing, adopts the injection-calibrated identifiability audit, freezes priors before compute, treats nulls as first-class results, and enforces Stop/Go gates. In my judgment the scientific direction is correct and the work is worth executing. Several details need correction or explicit notation before the protocol is frozen.

## Points that are already clearly correct

- Retiring the per-star M1/M2 classifier, measured-Q catalog, and theoretical-priority claim.
- Replacing the analytical Q_res bound with an empirically measured completeness curve.
- Injections on exact empirical timestamps and window functions, with ROC on the Bayesian evidence decision.
- Class-dependent Eddington-Plakidis grid including 0.002 (A5-F2), 0.005-0.02 (RV Tau/SRd), and 0.01-0.05 (Mira).
- Six-axis stratification, classification before drift, sky-varying RUWE in addition to Gold/Silver.
- Bounded Q priors, discard of Q_max=500, discard of flat U(-5,+5) d/yr drift prior.
- LL/2-sector hot census with preregistered null and search to about 100 d.
- Programmatic number binding through paper/macros.tex and mandatory Stop/Go pauses.

## Issues requiring correction or clarification in RESEARCH_SPEC_v3.md

1. **Nonadiabatic balance notation.** The protocol writes `P + Delta B = 2 Re(sigma) E_kin` and separately `chi_eff = N_eff/N_in`. The cited source gives `P_ex + P_bnd = 2 gamma E_kin chi_eff` with `chi_eff = 1 + (N_c + N_ha)/N_in`. The version in the prompt drops chi_eff from the balance unless N_eff is defined as N_in + N_c + N_ha. Freeze the source equation exactly and define every norm term; do not publish an ambiguous shorthand.

2. **M4 kernel.** The protocol specifies Matérn-5/2 or DRW; the audited report recommends Matérn-3/2 (Q=1/2) or DRW. Need to confirm which kernel celerite2 actually supports before freezing priors. If 5/2 is unsupported, use the supported Matérn-3/2 term and document the deviation.

3. **PLC coefficient provenance.** The exact Wesenheit coefficients (-3.59, 18.79, mu_LMC=18.49) were traced by the cite-checker to the Mohorian 2025 PhD thesis, not to the Manick 2018 PLC/SED paper. Cite the actual source of the coefficients; cite Manick 2018 for the general Wesenheit method only.

4. **Turner/Percy 2009 tables.** Subagent 2 is asked to extract "full tables behind Turner, Percy et al. (2009)". The audit found that paper is a short proceedings with figures only; per-star values live in Percy, Bandara & Cimino 2007. Record this as an audited absence rather than assuming a table exists.

5. **Q and Gamma_c/Gamma_s interpretation.** Already correctly restricted to model-comparison descriptors in the prompt. Keep that language in every draft; do not let prose drift into mechanism claims.

6. **AASTeX bibliography.** With a manual thebibliography and numeric citations, a \bibliographystyle{aasjournalv7} line can conflict with natbib's author-year default. Either use a real .bib file with the official style, or keep a self-contained thebibliography with \setcitestyle{numbers}. Freeze one path in the spec.

7. **UAT identifiers.** The protocol requires \uat{term}{id} with up to 12 concepts. Numeric IDs must be taken from the official astrothesaurus.org vocabulary; do not invent them.

8. **Gate discipline.** Gate 0 explicitly requires STOP after writing docs/RESEARCH_SPEC_v3.md, config/cuts_v3.yaml and config/priors_v3.yaml. No compute, no injection pilot, and no catalog build may begin before explicit sign-off. I will honour this even if verification is fully clean.

## Verification sweep results (incoming)

### Survey/QC sweep — completed
- ATLAS "two 0.5-m telescopes, ~2-day cadence" is correct for Tonry 2018 and Smith 2020, but is era-specific; since 2022 ATLAS has four sites. Freeze the two-unit description only if the protocol is explicitly tied to the 2018 to 2020 data described by Tonry 2018.
- ZTF main survey cadence is approximately 3 days (Bellm 2019), not 2 days; 2-day is Phase-II. Saturation 12.5 to 13.2 mag; catflags=0 is the clean-extraction recommendation. Declination -28 is footprint shorthand, survey design cut is -31 for field centres.
- ASAS-SN ML saturated-photometry option is on v1.0, not SP2. Published description is nightly cadence; 2 to 3 days is practical per-field revisit.
- TESS CROWDSAP >= 0.80 is a published heuristic from FFI target selection, not a universal mandated QC cut. Keep as a preregistered project rule with that provenance.
- <80 epochs and <5x period are project conventions, not sourced standards. Label them as preregistered rules.
- 16 arcsec is the ASAS-SN PSF FWHM; the Gaia neighbour flux correction uses an 8 arcsec radius. Do not write "16 arcsec aperture".
- BJD TDB is a published standard (Eastman 2010); ZTF timestamps are heliocentric, so conversion is mandatory.

### AASTeX/consistency sweep — completed
- The final report's four flagged science claims (Matérn 5/2, chi_eff with N_sg, PLC coefficient attribution, Turner 2009 tables) are actually already consistent or correctly qualified. My preliminary concerns about 3/2 and PLC provenance were based on earlier draft/interim text, not the shipped report. Good.
- Real v3 AASTeX overclaims to fix in the frozen spec and any new manuscript:
  1. v7.0.1 is not current; v7.0.2 was released 2026-06-01. Decide whether to freeze 7.0.1 for reproducibility with the locally cached class, or upgrade to 7.0.2.
  2. `arxiv` is NOT a valid aastex701 class option. Remove from all spec/paper text. Valid: preprint, twocolumn, linenumbers.
  3. "Up to 12 UAT concepts" is unsupported. AAS guidance is no more than six keywords; UAT concepts are normally selected in the submission system. \keywords{\uat{}{}} syntax is valid but use at most six concepts with real IDs from astrothesaurus.org.
  4. \bibliographystyle{aasjournalv7} is author-year and requires natbib; it conflicts with numeric [1] citations and a manual thebibliography. The final manuscript must use author-year natbib with a real .bib file and the official .bst. Our compiled PDF used numeric style, which is reproducible but not AAS-compliant; fix in Gate 4 build.

### Theory/math and drift sweeps — completed
- Zalewski has TWO distinct identities: total power `𝒫 + ΔB = 2γ E_kin`, and exchange power `𝒬_ex = 𝒫_ex + ΔB = 2γ χ_eff E_kin` with `χ_eff = N_eff/N_in = 1+(N_c+N_ha+N_sg)/N_in` (N_sg=0 for radial modes). The v3 prompt's shorthand is the total-power identity; freeze both equations explicitly so P is never ambiguous. Journal is Acta Astronomica (not Astronica). Zero citations and no independent replication re-confirmed, with caveat that not all preprints are indexed.
- Kyutoku 2026 (arXiv:2607.05486) recommends damping-rate parameterization for likelihood-geometry bias in maximum-likelihood/frequentist fits, and explicitly says it does NOT mitigate the Bayesian prior bias; the prior must be adjusted. The v3 prompt over-generalizes this. Freeze both: damping-rate parameterization plus an explicit defensible prior.
- celerite2 has NO Matern52Term. Available: Matern32Term, SHOTerm, RealTerm (DRW/exponential), RotationTerm. M4 must use Matérn-3/2 or DRW. The v3 "Matérn-5/2" is infeasible.
- Cunha width relation and Gamma_c/Gamma_s direction confirmed; Q_res chain is a derivation from sourced relations, must stay labelled as such. Q_max=500 has no sourced provenance; discarding it is correct.
- Percy 2007 by-class epsilon/P confirmed; no formal table, values in prose. Turner 2009 e/P=0.0136 confirmed but it is a proceedings with figures only, no per-star table.
- Quiescent drift range: 1e-8 to about 6e-3 d/yr, not 1e-3. Thermal pulse 0.6 to 5 d/yr confirmed. The -0.58 d/yr R Hya value is quoted by Fadeyev from Zijlstra et al. 2002, not measured by Fadeyev. Joyce 2024 Pdot=-0.493+/-0.011 d/yr; Fadeyev and Joyce disagree on R Hya mass.
- Lombard-Koen D_i definition confirmed. Mackebrandt 2020 mode-inconsistent drifts confirmed.
- Direct epsilon/P or minimum |dP/dt| for F-G post-AGB confirmed as an audited absence.

## Plan if verification is clean

- Write the three Gate 0 files with all frozen cuts, priors, and adjudication gates.
- Create the directory skeleton under data/, results/, paper/, docs/references/, docs/audit_subagents/.
- STOP and present the diagnostic summary for sign-off.
- Only after approval: execute Phase 0 (Run 0 injection pilot) and the five verification sweeps already dispatched here.
