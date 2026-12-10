# DGAL Compl'Alim Open-Data Barometer Parser (2026)

Standalone Python 3 parser (standard library only, zero external dependencies) for the French Ministry of Agriculture's public **Compl'Alim** dietary supplement declaration dataset.

- **Upstream open dataset**: [data.gouv.fr — Déclarations de compléments alimentaires (DGAL)](https://www.data.gouv.fr/datasets/declarations-de-complements-alimentaires) (Licence Ouverte 2.0)
- **BonIndice official reuse**: [data.gouv.fr/organizations/bonindice](https://www.data.gouv.fr/organizations/bonindice)
- **Published analyses**:
  - [Dietary supplements in France (EN)](https://bonindice.fr/en/studies/france-supplements-market) · [FR](https://bonindice.fr/enquetes/barometre-compl-alim-france)
  - [Magnesium in France (EN)](https://bonindice.fr/en/studies/magnesium-france) · [FR](https://bonindice.fr/enquetes/barometre-magnesium-france)

## Files

- `barometre_dgal_public.py` — Parses a raw Compl'Alim semicolon-delimited CSV export and computes exact counts and percentages for active declarations (`Commercialisation possible`), annual filing volumes (2020–2026), gummy share, declaration procedures (Articles 15–18), additive prevalence (Annex II of Regulation (EC) No 1333/2008, WHO May 2023 non-sugar sweeteners, titanium dioxide E171 under Regulation (EU) 2022/63), galenic forms, declarant countries, and magnesium salt families.
- `dgal_2026_barometer_summary.json` — Aggregated output generated from the **2026-12-07** Compl'Alim export (152,200 total declarations; 138,674 active; 12,283 active magnesium products). Contains aggregated statistics only.

## Usage

1. Download the latest `declarations_compl_alim.csv` export from [data.gouv.fr](https://www.data.gouv.fr/datasets/declarations-de-complements-alimentaires).
2. Run:

```bash
python3 -I barometre_dgal_public.py --csv declarations_compl_alim.csv --date 2026-12-07 --output dgal_2026_barometer_summary.json
```

> Comparative information on dietary supplements, not medical advice.
