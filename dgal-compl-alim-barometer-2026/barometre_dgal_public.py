#!/usr/bin/env python3
"""Public open-data parser for the French DGAL Compl'Alim dietary supplement registry.

Computes exact aggregated statistics from a Compl'Alim CSV export (semicolon-delimited, JSON list
columns for `additifs` and `nutriments`) published under Licence Ouverte 2.0 on data.gouv.fr.
Zero external dependencies (Python 3.9+ standard library only).

Usage:
    python3 -I barometre_dgal_public.py --csv declarations_compl_alim.csv --date 2026-12-07
    python3 -I barometre_dgal_public.py --csv declarations_compl_alim.csv --date 2026-12-07 --output summary.json
"""
from __future__ import annotations

import argparse
import ast
import collections
import csv
import json
import re
import statistics
import sys
from pathlib import Path

csv.field_size_limit(10_000_000)

SOURCE = "Ministère de l'Agriculture (DGAL) — Compl'Alim (data.gouv.fr, Licence Ouverte 2.0)"
SOURCE_URL = "https://www.data.gouv.fr/datasets/declarations-de-complements-alimentaires?resource_id=f14dbbfa-e8fa-4037-b9af-81b9bf14caf5"
ACTIVE = "Commercialisation possible"
ANNEES = range(2020, 2027)

# Unambiguous full-text additive names mapped to their EU E-number (Annex II, Reg. (EC) No 1333/2008).
LIBELLES_VERS_CODE = {
    "hydroxypropyl méthyl cellulose": "E464",
    "citrate de calcium": "E333",
}

NOMS_ADDITIFS = {
    "E101": "riboflavines", "E102": "tartrazine", "E104": "jaune de quinoléine", "E110": "jaune orangé S",
    "E122": "azorubine, carmoisine", "E124": "ponceau 4R, rouge cochenille A", "E129": "rouge allura AC",
    "E141": "complexes cuivriques de chlorophylles", "E150a": "caramel ordinaire",
    "E160a": "caroténoïdes", "E171": "dioxyde de titane", "E172": "oxydes et hydroxydes de fer",
    "E200": "acide sorbique", "E202": "sorbate de potassium", "E211": "benzoate de sodium",
    "E270": "acide lactique", "E290": "dioxyde de carbone", "E296": "acide malique", "E300": "acide ascorbique",
    "E304": "esters d'acides gras de l'acide ascorbique", "E306": "extrait riche en tocophérols",
    "E307": "alpha-tocophérol", "E322": "lécithines", "E330": "acide citrique", "E331": "citrates de sodium",
    "E332": "citrates de potassium", "E333": "citrates de calcium", "E334": "acide tartrique",
    "E341": "phosphates de calcium", "E401": "alginate de sodium", "E406": "agar-agar", "E407": "carraghénanes",
    "E412": "gomme guar", "E414": "gomme arabique", "E415": "gomme xanthane", "E418": "gomme gellane",
    "E420": "sorbitols", "E421": "mannitol", "E422": "glycérol", "E440": "pectines",
    "E460": "cellulose", "E461": "méthylcellulose", "E463": "hydroxypropylcellulose",
    "E464": "hydroxypropylméthylcellulose", "E466": "carboxyméthylcellulose sodique",
    "E468": "carboxyméthylcellulose sodique réticulée", "E470a": "sels de sodium, de potassium et de calcium d'acides gras",
    "E470b": "sels de magnésium d'acides gras", "E471": "mono- et diglycérides d'acides gras", "E500": "carbonates de sodium",
    "E504": "carbonates de magnésium", "E551": "dioxyde de silicium", "E553b": "talc", "E570": "acides gras",
    "E901": "cire d'abeille", "E903": "cire de carnauba", "E904": "shellac", "E950": "acésulfame K",
    "E951": "aspartame", "E952": "cyclamates", "E954": "saccharines", "E955": "sucralose", "E957": "thaumatine",
    "E959": "néohespéridine DC", "E960": "glycosides de stéviol", "E961": "néotame",
    "E962": "sel d'aspartame-acésulfame", "E965": "maltitols", "E967": "xylitol", "E968": "érythritol",
    "E969": "advantame", "E1200": "polydextrose", "E1204": "pullulane",
    "E1414": "phosphate de diamidon acétylé", "E1422": "adipate de diamidon acétylé", "E1520": "propane-1,2-diol",
}

ADDITIFS_CIBLES = {
    "edulcorantsNonSucres": (
        "édulcorants non sucrés (OMS, ligne directrice du 15 mai 2023)",
        ("E950", "E951", "E952", "E954", "E955", "E957", "E959", "E960", "E961", "E962", "E969"),
    ),
    "colorantsAnnexeV": (
        "colorants de l'annexe V du règlement (CE) n° 1333/2008",
        ("E102", "E104", "E110", "E122", "E124", "E129"),
    ),
    "enveloppesGelules": (
        "enveloppes de gélules végétales (hydroxypropylméthylcellulose ou pullulane)",
        ("E464", "E1204"),
    ),
    "dioxydeSilicium": ("dioxyde de silicium", ("E551",)),
    "dioxydeTitane": (
        "dioxyde de titane, retiré des additifs alimentaires de l'Union (règlement (UE) 2022/63)",
        ("E171",),
    ),
}

DETAIL_ADDITIFS_CIBLES = {
    "edulcorantsNonSucres": ("E955", "E960", "E950", "E951"),
    "colorantsAnnexeV": ADDITIFS_CIBLES["colorantsAnnexeV"][1],
    "enveloppesGelules": ("E464", "E1204"),
    "dioxydeSilicium": ("E551",),
    "dioxydeTitane": ("E171",),
}

ARTICLES = ("Article 15", "Article 16", "Article 17", "Article 18")
AUTRE_PROCEDURE = "Autre / non renseigné"
RX_ARTICLE = re.compile(r"(?:^|\bart(?:icle)?)[\s._-]*(1[5-8])(?!\d)", re.I)
FORMES_GOMMES = {"Gomme", "Gomme à mâcher"}

FAMILLES_MG = {
    "Oxyde de magnésium": ("oxyde_marin",),
    "Hydroxyde de magnésium": ("oxyde_marin",),
    "Bisglycinate de magnésium": ("bisglycinate",),
    "Sels de magnésium de l'acide citrique": ("citrate",),
    "dicitrate de tri-magnésium": ("citrate",),
    "Citrate de potassium - magnésium": ("citrate",),
    "Citrate-malate de magnésium": ("citrate", "malate"),
    "Chlorure de magnésium": ("chlorure",),
    "Malate de magnésium": ("malate",),
    "Glycérophosphate de magnésium": ("glycerophosphate",),
    "Carbonate de magnésium": ("carbonate",),
    "Lactate de magnésium": ("lactate",),
    "Taurate de magnésium": ("taurate",),
}
ORDRE_FAMILLES = [
    "oxyde_marin", "bisglycinate", "citrate", "chlorure", "malate",
    "glycerophosphate", "carbonate", "lactate", "taurate", "autre",
]
LIBELLES_FAMILLES = {
    "oxyde_marin": "oxyde / marin (oxyde ou hydroxyde)",
    "bisglycinate": "bisglycinate",
    "citrate": "citrate",
    "chlorure": "chlorure",
    "malate": "malate",
    "glycerophosphate": "glycérophosphate",
    "carbonate": "carbonate",
    "lactate": "lactate",
    "taurate": "taurate",
    "autre": "autre sel",
}
RX_MG = re.compile(r"magn[ée]sium", re.I)


def liste_json(valeur: str | None) -> list:
    if not valeur or not valeur.strip():
        return []
    v = json.loads(valeur)
    return v if isinstance(v, list) else []


def pct(n: int, total: int, chiffres: int = 1) -> float | None:
    return round(100 * n / total, chiffres) if total else None


def additifs_de(row: dict[str, str]) -> list[str]:
    vus: list[str] = []
    for x in liste_json(row.get("additifs")):
        s = str(x).strip()
        if not s:
            continue
        s = LIBELLES_VERS_CODE.get(s.lower(), s)
        if s not in vus:
            vus.append(s)
    return vus


def pays_de(row: dict[str, str]) -> str:
    a = (row.get("adresse_responsable_mise_sur_marche") or "").strip()
    if not a:
        return "non indiqué"
    try:
        d = ast.literal_eval(a)
    except (ValueError, SyntaxError):
        return "non indiqué"
    p = (d.get("pays") or "").strip() if isinstance(d, dict) else ""
    return p or "non indiqué"


def procedure_de(brut: str) -> str:
    m = RX_ARTICLE.search(brut)
    return f"Article {m.group(1)}" if m else AUTRE_PROCEDURE


def top_additifs(compteur: collections.Counter, total: int, k: int) -> list[dict]:
    return [
        {"code": c, "nom": NOMS_ADDITIFS.get(c), "n": n, "partPct": pct(n, total)}
        for c, n in compteur.most_common(k)
    ]


def analyser_csv(chemin_csv: str, date_source: str) -> dict:
    total = 0
    actives: list[dict[str, str]] = []
    with open(chemin_csv, encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh, delimiter=";"):
            total += 1
            if row["decision"] == ACTIVE:
                actives.append(row)
    n_act = len(actives)

    nb_add: list[int] = []
    c_add, c_forme, c_pays, c_nut, c_annee = (collections.Counter() for _ in range(5))
    c_cibles, c_proc, c_gommes = (collections.Counter() for _ in range(3))
    seul_palmitate = 0
    derniere_decision = ""

    for r in actives:
        adds = additifs_de(r)
        nb_add.append(len(adds))
        c_add.update(adds)
        for groupe, (_, codes) in ADDITIFS_CIBLES.items():
            if any(a in codes for a in adds):
                c_cibles[groupe] += 1
        forme = (r.get("forme_galenique") or "").strip()
        c_forme[forme or "non indiquée"] += 1
        c_pays[pays_de(r)] += 1
        brut = (r.get("article_procedure") or "").strip()
        c_proc[procedure_de(brut)] += 1
        nuts = list(dict.fromkeys(str(x).strip() for x in liste_json(r.get("nutriments")) if str(x).strip()))
        c_nut.update(nuts)
        if nuts == ["6-palmitate de L-ascorbyl"]:
            seul_palmitate += 1
        d = (r.get("date_decision") or "").strip()[:10]
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d) and d > derniere_decision:
            derniere_decision = d
        annee = (r.get("date_decision") or "")[:4]
        if annee.isdigit() and int(annee) in ANNEES:
            c_annee[annee] += 1
            if forme in FORMES_GOMMES:
                c_gommes[annee] += 1

    sans = sum(1 for n in nb_add if n == 0)
    plus5 = sum(1 for n in nb_add if n > 5)
    marche = {
        "source": SOURCE,
        "sourceUrl": SOURCE_URL,
        "dateSource": date_source,
        "totalDeclarations": total,
        "totalActives": n_act,
        "totalRetirees": total - n_act,
        "nbSansAdditifs": sans,
        "partSansAdditifs": pct(sans, n_act),
        "nbAvecAdditifs": n_act - sans,
        "moyenneAdditifsParProduit": round(sum(nb_add) / n_act, 2) if n_act else 0.0,
        "medianeAdditifsParProduit": statistics.median(nb_add) if n_act else 0.0,
        "nbAvecPlusDe5Additifs": plus5,
        "partAvecPlusDe5Additifs": pct(plus5, n_act),
        "top15Additifs": top_additifs(c_add, n_act, 15),
        "top10FormesGaleniques": [{"forme": f, "n": n, "partPct": pct(n, n_act)} for f, n in c_forme.most_common(10)],
        "top10Pays": [{"pays": p, "n": n, "partPct": pct(n, n_act)} for p, n in c_pays.most_common(10)],
        "top10Nutriments": [{"nutriment": x, "n": n, "partPct": pct(n, n_act)} for x, n in c_nut.most_common(10)],
        "repartitionAnneeDecision": {str(a): c_annee.get(str(a), 0) for a in ANNEES},
        "additifsCibles": {
            g: {
                "codes": list(codes),
                "n": c_cibles.get(g, 0),
                "partPct": pct(c_cibles.get(g, 0), n_act),
                "detail": [
                    {"code": c, "nom": NOMS_ADDITIFS.get(c), "n": c_add.get(c, 0), "partPct": pct(c_add.get(c, 0), n_act)}
                    for c in DETAIL_ADDITIFS_CIBLES[g]
                ],
            }
            for g, (_, codes) in ADDITIFS_CIBLES.items()
        },
        "procedures": [
            {"article": a, "n": c_proc.get(a, 0), "partPct": pct(c_proc.get(a, 0), n_act)}
            for a in ARTICLES + (AUTRE_PROCEDURE,)
        ],
        "gommesParAnnee": [
            {
                "annee": str(a),
                "n": c_gommes.get(str(a), 0),
                "totalAnnee": c_annee.get(str(a), 0),
                "partPct": pct(c_gommes.get(str(a), 0), c_annee.get(str(a), 0)),
            }
            for a in ANNEES
        ],
    }

    mg: list[tuple[dict[str, str], list[str]]] = []
    for r in actives:
        sels = list(dict.fromkeys(str(x).strip() for x in liste_json(r.get("nutriments")) if RX_MG.search(str(x))))
        if sels or RX_MG.search(r.get("nom_commercial") or ""):
            mg.append((r, sels))
    n_mg = len(mg)
    c_fam, c_sel, c_add_mg, mono = (collections.Counter() for _ in range(4))
    multi = sans_sel = sans_add_mg = 0
    for r, sels in mg:
        c_sel.update(sels)
        fams: set[str] = set()
        for s in sels:
            fams.update(FAMILLES_MG.get(s, ("autre",)))
        c_fam.update(fams)
        if not sels:
            sans_sel += 1
        elif len(sels) == 1 and len(fams) == 1:
            mono[next(iter(fams))] += 1
        else:
            multi += 1
        adds = additifs_de(r)
        c_add_mg.update(adds)
        if not adds:
            sans_add_mg += 1
    n_sel = n_mg - sans_sel
    dgal_mg = {
        "totalActivesMagnesium": n_mg,
        "nbAvecSelDeclare": n_sel,
        "nbSansSelDeclare": sans_sel,
        "familles": [
            {"famille": f, "libelle": LIBELLES_FAMILLES[f], "n": c_fam.get(f, 0), "partPct": pct(c_fam.get(f, 0), n_sel)}
            for f in ORDRE_FAMILLES
        ],
        "monoSel": {
            "oxyde_marin": mono.get("oxyde_marin", 0),
            "bisglycinate": mono.get("bisglycinate", 0),
            "citrate": mono.get("citrate", 0),
            "autresMonoSel": sum(n for f, n in mono.items() if f not in ("oxyde_marin", "bisglycinate", "citrate")),
        },
        "partMonoOxydeMarinPct": pct(mono.get("oxyde_marin", 0), n_sel),
        "partMonoBisglycinatePct": pct(mono.get("bisglycinate", 0), n_sel),
        "nbMultiSels": multi,
        "partMultiSelsPct": pct(multi, n_sel),
        "detailSelsDeclares": [{"sel": s, "n": n} for s, n in c_sel.most_common()],
        "nbSansAdditifsMagnesium": sans_add_mg,
        "partSansAdditifsMagnesium": pct(sans_add_mg, n_mg),
        "top5AdditifsMagnesium": top_additifs(c_add_mg, n_mg, 5),
    }

    return {
        "source": SOURCE,
        "sourceUrl": SOURCE_URL,
        "dateSource": date_source,
        "avertissements": [
            f"{seul_palmitate} déclarations actives ont pour seul nutriment « 6-palmitate de L-ascorbyl » ; comptées telles quelles.",
            f"Année {derniere_decision[:4]} partielle : décisions jusqu'au {derniere_decision}." if derniere_decision else "",
        ],
        "marche_france": marche,
        "magnesium_dgal": dgal_mg,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Parse DGAL Compl'Alim CSV export into aggregated barometer JSON.")
    ap.add_argument("--csv", required=True, help="Path to Compl'Alim declarations CSV (semicolon-delimited)")
    ap.add_argument("--date", default="2026-12-07", help="Export date (YYYY-MM-DD)")
    ap.add_argument("--output", help="Optional path to write JSON output")
    args = ap.parse_args()
    result = analyser_csv(args.csv, date_source=args.date)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        Path(args.output).write_text(text, encoding="utf-8")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
