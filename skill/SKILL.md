---
name: greece-moto-comparison
description: Query and compare new motorcycles sold in Greece by horsepower, weight, fuel consumption and price. Use when the user asks which new bike to buy in Greece under a budget, wants models above a power figure, compares specific models, looks for the best horsepower per euro, or asks about A2-legal or fuel-efficient options. Ships a dated dataset (115 models, >40 hp, <€8,500, snapshot 11 Dec 2026) plus a stdlib CLI (query.py). Trigger words include "moto", "μηχανή", "μοτοσυκλέτα", "new bike Greece", "under €8,500", "horsepower per euro", "A2", "fuel consumption".
---

# Greece motorcycle comparison

A dated dataset of **every new motorcycle sold in Greece with > 40 hp and a list price < €8,500**
(115 models, 28 brands, snapshot **11 Dec 2026**), plus a CLI to slice it.

## When to use

- "Which new bike should I buy in Greece for under €X?" / "what's the cheapest bike with 45+ hp?"
- Comparisons: hp, weight, fuel use, price, value (hp per €1,000).
- A2 licence questions, fuel-economy shortlists, adventure/naked/cruiser filtering.
- Sanity-checking a quote from a Greek dealer against the published list.

Not for: used bikes, scooters under 40 hp, non-Greek markets, or anything needing live prices —
the data is a snapshot and the user must confirm with a dealer.

## Data

| File | Contents |
|---|---|
| `models_specs.csv` | 115 rows × 32 cols — hp, weight, fuel, price first, then torque, kW, cc, cylinders, drive, A2, performance, `family`, `flags` |
| `models_specs_by_value.csv` | Same rows, ranked by hp per €1,000 |
| `models.csv` | Compact shortlist, one row per model, price ascending |
| `schema.json` | Column dictionary: types, units, enums, nullability |
| `models.md` | Human-readable table, brand summary, per-model notes |

Paths are relative to the repository root (the dataset ships inside this repo).

## Query it

```bash
python3 skill/query.py --max-price 7000 --min-hp 45 --sort value
python3 skill/query.py --category adventure --max-kg 200 --road-legal
python3 skill/query.py --max-fuel 4.5 --limit 10
python3 skill/query.py --a2 --sort price --columns brand,model,horsepower_hp,price_eur
python3 skill/query.py --model "himalayan" --json
```

Flags: `--min-price --max-price --min-hp --max-kg --max-fuel --category --a2 --road-legal
--exclude-borderline --brand --model --sort price|hp|value|fuel|weight --limit --columns --json`.
`--road-legal` drops the off-road competition bikes. `--exclude-borderline` enforces a literal
"> 40 hp".

## Rules that change the answer

1. **PS ≠ hp.** Greek lists publish PS; 1 PS = 0.98632 hp. Nine models are rated exactly 40 PS
   (= 39.5 hp) and carry `flags` / `borderline`. Call that out instead of quietly including or
   dropping them.
2. **`weight_basis` before comparing weights.** Fantic and Moto Morini publish dry figures, most
   Japanese makers publish kerb. A 150 kg dry Fantic is not lighter than a 165 kg kerb KTM in any
   meaningful sense — say which basis you are quoting.
3. **Blank means "not published".** 17 rows have no fuel figure, 3 no weight. Never estimate to
   fill them; say "not published" and, if useful, compare the models that do have figures.
4. **`fuel_source`** marks figures borrowed from an identical engine in another model
   (`same-engine sibling`). Acceptable to use, but disclose it.
5. **Off-roaders** (KOVE MX, RM-Z 250, KTM Enduro/SMC, BMW F 450 RR) cannot be road-registered;
   `--road-legal` filters them.
6. **`a2_legal` is mechanical** (≤ 35 kW and ≤ 0.2 kW/kg). A `no` does not mean no restricted A2
   version exists — check the importer.
7. **`family`** groups trims (SE, E-Clutch, PRO, TOURING, RALLY). When the user wants "models",
   collapse to one row per family; when they want "options", keep the trims.
8. **Prices** include VAT and Greek registration tax (ΕΤΤ), usually exclude dealer assembly and
   plates, and are a snapshot dated 11 Dec 2026 — always state the date.

## Answering

- Lead with the filtered table (brand, model, hp, kg, l/100 km, €), not prose.
- Name the value metric when you rank by it ("13.8 hp per €1,000").
- Flag anything borderline, non-road-legal, or borrowed.
- End with the caveat that prices move and the dealer confirms — once, not on every line.

## Maintaining the data

Do not edit the CSVs by hand. They are generated:

```bash
python3 build_list.py    # models138.json            -> models.md, models.csv
python3 build_specs.py   # models.csv + data/ specs  -> models_specs*.csv
```

See `AGENTS.md` for invariants (115 rows, `hp = ps * 0.98632`, deliberate column order) and the
editing tables (`EXTRA`, `CORRECT`, `WEIGHT_FIX`, `MANUAL`).
