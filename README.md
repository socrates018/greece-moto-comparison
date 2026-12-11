# New motorcycles in Greece — > 40 hp, < €8,500

Every **new** motorcycle on sale in Greece that makes **more than 40 hp** and costs **less than
€8,500**, as of **11 December 2026**.

**Result: 115 models across 28 brands.** Full table with specs and prices in
[`models.md`](models.md); the same data as a spreadsheet in [`models.csv`](models.csv).

## Files

| File | What it is |
|---|---|
| `models.md` | The readable list — ranked by price, with brand summary, sources, caveats, per-model notes, and an appendix of all 138 raw catalogue listings. |
| `models.csv` | One row per model, ready to sort/filter: brand, model, type, cc, PS, hp, kg, price range, variants, source URL, note. |
| `models_specs.csv` | **The spec sheet.** 115 models × 32 columns — horsepower, weight, fuel consumption and price first, then torque, kW, cc, cylinders, drive, A2 legality, acceleration/braking, family grouping. |
| `models138.json` | Raw scrape of the source catalogue (unmerged colour/trim listings). |
| `build_list.py` | Regenerates `models.md` and `models.csv` from `models138.json`: `python3 build_list.py`. |
| `models_specs_by_value.csv` | Identical rows and columns to `models_specs.csv`, re-ordered by horsepower per €1,000 (best value first: CFMOTO 675 NK, 13.8 hp/€1k). |
| `build_specs.py` | Regenerates both spec CSVs from `models.csv` + the scraped spec cache. |
| `schema.json` | Column dictionary — types, units, enums and descriptions for all four data files, validated against them. |
| `AGENTS.md` | Invariants and editing rules for AI agents working on the dataset. |
| `llms.txt` | Compact index for LLM crawlers and agents. |
| `TODO.md` | Roadmap — first item is turning the one-off snapshot into a parameterised pipeline for *any* power/price/weight filter. |
| `skill/SKILL.md` + `skill/query.py` | The dataset as a reusable agent skill, with a stdlib CLI (`--max-price`, `--min-hp`, `--max-fuel`, `--sort value|fuel|price|hp|weight`, `--a2`, `--road-legal`, `--json`). |
| `data/athenianrider-specs.json` | Per-model specs (torque, weight, consumption, performance) scraped from the catalogue's model pages — the source of every non-price column. |

## Reproduce it

Pure standard-library Python, no dependencies, no network calls:

```bash
python3 build_list.py    # models138.json      -> models.md, models.csv
python3 build_specs.py   # models.csv + data/   -> models_specs.csv, models_specs_by_value.csv
```

Query it without writing code:

```bash
python3 skill/query.py --max-price 7000 --min-hp 45 --sort value
python3 skill/query.py --category adventure --max-kg 200 --road-legal
```

Re-running either script reproduces the committed files byte-for-byte. To refresh the data,
re-scrape the two upstream pages and replace `models138.json` / `data/athenianrider-specs.json`.

Code is MIT (see `LICENSE`); the figures are a dated snapshot of the cited sources and stay
theirs.

## How it was built

1. **Prices and catalogue specs** — [athenianrider.gr](https://athenianrider.gr/en/buying-guide)
   tracks 1,393 Greek-market models with prices checked 11 Dec 2026. Filtered with
   `?pmin=40&max=8500` (power ≥ 40 PS, price ≤ €8,500), which returns 138 listings across
   25 brands, paged 24 at a time.
2. **Deduplication** — colourways, model years and A2 twin-listings are folded into one row per
   bike; `variants` says how many listings were merged and the price range spans them.
3. **Gap-filling** — models the catalogue doesn't carry were added from importer and manufacturer
   price lists: Moto Morini (motomorini.eu/el, motovinios.gr), Fantic (fantic.gr MY25.5),
   Voge 2026 list, Rieju Hellas / MotoworkZ, Honda, Suzuki (suzuki.gr, 27/07/2026), Kawasaki
   (KSR Hellas 2026), Triumph, Aprilia, BMW, CFMOTO, Royal Enfield.
4. **Cross-check** — filters were re-run per brand to prove no qualifying model was skipped, and
   zero-result brands were checked individually before being excluded.

## Reading the numbers

- **PS vs hp.** Greek price lists publish *PS (ίπποι)*, not hp. 1 PS = 0.98632 hp, so **40 PS =
  39.5 hp**. Models rated at exactly 40 PS are kept but flagged `borderline` in `strict` /
  **⚠** in the table. Drop those 9 rows for a literal "> 40 hp" list.
- **Prices** are recommended retail, **including VAT and registration tax (ΕΤΤ)**, as published.
  They usually **exclude** dealer assembly/transport (€140–€250) and plates.
- **Not road-legal:** the off-road competition models (KOVE MX, Suzuki RM-Z 250, KTM 390
  Enduro/SMC, BMW F 450 RR) fit the power and price limits but have no homologation for the road.
- **A2 listings:** CFMOTO's 675 NK / 675 SR-R appear twice at the same price with full-power
  figures. The A2 bike is restricted to 35 kW — don't read 95 PS there.

## `models_specs.csv`

Column order follows what you actually compare bikes on:

`rank, brand, model, category, **horsepower_hp, weight_kg, weight_basis, fuel_l_per_100km, fuel_source, price_eur**, price_max_eur, price_note, power_ps, power_kw, torque_nm, engine_cc, cylinders, cooling, final_drive, gearbox, a2_legal, accel_0_100_s, accel_0_50_s, roll_on_60_120_s, brake_100_0_m, abs, tft_display, family, listings_merged, flags, source, source_url`

Things worth knowing before you sort on a column:

- **`fuel_l_per_100km` is real data, not an estimate.** 98 of 115 rows carry a published figure. `fuel_source` tells you where it came from: `catalogue` (the Greek spec page), `manufacturer` (maker's own claim), or `same-engine sibling` (the identical engine in another model, flagged in `flags`). 17 rows have no published figure at all and are left empty rather than guessed.
- **`weight_basis` matters.** Makers are inconsistent: some publish kerb (wet), some dry. The column says which — `dry weight (maker)`, `dry weight (competition bike)`, `kerb weight`, `as published (usually kerb)`. Two catalogue figures were plainly wrong and are corrected: KTM 390 Duke 139 kg → **165 kg**, KTM 390 Adventure 158 kg → **172 kg** (both were dry/125-derived numbers).
- **`family`** collapses trims: SE, E-Clutch, PRO/TOURING/RALLY versions share a family. Filter `family` to a single row per bike if you want one line per model; 12 families have more than one trim here.
- **`a2_legal`** is derived from the A2 rule (≤ 35 kW *and* ≤ 0.2 kW/kg on the quoted weight), so a 47 hp/165 kg bike can come out `no` even though a restricted version exists — check the importer.
- **`flags`** collects everything you'd otherwise miss: 40 PS = 39.5 hp, borrowed fuel figures, non-road-legal off-roaders, and the two Suzuki prices that need dealer confirmation.

## Excluded, and why

Checked and genuinely nothing qualifies: Ducati, Moto Guzzi, Harley-Davidson, MV Agusta, Bimota,
GasGas, Kymco, Keeway, Piaggio, Peugeot, Royal Alloy, Lifan. Beta and Sherco are competition-only
in Greece; Fantic's off-road range is over the cap. Macbor arrives in 2027 via MGK Hellenic Motor
with no Greek prices yet.

## Caveat

Greek prices are volatile — offers, model-year run-outs and tax changes move them monthly. Treat
this as a dated snapshot for shortlisting, and confirm the final number with a dealer.
