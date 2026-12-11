# TODO

Status: the repo currently ships **one frozen snapshot** (11 Dec 2026, > 40 hp, < €8,500). The
scrape that produced it is not in the repo and the thresholds are baked into the prose. Fixing
that is P0.

## P0 — Run any search, not just this one

The goal: `python3 pipeline.py --min-hp 30 --max-price 6000 --licence A2` produces a complete,
self-consistent dataset for *those* numbers, with no manual steps and no stale prose.

- [ ] **`scrape.py`** — parameterised crawler. `--min-ps --max-ps --max-price --min-price --min-cc
      --max-cc --min-kg --max-kg --licence --type --fuel --brand --market`. Pages 24 at a time
      until exhausted, polite delay, on-disk response cache (`cache/`), resumable after failure.
- [ ] **`pipeline.py --profile <name> [filters]`** — one entry point: scrape → `build_list` →
      `build_specs` → outputs under `out/<profile>/` plus `out/<profile>/profile.json` recording
      every parameter, the source URLs, the snapshot timestamp and the row count.
- [ ] **Derive the prose from the profile.** Titles, README claims and the "115 models / 28 brands"
      sentences must be generated from `profile.json`, so a different profile cannot produce text
      that contradicts its own data.
- [ ] **Port the filters into `skill/query.py`** so the skill can read any profile directory.
- [ ] **Acceptance test:** a profile with a different power floor and price cap runs end-to-end from
      a clean clone and every output changes only where the parameters say it should.

## P1 — Data completeness

- [ ] Fuel consumption for the 17 rows that have none (manufacturer PDFs, importer pages).
- [ ] Weight for the 3 missing rows; verify `weight_basis` per row from the manufacturer instead of
      the hand-written table (the Fantic dry / KTM kerb mix is exactly the trap).
- [ ] Torque for the 12 rows without it.
- [ ] Add **tank capacity** and **derived range** (`tank × 100 / consumption`) — people compare range,
      not l/100 km, and both are cheap to add.
- [ ] Add seat height, service interval, warranty length.
- [ ] Carry the source's own "checked" date per row and warn when a row is older than the snapshot.

## P2 — Price reality

- [ ] **car.gr** new-bike listings for dealer asking prices (plain curl gets 403; needs the stealth
      fetcher). Emit `price_delta` = dealer vs list.
- [ ] Parse importer price-list PDFs directly (KSR/Kawasaki, Suzuki, Honda, Yamaha) instead of
      copying numbers by hand — this is how the GSX-8S and SV-7GX discrepancies were found.
- [ ] **Change tracking:** diff consecutive runs into `changes.md` (new models, price moves, dropped
      models) so a re-run produces something worth reading, not just a new CSV.

## P3 — Robustness

- [ ] Tests: row count matches `profile.json`, `hp == ps * 0.98632`, no row above the price cap or
      below the power floor, every CSV column declared in `schema.json`, no duplicate `(brand, model)`.
- [ ] GitHub Action: weekly re-scrape → run tests → open a PR with the diff. Fail loudly if the
      source markup changes rather than silently emitting an empty or partial dataset.
- [ ] Stdlib schema check in the build (the current `schema.json` is validated by hand, once).

## P4 — Beyond Greece

- [ ] Market abstraction: the same PS-based regulation and the same catalogue shape exist in Italy,
      Spain and Portugal. Parameterise currency, tax/registration line and language.
- [ ] `sources.md`: document each upstream (URL pattern, filter semantics, pagination, quirks) so a
      future agent does not have to reverse-engineer it again.

## Known snags (do not rediscover these)

- Results are **24 per page** and `page` is **not cumulative**.
- `brand=` must be **UPPERCASE**; multi-word brands are concatenated (`ROYALENFIELD`), and some
  spellings return HTTP 400.
- Filter semantics: `pmin` / `pmax` are **PS**, `min` / `max` are **€**, `wmin` / `wmax` are **kg**.
- 138 catalogue listings ≠ 115 models: colours, model years and A2 twins are merged.
- car.gr returns **403** to plain requests.
- Greek list prices exclude dealer assembly/transport; two rows in the current dataset are dealer
  offers, not list prices, and are flagged as such.
