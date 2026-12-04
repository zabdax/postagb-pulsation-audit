#!/usr/bin/env python3
"""Gate 4: audit reference paper files against the frozen v3.7 data and
regenerate macros.tex plus tables tab1..tab4 directly from that data.

Reads ONLY results/v37/ for
numbers.  Reference files under v37/ are used only as formatting templates.
"""
from pathlib import Path
import json
import re
import sys

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DELIV = ROOT / "results" / "v37"
REF = ROOT / "paper" / "templates_v37"
PAPER = ROOT / "paper"
TABLES = PAPER / "tables"
TABLES.mkdir(parents=True, exist_ok=True)


def load():
    r = DELIV / "results"
    c = DELIV / "prepared"
    full = json.loads((r / "cool_sample_full.json").read_text(encoding="utf-8"))
    lcs = {
        p.stem: pd.read_parquet(p)
        for p in sorted((c / "cool_lcs").glob("*.parquet"))
    }
    return {
        "cool": pd.read_csv(r / "cool_sample_results.csv"),
        "full": pd.DataFrame(full),
        "lcs": lcs,
        "inj": pd.read_csv(r / "injection_calibration.csv"),
        "rob": pd.read_csv(r / "robustness_summary.csv"),
        "ep": pd.read_csv(r / "ep_floors_summary.csv"),
        "tess": pd.read_csv(r / "tess_hot_census.csv"),
        "cat": pd.read_csv(c / "master_catalog_enriched.csv"),
    }


def audit_locked_input_completeness(d):
    cool_names = set(d["cool"]["canon"].astype(str))
    full_names = set(d["full"]["canon"].astype(str))
    lcs_names = set(d["lcs"])
    return (
        len(d["full"]) == len(d["cool"]) == 12
        and full_names == cool_names
        and lcs_names == cool_names
    )


def pretty(name):
    s = str(name).strip().replace("_", " ")
    s = re.sub(r"^IRAS([0-9Z])", r"IRAS \1", s, flags=re.I)
    s = re.sub(r"^AFGL([0-9])", r"AFGL \1", s, flags=re.I)
    s = re.sub(r"^BD\+(\d+)\s*(\d+)", r"BD+\1 \2", s)
    s = re.sub(r"^CD-(\d+)\s*(\d+)", r"CD-\1 \2", s)
    s = s.replace("SP2_g", "SP2\\_g").replace("SP2_V", "SP2\\_V")
    return s.replace("-", "$-$")  # typographic minus in designations


def tier(s):
    return str(s).replace("_", "\\_")


def num(x, n=1, sign=False):
    if pd.isna(x):
        return "\\nodata"
    fmt = f"{{:{'+' if sign else ''}.{n}f}}"
    out = fmt.format(float(x))
    return "$-$" + out[1:] if out.startswith("-") else out  # math minus, not hyphen


def nd(x):
    return "\\nodata" if pd.isna(x) else f"{int(round(float(x)))}"


def compute_macros(d):
    c, inj, rob, ep, tess, cat = (d[k] for k in ("cool", "inj", "rob", "ep", "tess", "cat"))
    m2 = c["oscillatory_vs_M4"].astype(bool).to_numpy()
    res = c["resolved_Q"].astype(bool).to_numpy()
    m2inj = inj[inj.truth == "M2"]
    crit = max(5.0, float(np.percentile(m2inj.dlnz, 99.0)))
    base = rob[rob.variant == "linear"].set_index("target").dlnz_M1_M2
    flips = sum(1 for _, r in rob.iterrows()
                if r.variant != "linear" and np.sign(r.dlnz_M1_M2) != np.sign(base.get(r.target, np.nan)))
    def canon_key(s):
        v = re.sub(r"[\s_]+", "", str(s).strip()).upper()
        if v and v[0].isdigit() and ("+" in v or "-" in v):
            v = "IRAS" + v
        return v

    # The drift-floor prose refers specifically to the ten Hrivnak shell
    # benchmarks, excluding the survey-dominated IRAS 20000+3239 light curve
    # and the non-Hrivnak low-luminosity IRAS 21289+5815 target.
    non_m4 = (c["sed_class"] == "shell") & (c["canon"] != "IRAS20000+3239")
    ep_by_canon = ep.copy()
    ep_by_canon["canon"] = ep_by_canon["target"].map(canon_key)
    ep_mid = ep_by_canon.loc[ep_by_canon.canon.isin(c.loc[non_m4, "canon"]), "ep_0.0136"]
    bd = tess[tess.target.str.contains("2491")].iloc[0]

    mac = {
        "NCatalogTotal": len(cat),
        "NKluskaDisc": int((cat.sed_class == "disc").sum()),
        "NCoolTargets": len(c),
        "NCoolShell": int((c.sed_class == "shell").sum()),
        "NCoolRUWEExclude": int((c.ruwe_tier == "Exclude_L").sum()),
        "NCoolRUWEClean": int((c.ruwe_tier != "Exclude_L").sum()),
        "NCloseDoublets": int(((c.p2_over_p1 >= 0.86) & (c.p2_over_p1 <= 1.16)).sum()),
        "NResolvedQ": int(res.sum()),
        "NOscillatoryVsRedNoise": int(m2.sum()),
        "NOscillatoryResolved": int((m2 & res).sum()),
        "NRedNoiseTotal": int((~m2).sum()),
        "NRedNoiseBorder": int(((~m2) & (c.dlnz_M2_M4.abs() < 3)).sum()),
        "NRedNoiseStrong": int(((~m2) & (c.dlnz_M2_M4 <= -5)).sum()),
        "NSHOBeatsAM": int((c.dlnz_M1AM_M2 <= -5).sum()),
        "MinESS": int(round(c.min_ess.min())),
        "MaxESS": int(round(c.min_ess.max())),
        "NHitMaxcall": int(c.any_hit_maxcall.sum()),
        "SigmaMin": f"{c.sigma_50.min():.3f}",
        "SigmaMax": f"{c.sigma_50.max():.3f}",
        "OscSigmaMin": f"{c.loc[m2, 'sigma_50'].min():.3f}",
        "OscSigmaMax": f"{c.loc[m2, 'sigma_50'].max():.3f}",
        "OscQMin": f"{c.loc[m2 & res, 'Q_50'].min():.2f}",
        "OscQMax": f"{c.loc[m2 & res, 'Q_50'].max():.2f}",
        "OscDlnZMFMin": f"{c.loc[m2, 'dlnz_M2_M4'].min():.1f}",
        "OscDlnZMFMax": f"{c.loc[m2, 'dlnz_M2_M4'].max():.1f}",
        "OscDlnZOneTwoMin": f"{abs(c.loc[m2, 'dlnz_M1_M2']).min():.1f}",
        "OscDlnZOneTwoMax": f"{abs(c.loc[m2, 'dlnz_M1_M2']).max():.1f}",
        "OscDlnZAMMin": f"{abs(c.loc[m2, 'dlnz_M1AM_M2']).min():.1f}",
        "OscDlnZAMMax": f"{abs(c.loc[m2, 'dlnz_M1AM_M2']).max():.1f}",
        "BandScaleMin": f"{c.s_rc_50.min():.2f}",
        "BandScaleMax": f"{c.s_rc_50.max():.2f}",
        "BandScaleMed": f"{c.s_rc_50.median():.2f}",
        "NRobVariants": len(rob),
        "NRobFlips": flips,
        "RobClipMedPct": f"{abs(np.median(rob.loc[rob.variant == 'clip3sig', 'delta_sigma_pct'])):.1f}",
        "RobSplineMedPct": f"{abs(np.median(rob.loc[rob.variant == 'spline500', 'delta_sigma_pct'])):.1f}",
        "RobVOnlyMedPct": f"{abs(np.median(rob.loc[rob.variant == 'v_only', 'delta_sigma_pct'])):.1f}",
        "RobSingleBandMedPct": f"{abs(np.median(rob.loc[rob.variant == 'single_band', 'delta_sigma_pct'])):.1f}",
        "NInjPairs": len(inj),
        "NInjFits": 2 * len(inj),
        "NInjMOne": int((inj.truth == "M1").sum()),
        "NInjMAM": int((inj.truth == "M1_AM").sum()),
        "NInjMTwo": int((inj.truth == "M2").sum()),
        "NInjMThree": int((inj.truth == "M3").sum()),
        "CalibDeltaLnZCrit": f"{crit:.1f}",
        "CalibMTwoPNN": f"{np.percentile(m2inj.dlnz, 99):.1f}",
        "CalibMOneMin": f"{inj.loc[inj.truth == 'M1', 'dlnz'].min():.1f}",
        "CalibMOneMed": f"{inj.loc[inj.truth == 'M1', 'dlnz'].median():.1f}",
        "CalibMOneMax": f"{inj.loc[inj.truth == 'M1', 'dlnz'].max():.1f}",
        "CalibMTwoMin": f"{m2inj.dlnz.min():.1f}",
        "CalibMTwoMed": f"{m2inj.dlnz.median():.1f}",
        "CalibMTwoMax": f"{m2inj.dlnz.max():.1f}",
        "CalibMAMMin": f"{inj.loc[inj.truth == 'M1_AM', 'dlnz'].min():.1f}",
        "CalibMAMMed": f"{inj.loc[inj.truth == 'M1_AM', 'dlnz'].median():.1f}",
        "CalibMAMMax": f"{inj.loc[inj.truth == 'M1_AM', 'dlnz'].max():.1f}",
        "CalibMTPR": f"{100 * np.mean(inj.loc[inj.truth == 'M1', 'dlnz'] >= crit):.1f}",
        "CalibMFPR": f"{100 * np.mean(m2inj.dlnz >= crit):.1f}",
        "CalibQResMed": f"{m2inj.Q_res.median():.2f}",
        "CalibQTwoResPct": f"{100 * np.mean((inj[inj.Q_true == 2].Q_95 <= inj[inj.Q_true == 2].Q_res)):.1f}",
        "CalibQTwoMed": f"{inj.loc[inj.Q_true == 2, 'Q_50'].median():.2f}",
        "CalibQFiveResPct": f"{100 * np.mean((inj[inj.Q_true == 5].Q_95 <= inj[inj.Q_true == 5].Q_res)):.1f}",
        "CalibQFiveMed": f"{inj.loc[inj.Q_true == 5, 'Q_50'].median():.2f}",
        "CalibMThreeMin": f"{inj.loc[inj.truth == 'M3', 'dlnz'].min():.1f}",
        "CalibMThreeMax": f"{inj.loc[inj.truth == 'M3', 'dlnz'].max():.1f}",
        "NHThreeDriftDetections": int(c.h3_drift_pass.sum()),
        "NDriftBelowTP": int((c.pdot_ul95_dpyr < 0.6).sum()),
        "DriftULMin": f"{c.pdot_ul95_dpyr.min():.3f}",
        "DriftULSecond": f"{sorted(c.pdot_ul95_dpyr)[1]:.3f}",
        "EPFloorMidMin": f"{ep_mid.min():.3f}",
        "EPFloorMidMax": f"{ep_mid.max():.3f}",
        "NHotTESS": len(tess),
        "NHotSectorsTot": int(tess.n_sectors.sum()),
        "NHotDetections": int(tess.detections.sum()),
        "NHotNulls": int((tess.detections == 0).sum()),
        "NHotSPOC": int(tess.crowdsap_status.str.startswith("SPOC").sum()),
        "NHotQLP": int(tess.crowdsap_status.str.startswith("QLP").sum()),
        "NHotSubTenMmag": int((tess.amp_ul_999_mmag < 10).sum()),
        "HotTeffMin": f"{int(round(tess.teff.min()))}",
        "HotTeffMax": f"{int(round(tess.teff.max()))}",
        "HotBaseMin": f"{tess.baseline_d.min():.1f}",
        "HotBaseMax": f"{tess.baseline_d.max():.1f}",
        "HotULMinMmag": f"{tess.amp_ul_999_mmag.min():.2f}",
        "HotULMaxMmag": f"{tess.amp_ul_999_mmag.max():.2f}",
        "HotMedianULMmag": f"{tess.amp_ul_999_mmag.median():.2f}",
        "BDCandPeriod": f"{bd.peak_period_d:.3f}",
        "BDCandAmpMmag": f"{bd.peak_amp_mmag:.2f}",
        "BDCandULMmag": f"{bd.amp_ul_999_mmag:.2f}",
    }
    return mac


def audit_macros(computed):
    ref_text = (REF / "manuscript_v37_pkg_paper_macros.tex").read_text(encoding="utf-8")
    ref = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{([^}]*)\}", ref_text))
    diffs = []
    for k, v in computed.items():
        rv = ref.get(k)
        if rv is None:
            diffs.append((k, "MISSING IN REFERENCE", str(v)))
        elif str(rv) != str(v):
            diffs.append((k, rv, str(v)))
    for k in ref:
        if k not in computed:
            diffs.append((k, str(ref[k]), "NOT COMPUTED"))
    return diffs


def build_macros(computed):
    lines = [
        "% Programmatically regenerated from locked Pipeline v3.7 outputs (Run 47267449760)",
        "% Do not hand-edit numerical values; regenerate from results/v37/",
    ]
    lines += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in computed.items()]
    (PAPER / "macros.tex").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def template_blocks(name):
    text = (REF / f"manuscript_v37_pkg_paper_tables_{name}.tex").read_text(encoding="utf-8")
    head = text.split("\\startdata", 1)[0]
    head = head.replace(
        "\\tablewidth{0pt}",
        "\\tablewidth{0pt}\n\\tabletypesize{\\footnotesize}",
        1,
    )
    tail = "\\enddata" + text.split("\\enddata", 1)[1]
    return head, tail


def write_table(name, rows):
    head, tail = template_blocks(name)
    text = head + "\\startdata\n" + "\n".join(rows) + "\n" + tail
    (TABLES / f"{name}.tex").write_text(text, encoding="utf-8", newline="\n")


def build_tables(d):
    c, ep, tess = d["cool"], d["ep"], d["tess"]

    def canon_key(s):
        v = re.sub(r"[\s_]+", "", str(s).strip()).upper()
        if v and v[0].isdigit() and ("+" in v or "-" in v):
            v = "IRAS" + v
        return v

    ep_by = ep.copy()
    ep_by["canon"] = ep_by["target"].map(canon_key)
    ep_by = ep_by.set_index("canon")

    # tab1 sample
    rows = []
    for _, r in c.sort_values("canon").iterrows():
        bands = ", ".join(tier(b) for b in str(r["bands"]).split(","))
        rows.append(" & ".join([
            pretty(r["canon"]), bands, str(int(r.n_obs)),
            num(r.baseline_yr, 2), num(r.baseline_cycles, 1),
            num(r.p1, 2), num(r.p2_over_p1, 3),
            nd(r.teff), nd(r.lum), num(r.ruwe, 2) if pd.notna(r.ruwe) else "\\nodata",
            str(r.sed_class), tier(r.tier_h2_clean),
        ]) + " \\\\")
    write_table("tab1_sample", rows)

    # tab2 ladder (10 columns)
    m2 = c["oscillatory_vs_M4"].astype(bool).to_numpy()
    order = np.argsort(-c.dlnz_M2_M4.to_numpy())
    ordered = c.iloc[order].copy()
    rows = []
    for i, (_, r) in enumerate(ordered.iterrows()):
        is_m2 = bool(r.oscillatory_vs_M4)
        q = num(r.Q_50, 2) + " [" + num(r.Q_025, 2) + ", " + num(r.Q_95, 2) + "]"
        if r.canon == "IRAS23304+6147":
            q = num(r.Q_50, 2) + " ($>6.1$)"
        cls = ("Oscillatory SHO" if is_m2 and r.resolved_Q else
               "Oscillatory SHO$^{\\rm a}$" if is_m2 else
               "Aperiodic $M_4$" if r.dlnz_M2_M4 <= -5 else
               "Damped border")
        rows.append(" & ".join([
            pretty(r.canon), num(r.dlnz_M1_M2, 1, True), num(r.dlnz_M1AM_M2, 1, True),
            num(r.dlnz_M2_M4, 1, True), q, num(r.Q_res, 2),
            num(r.sigma_50, 3) + " [" + num(r.sigma_025, 3) + ", " + num(r.sigma_975, 3) + "]",
            num(r.s_rc_50, 2), str(int(round(r.min_ess))), cls,
        ]) + " \\\\")
        if i == 5:
            rows.append("\\hline")
    head, tail = template_blocks("tab2_ladder")
    first, *rest = head.splitlines()
    first = "\\begin{deluxetable*}{lrrrrcrcrl}"
    head = "\n".join([first] + rest) + ("\n" if head.endswith("\n") else "")
    # Keep the 10-column ladder upright inside \textwidth (AASTeX rotates
    # any deluxetable wider than ~516 pt): smaller type, short class label.
    head = head.replace("\\tabletypesize{\\footnotesize}", "\\tabletypesize{\\scriptsize}")
    # Two-line headers: model pair moves to the second header row.
    for pair in ("M_1-M_2", "M_{1,\\mathrm{AM}}-M_2", "M_2-M_4"):
        head = head.replace(f"\\colhead{{$\\Delta\\ln Z_{{{pair}}}$}}", "\\colhead{$\\Delta\\ln Z$}", 1)
    head = head.replace(
        "\\colhead{} & \\colhead{} & \\colhead{} & \\colhead{} & \\colhead{} & \\colhead{} & \\colhead{(mag)}",
        "\\colhead{} & \\colhead{($M_1-M_2$)} & \\colhead{($M_{1,\\mathrm{AM}}-M_2$)} & \\colhead{($M_2-M_4$)}"
        " & \\colhead{} & \\colhead{} & \\colhead{(mag)}", 1)
    tail = tail.replace("For IRAS 23304+6147,", "$^{\\rm a}$Damping quality factor is a lower limit. For IRAS 23304+6147,", 1)
    (TABLES / "tab2_ladder.tex").write_text(
        head + "\\startdata\n" + "\n".join(rows) + "\n" + tail, encoding="utf-8", newline="\n")

    # tab3 drift and EP floors
    rows = []
    for _, r in c.sort_values("canon").iterrows():
        e = ep_by.loc[r.canon]
        rows.append(" & ".join([
            pretty(r.canon), num(r.p1, 1), num(r.baseline_yr, 2),
            num(r.dlnz_M3_M2, 1, True), num(r.pdot_ul95_dpyr, 3),
            num(r.lk_slope_dpyr, 2, True), num(r.lk_snr, 2),
            *[num(e[f"ep_{k}"], 3) for k in ("0.0020", "0.0050", "0.0136", "0.0200")],
        ]) + " \\\\")
    write_table("tab3_drift_ep", rows)

    # tab4 TESS
    rows = []
    for _, r in tess.sort_values("target").iterrows():
        status = "SPOC" if str(r.crowdsap_status).startswith("SPOC") else "QLP$^{\\dagger}$"
        flag = "Cand." if r.detections > 0 else "Null"
        rows.append(" & ".join([
            pretty(r.target), nd(r.teff), str(int(r.n_sectors)), str(int(r.n_cadences)),
            num(r.baseline_d, 1), status,
            num(r.peak_period_d, 2), num(r.peak_power, 4), num(r.thresh_999, 4),
            num(r.amp_ul_999_mmag, 2), str(int(r.n_sectors_confirm)), flag,
        ]) + " \\\\")
    write_table("tab4_tess", rows)


def verify_tables():
    report = []
    specs = {"tab1_sample": (12, "llrrrrrrrrll"), "tab2_ladder": (10, "lrrrrcrcrl"),
             "tab3_drift_ep": (11, "lrrrrrrrrrr"), "tab4_tess": (12, "lrrrrlrrrrcc")}
    for name, (ncols, spec) in specs.items():
        text = (TABLES / f"{name}.tex").read_text(encoding="utf-8")
        found_spec = text.splitlines()[0].split("{", 2)[2].split("}", 1)[0]
        body = text.split("\\startdata", 1)[1].split("\\enddata", 1)[0]
        rows = [ln for ln in body.splitlines() if ln.strip() and not ln.strip().startswith("\\hline")]
        counts = [len([c for c in ln.split(" & ") if c.strip()]) for ln in rows]
        ok = (len(spec) == ncols and found_spec == spec and all(n == ncols for n in counts))
        report.append((name, ncols, len(spec), sorted(set(counts)), ok))
    return report


def table_rows(text):
    body = text.split("\\startdata", 1)[1].split("\\enddata", 1)[0]
    rows = {}
    for line in body.splitlines():
        if not line.strip() or line.strip().startswith("\\hline"):
            continue
        cells = [cell.strip() for cell in line.split(" & ")]
        rows[cells[0].replace("\\_", "_")] = cells[1:]
    return rows


def audit_reference_tables():
    report = []
    for name in ("tab1_sample", "tab2_ladder", "tab3_drift_ep", "tab4_tess"):
        reference = table_rows(
            (REF / f"manuscript_v37_pkg_paper_tables_{name}.tex").read_text(
                encoding="utf-8"
            )
        )
        generated = table_rows(
            (TABLES / f"{name}.tex").read_text(encoding="utf-8")
        )
        diffs = []
        for target in sorted(set(reference) | set(generated)):
            if target not in reference or target not in generated:
                diffs.append((target, "missing target"))
                continue
            for index, (old, new) in enumerate(
                zip(reference[target], generated[target]), start=1
            ):
                if old != new:
                    diffs.append((target, index, old, new))
        report.append((name, diffs))
    return report


def main():
    d = load()
    print(
        "=== LOCKED INPUT CHECK ===",
        "PASS" if audit_locked_input_completeness(d) else "FAIL",
        f"cool_csv={len(d['cool'])} full_json={len(d['full'])} "
        f"parquet={len(d['lcs'])}",
    )
    computed = compute_macros(d)
    diffs = audit_macros(computed)
    print("=== MACRO DRIFT REPORT (reference -> recomputed) ===")
    if diffs:
        for k, ref, new in diffs:
            print(f"DRIFT {k}: {ref} -> {new}")
    else:
        print("ZERO DRIFT: all reference macros match locked v3.7 data")
    print(f"\nESS rounding: min_ess={d['cool'].min_ess.min():.3f} -> {computed['MinESS']} ; "
          f"max_ess={d['cool'].min_ess.max():.3f} -> {computed['MaxESS']}")
    build_macros(computed)
    build_tables(d)
    print("\n=== TABLE COLUMN CHECK ===")
    for name, expected, speclen, counts, ok in verify_tables():
        print(f"{name}: expected={expected} spec={speclen} rows={counts} {'PASS' if ok else 'FAIL'}")
    print("\n=== REFERENCE TABLE CELL DRIFT ===")
    for name, diffs in audit_reference_tables():
        if diffs:
            print(f"{name}: {len(diffs)} corrected cell(s)")
            for diff in diffs[:10]:
                print(" ", diff)
        else:
            print(f"{name}: ZERO DRIFT")
    print("\nWrote", PAPER / "macros.tex", "and", TABLES)
    if any(not x[-1] for x in verify_tables()):
        sys.exit(2)


if __name__ == "__main__":
    main()
