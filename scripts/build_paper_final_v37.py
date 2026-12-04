#!/usr/bin/env python3
"""Part 2 builder: regenerate paper/macros.tex, Tables 1-4, Appendix Tables A1-A3,
and the machine-readable table CSVs from frozen inputs only.

Inputs (read-only):
  results/v37/                      locked v3.7 deliverable (Actions run 47267449760)
  results/validation_v37_stress/    stress audit (Actions run 47367107582)

The only change relative to the locked v3.7 numbers is the |Pdot|_95 column,
which is replaced by the dense 2001-point profile-likelihood bound
(dense_ul95_exact, Delta NLL = 0.5 chi2_{1,0.95}) from
profile_pdot_constant_check.csv.  No dynesty or celerite2 model is refit.
"""
from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import beta, chi2, norm

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_and_build_v37_paper as B  # noqa: E402  (v3.7 Gate 4 builder, reused)

STRESS = ROOT / "results" / "validation_v37_stress"
PAPER = ROOT / "paper"
TABLES = PAPER / "tables"
MRT = ROOT / "results" / "paper_tables_mrt"

V37_RUN = "47267449760"
STRESS_RUN = "47367107582"

DIGITS = dict(zip("0123456789", ["Zero", "One", "Two", "Three", "Four",
                                 "Five", "Six", "Seven", "Eight", "Nine"]))

# Expected column specs of all seven deluxetable* environments.
SPECS = {
    "tab1_sample": "llrrrrrrrrll",
    "tab2_ladder": "lrrrrcrcrl",
    "tab3_drift_ep": "lrrrrrrrrrr",
    "tab4_tess": "lrrrrlrrrrcc",
    "tabA1_period_window": "llrrrcrcr",
    "tabA2_stress_grid": "lrcrrrrrr",
    "tabA3_alt_models": "lrrrrrrrrr",
}


# ----------------------------------------------------------------- helpers
def macro_name(canon: str) -> str:
    """'IRAS04296+3429' -> 'IrasZeroFourTwoNineSix'; 'AFGL2688' -> 'AfglTwoSixEightEight'."""
    m = re.match(r"([A-Z]+)(Z?)(\d+)", canon)
    prefix, z, digits = m.group(1), m.group(2), m.group(3)
    if prefix.endswith("Z") and not z:
        prefix, z = prefix[:-1], "Z"
    return prefix.capitalize() + z + "".join(DIGITS[c] for c in digits[:5])


def cp(k: int, n: int) -> tuple[float, float]:
    """Exact two-sided 95% Clopper-Pearson interval."""
    lo = 0.0 if k == 0 else float(beta.ppf(0.025, k, n - k + 1))
    hi = 1.0 if k == n else float(beta.ppf(0.975, k + 1, n - k))
    return lo, hi


def cp_one_sided_upper(k: int, n: int) -> float:
    return 1.0 if k == n else float(beta.ppf(0.95, k + 1, n - k))


def cp_one_sided_lower(k: int, n: int) -> float:
    return 0.0 if k == 0 else float(beta.ppf(0.05, k, n - k + 1))


def pct(x: float, n: int = 1) -> str:
    return f"{100.0 * x:.{n}f}"


def sci(x: float, n: int = 1) -> str:
    """Math-mode scientific notation, e.g. 3.1\\times10^{-11}."""
    e = int(math.floor(math.log10(abs(x))))
    m = x / 10 ** e
    if round(m, n) >= 10:
        m, e = m / 10, e + 1
    return f"{m:.{n}f}\\times10^{{{e}}}"


def f(x: float, n: int, sign: bool = False) -> str:
    """Plain number for use inside math mode (ASCII minus is fine there)."""
    return f"{x:{'+' if sign else ''}.{n}f}"


def num(x, n=1, sign=False):
    return B.num(x, n, sign)


# ------------------------------------------------------------------ loading
def load_all():
    d = B.load()
    s = {
        "pdot": pd.read_csv(STRESS / "profile_pdot_constant_check.csv"),
        "win": pd.read_csv(STRESS / "period_window_audit.csv"),
        "calib": pd.read_csv(STRESS / "expanded_calibration.csv"),
        "calsum": pd.read_csv(STRESS / "expanded_calibration_summary.csv"),
        "alt": pd.read_csv(STRESS / "alt_models_osc6.csv"),
        "corr": pd.read_csv(STRESS / "correlations_v37.csv"),
        "eq1": json.loads((STRESS / "audit1_eq1_errors.json").read_text(encoding="utf-8")),
        "eq2": json.loads((STRESS / "audit1_eq2_errors.json").read_text(encoding="utf-8")),
    }
    return d, s


def apply_dense_pdot(d, s):
    """Return a copy of the data bundle whose pdot_ul95_dpyr is the dense bound.

    The locked coarse-grid value is kept in column pdot_ul95_grid121.
    """
    cool = d["cool"].copy()
    dense = s["pdot"].set_index("canon")
    cool["pdot_ul95_grid121"] = cool["pdot_ul95_dpyr"]
    # Sanity: the frozen check reproduces the locked coarse-grid value exactly.
    grid = cool["canon"].map(dense["grid_ul95_v37"])
    assert np.allclose(grid, cool["pdot_ul95_grid121"], atol=1e-12, rtol=0)
    cool["pdot_ul95_dpyr"] = cool["canon"].map(dense["dense_ul95_exact"]).astype(float)
    cool["pdot_lo95_dense"] = cool["canon"].map(dense["dense_lo_v37"]).astype(float)
    cool["pdot_hi95_dense"] = cool["canon"].map(dense["dense_hi_v37"]).astype(float)
    cool["pdot_mle_dpyr"] = cool["canon"].map(dense["pdot_mle_dpyr"]).astype(float)
    assert cool["pdot_ul95_dpyr"].notna().all()
    out = dict(d)
    out["cool"] = cool
    return out


# ------------------------------------------------------------------ macros
CALIB_KEYS = {
    "low_amp_A003_M1": "LowAmp",
    "ratio_102_M1": "TightDoublet",
    "ratio_112_M1": "WideDoublet",
    "outliers_unclipped": "OutUnclip",
    "outliers_clip3sig": "OutClip",
    "harmonic_cubic_linear": "HarmLin",
    "harmonic_cubic_spline500": "HarmSpl",
}


def compute_new_macros(d, s):
    cool, inj = d["cool"], d["inj"]
    mac = {}

    # --- primary 558-pair calibration: exact Clopper-Pearson bounds
    m2inj = inj[inj.truth == "M2"]
    crit = max(5.0, float(np.percentile(m2inj.dlnz, 99.0)))
    m1 = inj[inj.truth == "M1"]
    m3 = inj[inj.truth == "M3"]
    k_fp, n_fp = int((m2inj.dlnz >= crit).sum()), len(m2inj)
    k_tp, n_tp = int((m1.dlnz >= crit).sum()), len(m1)
    k_m3, n_m3 = int((m3.dlnz >= crit).sum()), len(m3)
    lo, hi = cp(k_fp, n_fp)
    mac.update(CalibFPRk=k_fp, CalibFPRn=n_fp, CalibFPRLo=pct(lo), CalibFPRHi=pct(hi),
               CalibFPRHiOneSided=pct(cp_one_sided_upper(k_fp, n_fp)))
    lo, hi = cp(k_tp, n_tp)
    mac.update(CalibTPRk=k_tp, CalibTPRn=n_tp, CalibTPRLo=pct(lo), CalibTPRHi=pct(hi),
               CalibTPRLoOneSided=pct(cp_one_sided_lower(k_tp, n_tp)))
    lo, hi = cp(k_m3, n_m3)
    mac.update(CalibMThreek=k_m3, CalibMThreen=n_m3, CalibMThreeLo=pct(lo), CalibMThreeHi=pct(hi))

    # --- Audit 1: likelihood verification against dense Cholesky
    mac["LikeEqOneMaxErr"] = sci(max(s["eq1"].values()))
    mac["LikeEqTwoMaxErr"] = sci(max(v for grp in s["eq2"].values() for v in grp.values()))

    # --- dense |Pdot|_95 profile bounds
    thr = 0.5 * float(chi2.ppf(0.95, 1))
    thr1 = 0.5 * float(norm.ppf(0.95)) ** 2
    mac.update(DriftDeltaNLL=f(thr, 4), DriftDeltaNLLOneSided=f(thr1, 4),
               DriftNDense=2001, DriftNCoarse=121, DriftDenseStep=f(4.0 / 2000, 3),
               NDriftBelowTPGrid=int((cool.pdot_ul95_grid121 < 0.6).sum()))
    rel = (cool.pdot_ul95_dpyr - cool.pdot_ul95_grid121) / cool.pdot_ul95_grid121
    coarse_ratio = (2.0 / 1e-5) ** (1.0 / 59.0)  # v3.7 grid: geomspace(2, 1e-5, 60) per sign
    mac.update(DriftQuantMaxPct=f"{100 * rel.abs().max():.0f}",
               DriftCoarseStepPct=f"{100 * (coarse_ratio - 1):.0f}")
    # Oscillatory shells whose Q stays resolved under every tested period window
    # (IRAS 04296+3429 becomes a lower limit in Audit 2; Table A1).
    m2 = cool.oscillatory_vs_M4.astype(bool) & cool.resolved_Q.astype(bool)
    win_unres = set(s["win"].loc[s["win"].Q_95 > s["win"].canon.map(cool.set_index("canon").Q_res),
                                 "canon"])
    robust_q = cool[m2 & ~cool.canon.isin(win_unres)]
    mac.update(NOscResolvedRobust=len(robust_q),
               OscQMaxWindowRobust=f"{robust_q.Q_50.max():.2f}")
    for _, r in cool.iterrows():
        nm = macro_name(r.canon)
        mac[f"PdotUL{nm}"] = f(r.pdot_ul95_dpyr, 3)
        mac[f"PdotGrid{nm}"] = f(r.pdot_ul95_grid121, 3)
        mac[f"PdotMLE{nm}"] = f(abs(r.pdot_mle_dpyr), 3)

    # --- Audit 2: period-window and unguided Occam validation
    w = s["win"].set_index(["canon", "config"])
    qres = cool.set_index("canon").Q_res
    locked = cool.set_index("canon")
    a = w.loc[("IRAS04296+3429", "unguided_wide")]
    b = w.loc[("IRAS04296+3429", "base_pm3")]
    shifts = [w.loc[("IRAS04296+3429", c), "shift_lnz_M2_norm15_250_vs_base"]
              for c in ("wide_pm15", "offset_m5", "unguided_wide")]
    mac.update(
        WinAPOneSeed=f(b.p1_seed, 2), WinAPTwoSeed=f(b.p2_seed, 2),
        WinAPOneUnguided=f(a.P1_50, 1),
        WinAMassOutside=pct(1.0 - a.frac_P1_in_base_pm3, 2),
        WinADlnZBase=f(b.dlnz_M2_M4_norm15_250, 2),
        WinADlnZUnguided=f(a.dlnz_M2_M4_norm15_250, 2),
        WinALnZShiftMin=f(min(shifts), 2), WinALnZShiftMax=f(max(shifts), 2),
        WinALnZShiftUnguided=f(a.shift_lnz_M2_norm15_250_vs_base, 2),
        WinAQUnguided=f(a.Q_50, 2), WinAQNinetyFiveUnguided=f(a.Q_95, 2),
        WinAQRes=f(qres["IRAS04296+3429"], 2), WinAQResOne=f(qres["IRAS04296+3429"], 1),
        WinAQLocked=f(locked.loc["IRAS04296+3429", "Q_50"], 2),
        WinAQNinetyFiveLocked=f(locked.loc["IRAS04296+3429", "Q_95"], 2),
    )
    g = w.loc[("IRAS22272+5435", "unguided_wide")]
    gb = w.loc[("IRAS22272+5435", "base_pm3")]
    mac.update(WinBOccamDiff=f(g.shift_lnz_M2_norm15_250_vs_base, 2),
               WinBDlnZBase=f(gb.dlnz_M2_M4_norm15_250, 2),
               WinBDlnZUnguided=f(g.dlnz_M2_M4_norm15_250, 2))
    c = w.xs("IRAS05341+0852", level="canon")
    mac.update(WinCDlnZMax=f(c.dlnz_M2_M4_norm15_250.max(), 2),
               WinCDlnZOneTwoMax=f(c.dlnz_M1_M2.max(), 2))
    mac["WinMinESS"] = int(round(s["win"].min_ess.min()))
    mac["WinNFits"] = int(s["win"][["lnz_M1", "lnz_M2", "lnz_M4"]].notna().to_numpy().sum())

    # --- Audit 3: expanded injection grid
    cs = s["calsum"][s["calsum"].window == "POOLED"].set_index("subregime")
    for sub, key in CALIB_KEYS.items():
        r = cs.loc[sub]
        k, n = int(r.k), int(r.n)
        lo, hi = cp(k, n)
        mac.update({f"Stress{key}K": k, f"Stress{key}N": n, f"Stress{key}Pct": pct(k / n),
                    f"Stress{key}Lo": pct(lo), f"Stress{key}Hi": pct(hi)})
    for sub, key in (("harmonic_cubic_linear", "HarmLin"), ("harmonic_cubic_spline500", "HarmSpl")):
        r = cs.loc[sub]
        k, n = int(r.false_M2_k), int(r.n)
        lo, hi = cp(k, n)
        mac.update({f"Stress{key}FalseK": k, f"Stress{key}FalseLo": pct(lo),
                    f"Stress{key}FalseHi": pct(hi)})
    e = s["calib"]
    m1t = e[e.truth == "M1"]
    k, n = int((m1t.dlnz_M1_M2 <= -5).sum()), len(m1t)
    # The unclipped and clip3sig outlier rows fit the same 30 light curves (clip3sig is
    # applied to the unclipped curve), so the bound uses unique realizations only.
    m1u = m1t[m1t.subregime != "outliers_clip3sig"]
    ku, nu = int((m1u.dlnz_M1_M2 <= -5).sum()), len(m1u)
    mac.update(StressFalseMTwoK=k, StressFalseMTwoN=n,
               StressFalseMTwoUniqK=ku, StressFalseMTwoUniqN=nu,
               StressFalseMTwoUniqHi=pct(cp(ku, nu)[1]))
    m2t = e[e.truth.str.startswith("M2")]
    k, n = int((m2t.dlnz_M1_M2 >= 5).sum()), len(m2t)
    mac.update(StressFalseMOneK=k, StressFalseMOneN=n, StressFalseMOneHi=pct(cp(k, n)[1]))
    ap = e[e.subregime.str.startswith("aperiodic")]
    k, n = int((ap.dlnz_M2_M4 >= 5).sum()), len(ap)
    hits_a = ap[ap.window == "IRAS 04296+3429"]
    mac.update(StressAperK=k, StressAperN=n, StressAperHi=pct(cp(k, n)[1]),
               StressAperMax=f(ap.dlnz_M2_M4.max(), 2),
               StressAperHitsA=int(hits_a.hit_maxcall.sum()), StressAperHitsAN=len(hits_a),
               StressMaxcallInj="120{,}000", StressNReal=len(e))
    hs = e[e.subregime == "harmonic_cubic_spline500"]
    hs_false = hs[hs.dlnz_M1_M2 <= -5]
    qmed = hs.groupby("window").Q_50.median()
    mac.update(StressHarmSplQMin=f(qmed.min(), 1), StressHarmSplQMax=f(qmed.max(), 1),
               StressHarmSplQUnres=int((hs_false.Q_95 > hs_false.Q_res).sum()),
               StressHarmSplQUnresN=len(hs_false))

    # --- Audit 4: alternative red-noise kernels and 3-mode comparator
    alt = s["alt"]
    three = alt.dlnz_M1_3mode_M2
    mat = alt.set_index("canon").dlnz_M2_M4_Mat52
    robust = mat[mat >= 5]
    mac.update(
        AltThreeModeLeast=f(three.max(), 1), AltThreeModeMost=f(three.min(), 1),
        AltOUMin=f(alt.dlnz_M2_M4_OU.min(), 1), AltOUMax=f(alt.dlnz_M2_M4_OU.max(), 1),
        AltMatRobustN=len(robust), AltMatRobustMin=f(robust.min(), 2),
        AltMatRobustMinOne=f(robust.min(), 1),
        AltMatIrasTTST=f(mat["IRAS22272+5435"], 2), AltMatAfgl=f(mat["AFGL2688"], 2),
        AltMatIrasTTSTBF=int(np.floor(np.exp(mat["IRAS22272+5435"]) + 0.5)),
        AltMatAfglBF=int(np.floor(np.exp(mat["AFGL2688"]) + 0.5)),
        AltMinESS=int(round(alt.min_ess.min())),
    )

    # --- Audit 5: exact Kendall tau
    cr = s["corr"].set_index(["subset", "y_var", "x_var"])

    def kt(subset, y, x):
        r = cr.loc[(subset, y, x)]
        return float(r.kendall_tau), float(r.kendall_p), int(r.n_valid)

    t, p, n = kt("all_12_cool", "sigma_50", "P_1")
    mac.update(KenSigAllTau=f(t, 3, True), KenSigAllP=sci(p), KenSigAllN=n)
    t, p, n = kt("oscillatory_6", "sigma_50", "P_1")
    mac.update(KenSigOscTau=f(t, 3, True), KenSigOscP=f(p, 3), KenSigOscN=n)
    t, p, n = kt("resolved_osc_5", "sigma_50", "P_1")
    mac.update(KenSigResTau=f(t, 3, True), KenSigResP=f(p, 3), KenSigResN=n)
    t, p, n = kt("all_12_cool", "Q_50", "P_1")
    mac.update(KenQAllTau=f(t, 3, True), KenQAllP=f(p, 3))
    qrows = s["corr"][(s["corr"].y_var == "Q_50")
                      & s["corr"].subset.isin(["oscillatory_6", "resolved_osc_5"])]
    mac["KenQOscMinP"] = f(qrows.kendall_p.min(), 2)
    mac["KenNTests"] = len(s["corr"])
    return mac


def write_macros(mac):
    lines = [
        f"% Programmatically regenerated by scripts/build_paper_final_v37.py",
        f"% Sources: results/v37/ (locked v3.7, Actions run {V37_RUN}) and",
        f"%          results/validation_v37_stress/ (stress audit, Actions run {STRESS_RUN}).",
        "% |Pdot|_95 macros use the dense 2001-point profile grid. Do not hand-edit.",
    ]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in mac.items()]
    (PAPER / "macros.tex").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


# ----------------------------------------------------------- table patches
TAB3_COMMENT = (
    "\\tablecomments{Column $|\\dot{P}|_{95}$ is the 95\\% profile-likelihood bound on linear "
    "period drift: the two-sided likelihood-ratio interval "
    "($\\Delta\\mathrm{NLL} = \\frac{1}{2}\\chi^2_{1,0.95} = \\DriftDeltaNLL$) is evaluated over signed "
    "$\\dot{P} \\in [-2, +2]\\ \\mathrm{d\\ yr}^{-1}$ on a uniform \\DriftNDense-point grid "
    "(step \\DriftDenseStep~d~yr$^{-1}$, refined from the initial \\DriftNCoarse-point logarithmic grid of "
    "the locked v3.7 run), and $|\\dot{P}|_{95} = \\max(|\\dot{P}_{\\rm lo}|, |\\dot{P}_{\\rm hi}|)$. Each "
    "interval endpoint carries 97.5\\% one-sided coverage, so the bound is conservative relative to a "
    "one-sided 95\\% limit ($\\Delta\\mathrm{NLL} = \\DriftDeltaNLLOneSided$). $\\dot{P}_{\\rm LK}$ and LK "
    "S/N report the Lombard--Koen epoch-difference regression slope and its signal-to-noise ratio. "
    "Columns EP$_{\\epsilon/P}$ list the 99th-percentile spurious $|\\dot{P}|$ floor induced solely by "
    "cycle-to-cycle random-walk period jitter of fractional amplitude $\\epsilon/P$ on each star's exact "
    "timestamps (50 Monte Carlo realizations per grid point). Zero targets clear the secular-drift "
    "detection gate.}"
)

TAB2_NOTE_B = (
    " $^{\\rm b}$Locked $\\pm 3\\%$ period window around the GLS seed $P_1 = \\WinAPOneSeed$~d. "
    "With a $\\pm 15\\%$ or unguided $[25, 200]$~d window the $M_2$ posterior moves to the near-equal "
    "$\\WinAPOneUnguided$~d mode, $\\Delta\\ln Z_{M_2-M_4}$ rises to $+\\WinADlnZUnguided$, and "
    "$Q_{95} = \\WinAQNinetyFiveUnguided > Q_{\\rm res}$, so $Q$ becomes a lower limit "
    "(Section~\\ref{sec:osc_vs_rn}; Table~\\ref{tab:a1})."
)


def patch_tab2():
    p = TABLES / "tab2_ladder.tex"
    text = p.read_text(encoding="utf-8")
    old = "Oscillatory SHO \\\\"
    lines = text.splitlines()
    hits = [i for i, ln in enumerate(lines) if ln.startswith("IRAS 04296+3429 &") and ln.endswith(old)]
    assert len(hits) == 1
    lines[hits[0]] = lines[hits[0]][: -len(old)] + "Oscillatory SHO$^{\\rm b}$ \\\\"
    text = "\n".join(lines) + "\n"
    anchor = "Parameter $s_b$ denotes"
    assert anchor in text
    text = text.replace(anchor, TAB2_NOTE_B.strip() + " " + anchor, 1)
    p.write_text(text, encoding="utf-8", newline="\n")


def patch_tab3():
    p = TABLES / "tab3_drift_ep.tex"
    text = p.read_text(encoding="utf-8")
    text = re.sub(r"\\tablecomments\{.*?\}\n\\end\{deluxetable\*\}",
                  lambda _m: TAB3_COMMENT + "\n\\end{deluxetable*}", text, flags=re.S)
    assert "DriftNDense" in text
    p.write_text(text, encoding="utf-8", newline="\n")


# ---------------------------------------------------------- appendix tables
def deluxe(name, spec, caption, label, head1, head2, rows, comment, size="footnotesize"):
    out = [f"\\begin{{deluxetable*}}{{{spec}}}",
           f"\\tablecaption{{{caption}\\label{{{label}}}}}",
           "\\tablewidth{0pt}",
           f"\\tabletypesize{{\\{size}}}",
           "\\tablehead{",
           " & ".join(f"\\colhead{{{h}}}" for h in head1) + " \\\\",
           " & ".join(f"\\colhead{{{h}}}" for h in head2),
           "}",
           "\\startdata"]
    out += rows
    out += ["\\enddata", f"\\tablecomments{{{comment}}}", "\\end{deluxetable*}"]
    (TABLES / f"{name}.tex").write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


CONFIG_LABEL = {
    "base_pm3": "$\\pm3\\%$ (locked)",
    "wide_pm15": "$\\pm15\\%$",
    "offset_p5": "$\\pm10\\%$ at $1.05\\,P_1$",
    "offset_m5": "$\\pm10\\%$ at $0.95\\,P_1$",
    "unguided_wide": "Unguided",
}
CONFIG_ORDER = list(CONFIG_LABEL)


def build_tab_a1(s):
    w = s["win"].copy()
    order = ["IRAS04296+3429", "IRAS22272+5435", "IRAS05341+0852"]
    rows, mrt = [], []
    for ci, canon in enumerate(order):
        sub = w[w.canon == canon].set_index("config").loc[CONFIG_ORDER]
        for j, (cfg, r) in enumerate(sub.iterrows()):
            name = B.pretty(canon) if j == 0 else ""
            rows.append(" & ".join([
                name, CONFIG_LABEL[cfg],
                num(r.dlnz_M1_M2, 2, True),
                num(r.dlnz_M2_M4_norm15_250, 2, True),
                num(r.shift_lnz_M2_norm15_250_vs_base, 2, True),
                f"{r.P1_50:.2f} [{r.P1_025:.2f}, {r.P1_975:.2f}]",
                f"{r.frac_P1_in_base_pm3:.4f}",
                f"{r.Q_50:.2f} [{r.Q_025:.2f}, {r.Q_95:.2f}]",
                str(int(round(r.min_ess))),
            ]) + " \\\\")
            mrt.append({
                "target": r.target, "config": cfg, "P1_window_lo_d": r.p1_lo, "P1_window_hi_d": r.p1_hi,
                "dlnZ_M1_M2": r.dlnz_M1_M2, "dlnZ_M2_M4_norm": r.dlnz_M2_M4_norm15_250,
                "shift_lnZ_M2_norm": r.shift_lnz_M2_norm15_250_vs_base,
                "P1_50_d": r.P1_50, "P1_025_d": r.P1_025, "P1_975_d": r.P1_975,
                "frac_P1_in_base_pm3": r.frac_P1_in_base_pm3,
                "Q_50": r.Q_50, "Q_025": r.Q_025, "Q_95": r.Q_95, "sigma_50_mag": r.sigma_50,
                "min_ess": r.min_ess, "hit_maxcall": r.hit_maxcall,
            })
        if ci < len(order) - 1:
            rows.append("\\hline")
    deluxe(
        "tabA1_period_window", SPECS["tabA1_period_window"],
        "Period-Window and Unguided Occam Validation (Audit 2)", "tab:a1",
        ["Target", "$P_1$ window", "$\\Delta\\ln Z$", "$\\Delta\\ln Z^{\\rm norm}$",
         "$\\delta\\ln Z_{M_2}^{\\rm norm}$", "$P_{1,50}$ [95\\% CI]", "$f_{\\pm3\\%}$",
         "$Q_{50}$ [$Q_{025}, Q_{95}$]", "$\\mathrm{ESS}_{\\min}$"],
        ["", "", "($M_1-M_2$)", "($M_2-M_4$)", "", "(d)", "", "", ""],
        rows,
        "Each star is refit under five $P_1$ (and $P_2$) prior windows with the locked v3.7 likelihoods "
        f"(\\WinNFits{{}} nested-sampling fits, zero \\texttt{{maxcall}} truncations, $\\mathrm{{ESS}}_{{\\min}} \\ge \\WinMinESS$). "
        "Shifted windows span $\\pm 10\\%$ around $1.05$ or $0.95$ times the GLS seed, with $P_2$ kept in its "
        "locked window. The unguided run uses $P_1, P_2 \\in [25, 200]$~d, $n_{\\rm live} = 350$, and no "
        "analytic Occam term, and refits $M_1$ only for IRAS~04296+3429 and IRAS~05341+0852. "
        "$\\Delta\\ln Z^{\\rm norm}$ and "
        "$\\delta\\ln Z_{M_2}^{\\rm norm}$ (the change in $\\ln Z_{M_2}$ relative to the locked window) are "
        "renormalized to the $[15, 250]$~d prior of the main analysis. $f_{\\pm3\\%}$ is the $M_2$ posterior "
        "fraction of $P_1$ inside the locked window. Here $Q_{025}$ and $Q_{95}$ are the 2.5th and 95th "
        "posterior percentiles, as in Table~\\ref{tab:cool_bayes}. The $\\pm 3\\%$ rows are independent "
        "re-runs of the locked configuration and differ from Table~\\ref{tab:cool_bayes} only by "
        "nested-sampling scatter.",
        size="scriptsize",
    )
    return pd.DataFrame(mrt)


A2_ROWS = [
    ("low_amp_A003_M1", "Low amp., $M_1$", "M1 rec.", "fM2"),
    ("low_amp_A003_M2_Q2", "Low amp., $M_2$ ($Q=2$)", "False $M_1$", "osc"),
    ("low_amp_A003_M2_Q5", "Low amp., $M_2$ ($Q=5$)", "False $M_1$", "osc"),
    ("ratio_102_M1", "$P_2/P_1 = 1.02$, $M_1$", "M1 rec.", "fM2"),
    ("ratio_102_M2_Q2", "$P_2/P_1 = 1.02$, $M_2$ ($Q=2$)", "False $M_1$", "osc"),
    ("ratio_112_M1", "$P_2/P_1 = 1.12$, $M_1$", "M1 rec.", "fM2"),
    ("ratio_112_M2_Q2", "$P_2/P_1 = 1.12$, $M_2$ ($Q=2$)", "False $M_1$", "osc"),
    ("outliers_unclipped", r"5\% $4\sigma$ outliers, raw", "M1 rec.", "fM2"),
    ("outliers_clip3sig", r"5\% $4\sigma$ outliers, \texttt{clip3sig}", "M1 rec.", "fM2"),
    ("aperiodic_RealTerm_OU", "OU null", "False osc.", "m4"),
    ("aperiodic_SHO_Q035", "SHO null ($Q=0.35$)", "False osc.", "m4"),
    ("harmonic_cubic_linear", r"Harm.\ + cubic, \texttt{linear}", "M1 rec.", "fM2"),
    ("harmonic_cubic_spline500", r"Harm.\ + cubic, \texttt{spline500}", "M1 rec.", "fM2"),
]


def build_tab_a2(s):
    cs = s["calsum"][s["calsum"].window == "POOLED"].set_index("subregime")
    rows, mrt = [], []
    for sub, label, metric, sec in A2_ROWS:
        r = cs.loc[sub]
        k, n = int(r.k), int(r.n)
        lo, hi = cp(k, n)
        if sec == "fM2":
            sk = int(r.false_M2_k)
            sec_tex = f"{sk}/{n}$^{{\\rm a}}$"
        elif sec == "osc":
            sk = int(r.osc_M2_vs_M4_k)
            sec_tex = f"{sk}/{n}$^{{\\rm b}}$"
        else:
            sk = int(r.aperiodic_M4_win_k)
            sec_tex = f"{sk}/{n}$^{{\\rm c}}$"
        rows.append(" & ".join([
            label, f"{k}/{n}", f"[{pct(lo)}, {pct(hi)}]",
            num(r.dlnz_M1_M2_med, 1, True) if pd.notna(r.dlnz_M1_M2_med) else "\\nodata",
            num(r.dlnz_M2_M4_med, 1, True) if pd.notna(r.dlnz_M2_M4_med) else "\\nodata",
            f"{r.Q50_med:.2f}", sec_tex, str(int(round(r.min_ess))), str(int(r.n_hit_maxcall)),
        ]) + " \\\\")
        mrt.append({
            "subregime": sub, "metric": r.metric, "k": k, "n": n, "rate": k / n,
            "cp95_lo": lo, "cp95_hi": hi,
            "med_dlnZ_M1_M2": r.dlnz_M1_M2_med, "med_dlnZ_M2_M4": r.dlnz_M2_M4_med,
            "med_Q_50": r.Q50_med,
            "secondary_metric": {"fM2": "false_M2_dlnZ_M1_M2_le_-5",
                                 "osc": "M2_vs_M4_dlnZ_ge_5",
                                 "m4": "M4_wins_dlnZ_M2_M4_le_-5"}[sec],
            "secondary_k": sk, "min_ess": r.min_ess, "n_hit_maxcall": int(r.n_hit_maxcall),
        })
    deluxe(
        "tabA2_stress_grid", SPECS["tabA2_stress_grid"],
        "Expanded Injection-Recovery and Misspecification Grid (Audit 3)", "tab:a2",
        ["Regime", "$k/n$", "95\\% CI", "Med.\\ $\\Delta\\ln Z$", "Med.\\ $\\Delta\\ln Z$",
         "Med.\\ $Q_{50}$", "Secondary", "$\\mathrm{ESS}_{\\min}$", "$N_{\\rm maxcall}$"],
        ["", "", "(\\%)", "($M_1-M_2$)", "($M_2-M_4$)", "", "$k/n$", "", ""],
        rows,
        f"\\StressNReal{{}} realizations, pooled over the IRAS~07134+1005 (9.31~yr) and IRAS~04296+3429 "
        "(16.96~yr) cadences, with exact two-sided 95\\% Clopper--Pearson intervals. The primary count $k/n$ "
        "is the number of fits with $\\Delta\\ln Z_{M_1-M_2} \\ge 5$: recoveries for injected coherent doublets "
        "($M_1$ and harmonic + cubic rows) and false $M_1$ preferences for injected $M_2$ oscillators. For the "
        "Ornstein--Uhlenbeck (\\texttt{RealTerm}) and overdamped SHO nulls it is the number of false "
        "oscillation detections ($\\Delta\\ln Z_{M_2-M_4} \\ge 5$). Low-amplitude rows use $A = 0.03$~mag. "
        "Harmonic + cubic injections add a 20\\% second harmonic and a 0.10~mag cubic trend to a coherent doublet. "
        "$^{\\rm a}$False $M_2$ ($\\Delta\\ln Z_{M_1-M_2} \\le -5$). "
        "$^{\\rm b}$Oscillation detected ($\\Delta\\ln Z_{M_2-M_4} \\ge 5$). "
        "$^{\\rm c}$Aperiodic model preferred ($\\Delta\\ln Z_{M_2-M_4} \\le -5$). "
        "$N_{\\rm maxcall}$ counts fits that reached the injection call ceiling "
        "(\\StressMaxcallInj{} evaluations); real-star fits use $2.5 \\times 10^6$ and never reached it.",
    )
    return pd.DataFrame(mrt)


def build_tab_a3(s):
    alt = s["alt"]
    dense = alt.dropna(subset=["dlnz_M2_M4_Mat52_dense"])
    dense_diff = float((dense.dlnz_M2_M4_Mat52 - dense.dlnz_M2_M4_Mat52_dense).abs().max())
    dense_names = " and ".join(B.pretty(c).replace(" ", "~") for c in dense.canon)
    rows, mrt = [], []
    for _, r in alt.iterrows():
        mat = num(r.dlnz_M2_M4_Mat52, 2, True)
        rows.append(" & ".join([
            B.pretty(r.canon), str(int(r.n_obs)), f"{r.p3_seed:.2f}", f"{r.amp3_gls:.4f}",
            num(r.dlnz_M1_M2_locked, 2, True), num(r.dlnz_M1_3mode_M2, 2, True),
            num(r.dlnz_M2_M4_locked, 2, True), num(r.dlnz_M2_M4_OU, 2, True), mat,
            str(int(round(r.min_ess))),
        ]) + " \\\\")
        mrt.append({k: r[k] for k in (
            "target", "n_obs", "p3_seed", "amp3_gls", "dlnz_M1_M2_locked", "dlnz_M1_3mode_M2",
            "dlnz_M1_3mode_vs_M1", "dlnz_M2_M4_locked", "dlnz_M2_M4_OU", "dlnz_M2_M4_Mat52",
            "dlnz_M2_M4_Mat52_dense", "min_ess", "hit_maxcall")})
    deluxe(
        "tabA3_alt_models", SPECS["tabA3_alt_models"],
        "Three-Mode Stationary and Alternative Red-Noise Comparators for the Six Oscillatory Shells (Audit 4)",
        "tab:a3",
        ["Target", "$N_{\\rm obs}$", "$P_3$", "$A_3$", "$\\Delta\\ln Z$", "$\\Delta\\ln Z$",
         "$\\Delta\\ln Z$", "$\\Delta\\ln Z$", "$\\Delta\\ln Z$", "$\\mathrm{ESS}_{\\min}$"],
        ["", "", "(d)", "(mag)", "($M_1-M_2$)", "($M_{1,3}-M_2$)", "($M_2-M_4$)",
         "($M_2-M_{4,\\rm OU}$)", "($M_2-M_{4,5/2}$)", ""],
        rows,
        "$M_{1,3}$ adds a third coherent sinusoid at the next GLS pre-whitened period $P_3$ (amplitude "
        "$A_3$) with the analytic Occam correction for the extra period. $M_{4,\\rm OU}$ is an exact "
        "Ornstein--Uhlenbeck kernel (\\texttt{celerite2} \\texttt{RealTerm}, PSD $\\propto \\omega^{-2}$) and "
        "$M_{4,5/2}$ an exact Mat\\'ern-5/2 kernel (PSD $\\propto \\omega^{-6}$); the locked $M_1$ and $M_4$ "
        "columns are taken directly from the locked v3.7 run (Table~\\ref{tab:cool_bayes}). A dense-Cholesky evaluation of $M_{4,5/2}$ agrees with the "
        f"$\\mathcal{{O}}(N)$ result to within {dense_diff:.2f} nats for {dense_names}. All fits converged "
        f"without \\texttt{{maxcall}} truncation ($\\mathrm{{ESS}}_{{\\min}} \\ge \\AltMinESS$).",
    )
    return pd.DataFrame(mrt)


# --------------------------------------------------------- MRT CSV export
# LF line endings and 12 significant figures make the CSVs byte-identical
# across platforms and pandas versions (pandas 3 changed the shortest
# round-trip float repr in the last digit).
CSV_OPTS = {"index": False, "lineterminator": "\n", "float_format": "%.12g"}


def export_mrt(d, a1, a2, a3):
    MRT.mkdir(parents=True, exist_ok=True)
    c, ep, tess = d["cool"], d["ep"], d["tess"]
    t1 = c.sort_values("canon")[["target", "bands", "n_obs", "baseline_yr", "baseline_cycles", "p1",
                                 "p2_over_p1", "teff", "lum", "ruwe", "sed_class", "tier_h2_clean"]]
    t1.to_csv(MRT / "table1_sample.csv", **CSV_OPTS)
    order = np.argsort(-c.dlnz_M2_M4.to_numpy())
    t2 = c.iloc[order][["target", "dlnz_M1_M2", "dlnz_M1AM_M2", "dlnz_M2_M4", "Q_50", "Q_025", "Q_95",
                        "Q_res", "resolved_Q", "sigma_50", "sigma_025", "sigma_975", "s_rc_50", "min_ess",
                        "oscillatory_vs_M4"]]
    t2.to_csv(MRT / "table2_ladder.csv", **CSV_OPTS)
    ep_by = ep.copy()
    ep_by["canon"] = ep_by.target.map(lambda v: re.sub(r"[\s_]+", "", str(v)).upper())
    ep_by["canon"] = ep_by.canon.map(lambda v: "IRAS" + v if v[:1].isdigit() else v)
    t3 = c.sort_values("canon").merge(
        ep_by[["canon", "ep_0.0020", "ep_0.0050", "ep_0.0136", "ep_0.0200"]], on="canon", how="left")
    t3 = t3[["target", "p1", "baseline_yr", "dlnz_M3_M2", "pdot_mle_dpyr", "pdot_lo95_dense",
             "pdot_hi95_dense", "pdot_ul95_dpyr", "pdot_ul95_grid121", "lk_slope_dpyr", "lk_snr",
             "ep_0.0020", "ep_0.0050", "ep_0.0136", "ep_0.0200"]]
    t3 = t3.rename(columns={"pdot_ul95_dpyr": "pdot_ul95_dense2001_dpyr",
                            "pdot_ul95_grid121": "pdot_ul95_grid121_locked_dpyr"})
    t3.to_csv(MRT / "table3_drift_ep.csv", **CSV_OPTS)
    t4 = tess.sort_values("target")[["target", "teff", "n_sectors", "n_cadences", "baseline_d",
                                      "crowdsap_status", "peak_period_d", "peak_power", "thresh_999",
                                      "amp_ul_999_mmag", "n_sectors_confirm", "detections"]]
    t4.to_csv(MRT / "table4_tess.csv", **CSV_OPTS)
    a1.to_csv(MRT / "tableA1_period_window.csv", **CSV_OPTS)
    a2.to_csv(MRT / "tableA2_stress_grid.csv", **CSV_OPTS)
    a3.to_csv(MRT / "tableA3_alt_models.csv", **CSV_OPTS)
    readme = f"""# Machine-readable tables (paper v3.7 final)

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
- Locked v3.7 pipeline outputs: GitHub Actions run `{V37_RUN}` (`pipeline/kaggle_q1_postagb_pipeline_v37.py`).
- Stress audit (Audits 2-4): GitHub Actions run `{STRESS_RUN}` (`zabdax/postagb-pulsation-audit-compute`, branch `stress-audit-v37`, commit `0aacb8d`).
- Audit 1 dense profile grid: `tests/test_likelihood_math_v37.py::test_profile_pdot_ul95_constant_and_table3_impact`.

Table 3 carries both bounds: `pdot_ul95_dense2001_dpyr` (used in the paper) and
`pdot_ul95_grid121_locked_dpyr` (locked v3.7 121-point grid value, superseded).
Clopper-Pearson intervals in Table A2 are exact two-sided 95% intervals.
"""
    (MRT / "README.md").write_text(readme, encoding="utf-8", newline="\n")


# ----------------------------------------------------------- verification
def verify_tables():
    report = []
    for name, spec in SPECS.items():
        text = (TABLES / f"{name}.tex").read_text(encoding="utf-8")
        found = text.splitlines()[0].split("{", 2)[2].split("}", 1)[0]
        head = text.split("\\tablehead{", 1)[1].split("\\startdata", 1)[0]
        head_rows = [h for h in head.split("\\\\")]
        head_counts = [h.count("\\colhead") for h in head_rows if "\\colhead" in h]
        body = text.split("\\startdata", 1)[1].split("\\enddata", 1)[0]
        rows = [ln for ln in body.splitlines() if ln.strip() and not ln.strip().startswith("\\hline")]
        counts = [len(ln.split(" & ")) for ln in rows]
        ok = (found == spec and all(h == len(spec) for h in head_counts)
              and all(cn == len(spec) for cn in counts))
        report.append((name, len(spec), head_counts, sorted(set(counts)), len(rows), ok))
    return report


def main():
    d, s = load_all()
    print("LOCKED INPUT CHECK:", "PASS" if B.audit_locked_input_completeness(d) else "FAIL")
    dd = apply_dense_pdot(d, s)
    mac = B.compute_macros(dd)
    mac.update(compute_new_macros(dd, s))
    write_macros(mac)
    B.build_tables(dd)
    patch_tab2()
    patch_tab3()
    a1 = build_tab_a1(s)
    a2 = build_tab_a2(s)
    a3 = build_tab_a3(s)
    export_mrt(dd, a1, a2, a3)
    print(f"macros written: {len(mac)}")
    print("NDriftBelowTP:", mac["NDriftBelowTP"], "(grid:", mac["NDriftBelowTPGrid"], ")")
    ok = True
    for name, ncol, heads, counts, nrows, good in verify_tables():
        print(f"{name}: spec={ncol} header={heads} rows={counts} n_rows={nrows} {'PASS' if good else 'FAIL'}")
        ok &= good
    sys.exit(0 if ok else 2)


if __name__ == "__main__":
    main()
