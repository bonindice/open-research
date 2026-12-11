# BonIndice Open Research & Public Data

Reproducible code, public open-data parsers, and machine-readable metadata published by **BonIndice** ([bonindice.fr](https://bonindice.fr) · [English edition](https://bonindice.fr/en)).

> Comparative information on dietary supplements, not medical advice.

## Contents

### 1. Whey Protein Meta-Analyses Audit (2026) — [`whey-meta-analyses-audit-2026/`](whey-meta-analyses-audit-2026/)
Full replication package for our independent audit of two 2026 whey protein network meta-analyses (*Frontiers in Nutrition* PMID 42625626 and *Translational Sports Medicine* PMID 41635649), including transcribed supplementary datasets (`Figure S15` and `Figure S16`), a zero-dependency Python 3 script reproducing every DerSimonian–Laird random-effects Hedges' *g* recalculation and duplicate-cohort sensitivity analysis, and the full PDF report.

- **Zenodo DOI (Version 1)**: [10.5281/zenodo.25073470](https://doi.org/10.5281/zenodo.25073470) (Concept DOI: [10.5281/zenodo.25073469](https://doi.org/10.5281/zenodo.25073469))
- **OpenAIRE Research Graph**: [explore.openaire.eu/search/publication?pid=10.5281/zenodo.25073470](https://explore.openaire.eu/search/publication?pid=10.5281%2Fzenodo.25073470)
- **Web reports**: [English](https://bonindice.fr/en/studies/whey-muscle-mass-meta-analyses-audit) · [French](https://bonindice.fr/enquetes/whey-masse-musculaire-audit-etudes)

```bash
python3 -I whey-meta-analyses-audit-2026/reproduce_whey_audit_2026.py
```

### 2. French DGAL Compl'Alim Barometer Parser (2026) — [`dgal-compl-alim-barometer-2026/`](dgal-compl-alim-barometer-2026/)
Standalone Python 3 (stdlib-only) parser for the French Ministry of Agriculture's public **Compl'Alim** dietary supplement declaration registry (Licence Ouverte 2.0 on [data.gouv.fr](https://www.data.gouv.fr/datasets/declarations-de-complements-alimentaires)), reproducing additive prevalence (EU Regulation 1333/2008 Annex II, WHO 2023 non-sugar sweeteners, EU 2022/63 titanium dioxide), annual filing trends, declaration procedures (Articles 15–18), and magnesium salt form breakdowns across 138,674 active declarations.

- **Official data.gouv.fr reuse**: [data.gouv.fr/organizations/bonindice](https://www.data.gouv.fr/organizations/bonindice)
- **Web barometers**: [France Supplements Market (EN)](https://bonindice.fr/en/studies/france-supplements-market) · [Magnesium in France (EN)](https://bonindice.fr/en/studies/magnesium-france)

```bash
python3 -I dgal-compl-alim-barometer-2026/barometre_dgal_public.py --csv declarations_compl_alim.csv --date 2026-12-07
```

### 3. Public Read-Only MCP Server & OpenAPI
BonIndice exposes a free, unauthenticated, read-only **Model Context Protocol (MCP)** server (Streamable HTTP, JSON-RPC 2.0) for querying evidence-based supplement verdicts, form comparisons, EFSA upper limits, and documented supplement interactions:

- **MCP Endpoint**: `https://bonindice.fr/api/mcp` ([`server.json`](server.json) · [`glama.json`](glama.json))
- **OpenAPI 3.1 Schema**: `https://bonindice.fr/api/openapi.json`
- **LLM Index**: `https://bonindice.fr/llms.txt` · `https://bonindice.fr/llms-full.txt`
- **Discovery Manifest**: `https://bonindice.fr/.well-known/mcp/server-card.json`

## Licensing
- **Code** (`*.py`): [MIT License](LICENSE)
- **Datasets, aggregated statistics, and PDF report**: [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/)
- **Source registry (Compl'Alim)**: French Ministry of Agriculture (DGAL), Licence Ouverte 2.0.

## Contact
Correspondence, errata, and research inquiries: `contact@bonindice.fr`
