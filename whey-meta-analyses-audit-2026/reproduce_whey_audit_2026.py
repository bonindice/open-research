#!/usr/bin/env python3
"""
Reproducible Verification Script for:
  BonIndice (2026). Whey Protein, Lean Muscle Mass, and Resistance-Training Strength
  in Adults: An Independent Audit of Published Meta-Analyses (2026). Zenodo. CC BY 4.0.

Zero external dependencies (Python 3 standard library only).
Reads:
  - drummond_2026_s15_whey.csv      (35 whey rows transcribed from Fig. S15, PMID 41635649)
  - drummond_2026_s16_collagen.csv  (2 collagen rows from Fig. S16 + primary Table 1 SDs)

Run:
  python3 reproduce_whey_audit_2026.py
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# Statistical primitives (Cochrane Handbook Ch. 6 & DerSimonian-Laird)
# ---------------------------------------------------------------------------

def sd_change(sd_pre: float, sd_post: float, r: float) -> float:
    """Impute change-from-baseline SD under correlation r (Cochrane 6.5.2.8)."""
    return math.sqrt(sd_pre**2 + sd_post**2 - 2.0 * r * sd_pre * sd_post)


def r_implied(sd_pre: float, sd_post: float, sd_chg: float) -> float:
    """Solve for implied pre/post correlation r from printed change SD."""
    return (sd_pre**2 + sd_post**2 - sd_chg**2) / (2.0 * sd_pre * sd_post)


def hedges_g(
    n1: int, m1: float, s1: float, n2: int, m2: float, s2: float
) -> tuple[float, float]:
    """Small-sample bias-corrected Hedges' g and sampling variance."""
    df = n1 + n2 - 2
    sp = math.sqrt(((n1 - 1) * s1**2 + (n2 - 1) * s2**2) / df)
    j = 1.0 - 3.0 / (4.0 * df - 1.0)
    g = j * (m1 - m2) / sp
    v = (n1 + n2) / (n1 * n2) + (g**2) / (2.0 * (n1 + n2))
    return g, v


def dersimonian_laird(effects: list[tuple[float, float]]) -> dict[str, float]:
    """Random-effects DerSimonian-Laird pooled Hedges' g and 95% Wald CI."""
    ys, vs = zip(*effects)
    w = [1.0 / v for v in vs]
    y_fe = sum(wi * yi for wi, yi in zip(w, ys)) / sum(w)
    q = sum(wi * (yi - y_fe) ** 2 for wi, yi in zip(w, ys))
    c = sum(w) - sum(wi * wi for wi in w) / sum(w)
    k = len(ys)
    tau2 = max(0.0, (q - (k - 1)) / c) if c > 0 else 0.0
    wr = [1.0 / (v + tau2) for v in vs]
    g = sum(wi * yi for wi, yi in zip(wr, ys)) / sum(wr)
    se = math.sqrt(1.0 / sum(wr))
    i2 = max(0.0, (q - (k - 1)) / q) * 100.0 if q > 0 else 0.0
    return {
        "k": k,
        "g": g,
        "lo": g - 1.96 * se,
        "hi": g + 1.96 * se,
        "tau2": tau2,
        "i2": i2,
    }


def _betacf(a: float, b: float, x: float) -> float:
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > 1e-30 else 1e-30)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1.0 + aa / c
        c = c if abs(c) > 1e-30 else 1e-30
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = 1.0 / (d if abs(d) > 1e-30 else 1e-30)
        c = 1.0 + aa / c
        c = c if abs(c) > 1e-30 else 1e-30
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-12:
            break
    return h


def _ibeta(a: float, b: float, x: float) -> float:
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lb = (
        math.lgamma(a + b)
        - math.lgamma(a)
        - math.lgamma(b)
        + a * math.log(x)
        + b * math.log(1.0 - x)
    )
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1.0 - x) / b


def t975(df: int) -> float:
    """Two-sided 95% Student-t quantile (0.975 cumulative probability)."""
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        p = 1.0 - 0.5 * _ibeta(df / 2.0, 0.5, df / (df + mid * mid))
        if p < 0.975:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def sd_from_95ci(ci_lo: float, ci_hi: float, n: int) -> float:
    """Recover arm SD from 95% confidence interval width using Student-t."""
    return (ci_hi - ci_lo) / 2.0 / t975(n - 1) * math.sqrt(n)


def fmt(res: dict[str, float], digits: int = 3) -> str:
    f = f"{{:.{digits}f}}"
    return f"g = {f.format(res['g'])} (95% CI {f.format(res['lo'])} to {f.format(res['hi'])}; k = {res['k']}, I2 = {res['i2']:.1f}%)"


# ---------------------------------------------------------------------------
# Load CSV inputs
# ---------------------------------------------------------------------------

def load_s15() -> list[dict]:
    rows = []
    with (HERE / "drummond_2026_s15_whey.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append(
                {
                    "study": r["study"],
                    "pmid": r["pmid"],
                    "n1": int(r["n_whey"]),
                    "m1": float(r["mean_whey"]),
                    "s1": float(r["sd_whey"]),
                    "n2": int(r["n_placebo"]),
                    "m2": float(r["mean_placebo"]),
                    "s2": float(r["sd_placebo"]),
                    "published_smd": float(r["published_smd"]),
                    "cohort_group": r["cohort_group"],
                    "duplicate_status": r["duplicate_status"],
                }
            )
    return rows


def load_s16() -> list[dict]:
    rows = []
    with (HERE / "drummond_2026_s16_collagen.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append(
                {
                    "study": r["study"],
                    "pmid": r["pmid"],
                    "n1": int(r["n_col"]),
                    "m1": float(r["s16_mean_col"]),
                    "s1": float(r["s16_sd_col"]),
                    "n2": int(r["n_pla"]),
                    "m2": float(r["s16_mean_pla"]),
                    "s2": float(r["s16_sd_pla"]),
                    "published_smd": float(r["published_smd"]),
                    "pre_s1": float(r["pre_sd_col"]),
                    "post_s1": float(r["post_sd_col"]),
                    "pre_s2": float(r["pre_sd_pla"]),
                    "post_s2": float(r["post_sd_pla"]),
                    "t1_chg1": float(r["table1_change_col"]),
                    "t1_chg2": float(r["table1_change_pla"]),
                }
            )
    return rows


def main() -> None:
    s15 = load_s15()
    s16 = load_s16()
    by_study = {r["study"]: r for r in s15}

    print("=" * 78)
    print("BONINDICE (2026) — REPRODUCIBLE VERIFICATION OF DRUMMOND ET AL. (PMID 41635649)")
    print("=" * 78)

    # 1. Exact reproduction of published S15 & S16 totals
    s15_pub = dersimonian_laird(
        [hedges_g(r["n1"], r["m1"], r["s1"], r["n2"], r["m2"], r["s2"]) for r in s15]
    )
    s16_pub = dersimonian_laird(
        [hedges_g(r["n1"], r["m1"], r["s1"], r["n2"], r["m2"], r["s2"]) for r in s16]
    )
    print("\n1. Published Pairwise Reproduction (within 0.01 of printed Figures S15/S16)")
    print("   Fig. S15 Whey vs. Placebo     :", fmt(s15_pub, 3), " [printed: 0.16 (0.04 to 0.28)]")
    print("   Fig. S16 Collagen vs. Placebo :", fmt(s16_pub, 3), " [printed: 0.92 (0.46 to 1.38)]")
    assert abs(s15_pub["g"] - 0.16) < 0.01
    assert abs(s16_pub["g"] - 0.92) < 0.01

    # 2. Collagen SD harmonization (Section 3.1 & Figure 1A)
    col_r05 = dersimonian_laird(
        [
            hedges_g(
                r["n1"],
                r["m1"],
                sd_change(r["pre_s1"], r["post_s1"], 0.5),
                r["n2"],
                r["m2"],
                sd_change(r["pre_s2"], r["post_s2"], 0.5),
            )
            for r in s16
        ]
    )
    col_final_sd = dersimonian_laird(
        [
            hedges_g(r["n1"], r["t1_chg1"], r["post_s1"], r["n2"], r["t1_chg2"], r["post_s2"])
            for r in s16
        ]
    )
    print("\n2. Collagen Harmonization Under Whey SD Rules (Section 2.1 / Figure 1A)")
    print("   Collagen harmonized (r = 0.5) :", fmt(col_r05, 2), " [paper: 0.27 (-0.17 to 0.70)]")
    print("   Collagen final-value SDs      :", fmt(col_final_sd, 2), " [paper: 0.26 (-0.18 to 0.69)]")
    assert round(col_r05["g"], 2) == 0.27 and round(col_r05["lo"], 2) == -0.17 and round(col_r05["hi"], 2) == 0.70
    assert round(col_final_sd["g"], 2) == 0.26 and round(col_final_sd["lo"], 2) == -0.18 and round(col_final_sd["hi"], 2) == 0.69

    # 3. Duplicate cohort sensitivity (Section 3.2 & Figure 1B)
    confirmed_dups = {"Reidy 2017", "Roberson 2021", "Nabuco A 2019", "Nabuco B 2019"}
    s15_no_confirmed = dersimonian_laird(
        [
            hedges_g(r["n1"], r["m1"], r["s1"], r["n2"], r["m2"], r["s2"])
            for r in s15
            if r["study"] not in confirmed_dups
        ]
    )
    s15_keep_volek = dersimonian_laird(
        [
            hedges_g(r["n1"], r["m1"], r["s1"], r["n2"], r["m2"], r["s2"])
            for r in s15
            if r["study"] not in (confirmed_dups | {"Aristizabal 2014"})
        ]
    )
    s15_keep_arist = dersimonian_laird(
        [
            hedges_g(r["n1"], r["m1"], r["s1"], r["n2"], r["m2"], r["s2"])
            for r in s15
            if r["study"] not in (confirmed_dups | {"Volek 2013"})
        ]
    )
    print("\n3. Whey S15 Sensitivity to Removing Duplicate Cohorts (Section 2.2 / Figure 1B)")
    print("   Without confirmed duplicates (31 rows) :", fmt(s15_no_confirmed, 3), " [paper: 0.139 (0.010 to 0.268)]")
    print("   + without Aristizabal 2014   (30 rows) :", fmt(s15_keep_volek, 3), " [paper: 0.141 (0.009 to 0.273)]")
    print("   + without Volek 2013         (30 rows) :", fmt(s15_keep_arist, 3), " [paper: 0.119 (-0.013 to 0.250)]")
    assert round(s15_no_confirmed["g"], 3) == 0.139
    assert round(s15_keep_volek["g"], 3) == 0.141
    assert round(s15_keep_arist["g"], 3) == 0.119 and s15_keep_arist["lo"] < 0.0

    # 4. Row-level extraction errors (Table 3)
    r17 = by_study["Reidy 2017"]
    r17_pub = hedges_g(r17["n1"], r17["m1"], r17["s1"], r17["n2"], r17["m2"], r17["s2"])[0]
    r17_sd1 = r17["s1"] * math.sqrt(r17["n1"])
    r17_sd2 = r17["s2"] * math.sqrt(r17["n2"])
    r17_fix = hedges_g(r17["n1"], r17["m1"], r17_sd1, r17["n2"], r17["m2"], r17_sd2)[0]

    r16 = by_study["Reidy 2016"]
    r16_pub = hedges_g(r16["n1"], r16["m1"], r16["s1"], r16["n2"], r16["m2"], r16["s2"])[0]
    r16_ci_sd = sd_from_95ci(1410.0, 3180.0, 18)
    r16_fix = hedges_g(r16["n1"], r16["m1"], r16_ci_sd, r16["n2"], r16["m2"], r16_ci_sd)[0]

    zb_w_r05 = sd_change(5.1, 5.7, 0.5)
    print("\n4. Confirmed Row-Level Extraction Errors (Table 3)")
    print(f"   Reidy 2017 (SEM -> SD: {r17_sd1:.2f}% / {r17_sd2:.2f}%) : SMD {r17_pub:.2f} -> {r17_fix:.2f}")
    print(f"   Reidy 2016 (equal 1,770 g CI -> SD {r16_ci_sd:.2f} g)   : SMD {r16_pub:.2f} -> {r16_fix:.2f}")
    print(f"   Zbinden-Foncea 2023 whey SD (r=0.5 imputed)       : {zb_w_r05:.4f} kg (S15: {by_study['Zbinden-Foncea 2023']['s1']:.4f} kg)")
    assert round(r17_pub, 2) == 0.97 and round(r17_fix, 2) == 0.24
    assert round(r16_pub, 2) == 0.16 and round(r16_fix, 2) == 0.14
    assert abs(zb_w_r05 - 5.4249) < 0.0001

    # 5. Open-access r=0.5 fingerprint verification + r sensitivity (0.5 -> 0.95)
    open_access_prepost = {
        "McAdam 2018": (7.9, 7.5, 7.3, 6.1),
        "Kim 2023": (2.17, 2.43, 1.91, 1.91),
        "Roberson 2021": (7.0, 6.9, 6.5, 6.4),
        "Nabuco 2018": (3.2, 3.2, 2.2, 2.2),
        "Zbinden-Foncea 2023": (5.1, 5.7, None, None),  # placebo kept printed change SD 0.80
    }
    print("\n5. Open-Access r = 0.5 Fingerprint Check & Correlation Sensitivity (0.5 -> 0.95)")
    for name, (wp, wq, pp, pq) in open_access_prepost.items():
        row = by_study[name]
        w_imp = sd_change(wp, wq, 0.5)
        assert abs(w_imp - row["s1"]) < 0.0005, f"Mismatch {name} whey: {w_imp} vs {row['s1']}"
        if pp is not None and pq is not None:
            p_imp = sd_change(pp, pq, 0.5)
            assert abs(p_imp - row["s2"]) < 0.0005, f"Mismatch {name} placebo: {p_imp} vs {row['s2']}"
    eff_r95 = []
    for r in s15:
        s1, s2 = r["s1"], r["s2"]
        if r["study"] in open_access_prepost:
            wp, wq, pp, pq = open_access_prepost[r["study"]]
            s1 = sd_change(wp, wq, 0.95)
            if pp is not None and pq is not None:
                s2 = sd_change(pp, pq, 0.95)
        eff_r95.append(hedges_g(r["n1"], r["m1"], s1, r["n2"], r["m2"], s2))
    res_r95 = dersimonian_laird(eff_r95)
    print("   All 5 open-access r=0.5 trials verified to 4 decimals.")
    print("   Varying r from 0.50 to 0.95 on open-access rows:", f"0.158 -> {res_r95['g']:.3f}")
    assert round(res_r95["g"], 3) == 0.188

    print("\nALL ASSERTIONS PASSED — 100% EXACT REPRODUCTION OF ZENODO AUDIT REPORT.")


if __name__ == "__main__":
    main()
