# Replication Package — BonIndice (2026) Whey Meta-Analysis Audit

Companion dataset and verification script for:

> **BonIndice (2026).** *Whey Protein, Lean Muscle Mass, and Resistance-Training Strength in Adults: An Independent Audit of Published Meta-Analyses (2026).* Zenodo. CC BY 4.0.
> Interactive summary: https://bonindice.fr/en/studies/whey-muscle-mass-meta-analyses-audit

## Files Included

1. **`bonindice_whey_audit_2026_zenodo.pdf`** — Full 8-page audit report (Tables 1–5, Figures 1–2, full PubMed bibliography).
2. **`drummond_2026_s15_whey.csv`** — All 35 whey-vs-placebo rows transcribed verbatim from Figure S15 of Drummond et al. (2026, *Translational Sports Medicine*, PMID 41635649, PMC12862422), annotated with PubMed IDs, cohort identifiers (`NCT01749189`, `NCT03247192`, `Mobley 2017 / Roberson 2021`, `Volek 2013 / Aristizabal 2014`), and SD audit notes.
3. **`drummond_2026_s16_collagen.csv`** — Both collagen-vs-placebo rows from Figure S16 (`Kirmse 2019` PMID 31126103; `Oertzen-Hagemann 2019` PMID 31091754) paired with primary baseline and post-intervention SDs transcribed from Table 1 of each original publication.
4. **`reproduce_whey_audit_2026.py`** — Self-contained Python 3 verification script (standard library only, zero third-party dependencies).

## Quick Verification

```bash
python3 reproduce_whey_audit_2026.py
```

The script verifies and asserts every recalculation reported in Sections 3.1 and 3.2, Figures 1A and 1B, and Table 3 of the report:

- **Figure S15 published reproduction** (k = 35): `g = 0.158` (`0.16`, 95% CI `0.038 to 0.278`)
- **Figure S16 published reproduction** (k = 2): `g = 0.92` (95% CI `0.46 to 1.38`)
- **Collagen SD harmonization (`r = 0.5`, same rule as S15 whey)**: drops from `0.92` to **`0.27`** (`95% CI -0.17 to 0.70`, crosses zero)
- **Collagen final-value SD standardization (Cochrane § 10.5.2)**: **`0.26`** (`95% CI -0.18 to 0.69`, crosses zero)
- **Whey S15 deduplication**:
  - Without confirmed duplicates (31 rows): **`0.139`** (`95% CI 0.010 to 0.268`)
  - Without confirmed duplicates + Aristizabal 2014 (30 rows, Volek kept): **`0.141`** (`95% CI 0.009 to 0.273`)
  - Without confirmed duplicates + Volek 2013 (30 rows, Aristizabal kept): **`0.119`** (`95% CI -0.013 to 0.250`, crosses zero)
- **Row-level extraction checks**: `Reidy 2017` (percentage SEM entered as SD: `0.97 -> 0.24`), `Reidy 2016` (identical 1,770 g CI width: `0.16 -> 0.14`), `Zbinden-Foncea 2023` (`r = 0.5` imputed `5.4249 kg` whey SD vs. printed `0.80 kg` placebo SD), and 4-decimal `r = 0.5` verification on all 5 open-access trials (`r = 0.50 -> 0.95` sensitivity: `0.158 -> 0.188`).

## License & Scope

Released under **Creative Commons Attribution 4.0 International (CC BY 4.0)** by **BonIndice Research Team** (`https://bonindice.fr`).
*Comparative information on dietary supplements, not medical advice.*
