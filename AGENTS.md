# AGENTS.md

Instructions for AI agents working in this repository. A human-facing version is in `README.md`.

## What this is

A dated dataset: **every new motorcycle sold in Greece with > 40 hp and a list price < €8,500**.
Snapshot **11 Dec 2026**, 115 models, 28 brands. There is no application here — only data,
its schema, and the scripts that produce it.

## Pipeline

```
models138.json ──build_list.py──> models.md, models.csv
                                         │
data/athenianrider-specs.json ───────────┴──build_specs.py──> models_specs.csv
                                                              models_specs_by_value.csv
```

- `models138.json` is the raw scrape (138 listings, colours/trim/A2 not merged).
- `models.csv` is the curated shortlist (115 rows, one per model, price ascending).
- `models_specs.csv` is the same 115 rows with 32 spec columns, ordered hp → weight → fuel → price.
- `models_specs_by_value.csv` is row-identical to `models_specs.csv`, ranked by hp per €1,000.
- `schema.json` is the machine-readable column dictionary — read it before parsing anything.

Both scripts use only the Python standard library and make no network calls.

## Invariants (do not "improve" these away)

- **115 rows, 28 brands, price < €8,500, PS ≥ 40.** If a change breaks one of these, it is wrong.
- **`hp = ps * 0.98632`.** Greek lists publish PS, not hp. 40 PS is only 39.5 hp — that is why the
  `strict` / `flags` columns mark nine models `borderline`. Never silently drop or round these.
- **Column order is deliberate** in `models_specs.csv`: horsepower, weight, fuel, price come first
  because that is the comparison the dataset exists for. Do not alphabetise it.
- **No fabricated specs.** Blanks mean "not published", never "unknown but probably X". If you add
  data, cite the source in the row's `note` / `source` field. `fuel_source` and `weight_basis`
  exist to keep borrowed or non-comparable figures visible — preserve them.
- **`weight_basis` before comparing weights.** The set mixes dry and kerb figures (Fantic and Moto
  Morini publish dry, most Japanese makers publish kerb). Sorting `weight_kg` without it produces
  nonsense.
- **`price_eur` is an entry price**; `price_max_eur` is empty when there is one price.

## Editing rules

- **Never hand-edit a generated file.** `models.csv`, `models.md` and both spec CSVs are outputs;
  edits are lost on the next run. Change the generator instead:
  - add or correct a model → the `EXTRA` / `CORRECT` / `WEIGHT_FIX` tables in the two scripts;
  - add a spec figure → the `MANUAL` table in `build_specs.py`;
  - grouping or naming → `canon()` / `tidy()` / `family()` in `build_list.py`.
- After any change, run `build_list.py` then `build_specs.py` and confirm the row count is still
  115 unless the source data genuinely moved.
- Outputs must stay byte-reproducible from the committed inputs.

## Judgement calls already made

- Exactly-40-PS models are **kept and flagged**, not excluded — "> 40 hp" versus "≥ 40 PS" is a
  0.5 hp ambiguity the user should decide, not the dataset.
- Off-road competition bikes (KOVE MX, RM-Z 250, KTM Enduro/SMC, BMW F 450 RR) are included and
  flagged as not road-registerable.
- Importer-only models (Moto Morini, Fantic, Voge, Rieju) are included although the main catalogue
  omits them; their prices carry a source note.
- `a2_legal` is derived mechanically (≤ 35 kW **and** ≤ 0.2 kW/kg). A `no` does not mean no
  restricted version exists.

## Where this is going

`TODO.md` tracks the roadmap. The P0 item matters most: the filters are currently frozen in the
inputs, so a different question ("what is under €6,000 with 30 hp?") needs a re-scrape. If you are
asked to generalise, start there rather than adding special cases to `build_list.py`.

## Do not

- Do not present the prices as current. They are a snapshot with a date in every file.
- Do not merge or rename columns to "clean up" the CSV — downstream readers rely on the schema.
- Do not add estimated fuel consumption, weight or torque to fill blanks.
