#!/usr/bin/env python3
"""Filter and rank the Greek motorcycle shortlist.

    python3 skill/query.py --max-price 7000 --min-hp 45 --sort value
    python3 skill/query.py --category adventure --max-kg 200 --road-legal
    python3 skill/query.py --a2 --json

Standard library only; reads ../models_specs.csv from the repo root.
"""
import argparse, csv, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
DEFAULT = HERE.parent / "models_specs.csv"

COLUMNS = ["brand", "model", "category", "horsepower_hp", "weight_kg", "weight_basis",
           "fuel_l_per_100km", "price_eur", "price_max_eur", "torque_nm", "engine_cc",
           "a2_legal", "family", "flags"]
ALIASES = {"hp": "horsepower_hp", "weight": "weight_kg", "fuel": "fuel_l_per_100km",
           "price": "price_eur", "cc": "engine_cc", "torque": "torque_nm"}


def num(v):
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return None


def load(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def main(argv=None):
    p = argparse.ArgumentParser(description="Query the Greek >40 hp / <EUR 8,500 shortlist.")
    p.add_argument("--file", default=str(DEFAULT))
    p.add_argument("--min-price", type=float)
    p.add_argument("--max-price", type=float)
    p.add_argument("--min-hp", type=float, default=40.0)
    p.add_argument("--max-kg", type=float)
    p.add_argument("--max-fuel", type=float)
    p.add_argument("--category")
    p.add_argument("--brand")
    p.add_argument("--model")
    p.add_argument("--a2", action="store_true", help="A2-legal on its quoted weight only")
    p.add_argument("--road-legal", action="store_true", help="drop off-road competition bikes")
    p.add_argument("--exclude-borderline", action="store_true",
                   help="enforce a literal >40 hp (drops the 40 PS = 39.5 hp rows)")
    p.add_argument("--sort", default="value",
                   choices=["price", "hp", "value", "fuel", "weight"])
    p.add_argument("--limit", type=int)
    p.add_argument("--columns", help="comma-separated column names; hp/weight/fuel/price aliases work")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)

    rows = load(args.file)
    if not rows:
        sys.exit(f"no rows in {args.file}")

    def keep(r):
        hp, kg = num(r["horsepower_hp"]), num(r["weight_kg"])
        fuel, price = num(r["fuel_l_per_100km"]), num(r["price_eur"])
        if args.exclude_borderline and "40 PS" in r["flags"]:
            return False
        if hp is None or hp < args.min_hp:
            return False
        if args.min_price and price < args.min_price:
            return False
        if args.max_price and price > args.max_price:
            return False
        if args.max_kg and (kg is None or kg > args.max_kg):
            return False
        if args.max_fuel and (fuel is None or fuel > args.max_fuel):
            return False
        if args.category and args.category.lower() not in r["category"].lower():
            return False
        if args.brand and args.brand.lower() not in r["brand"].lower():
            return False
        if args.model and args.model.lower() not in r["model"].lower():
            return False
        if args.a2 and r["a2_legal"] != "yes":
            return False
        if args.road_legal and ("not road-registerable" in r["flags"] or r["category"] == "Off-road"):
            return False
        return True

    sel = [r for r in rows if keep(r)]
    key = {
        "price": lambda r: (num(r["price_eur"]), r["model"]),
        "hp": lambda r: (-num(r["horsepower_hp"]), num(r["price_eur"])),
        "value": lambda r: (-num(r["horsepower_hp"]) / num(r["price_eur"]), r["model"]),
        "fuel": lambda r: (num(r["fuel_l_per_100km"]) or 99, num(r["price_eur"])),
        "weight": lambda r: (num(r["weight_kg"]) or 999, num(r["price_eur"])),
    }[args.sort]
    sel.sort(key=key)
    if args.limit:
        sel = sel[: args.limit]

    cols = COLUMNS
    if args.columns:
        cols = [ALIASES.get(c.strip(), c.strip()) for c in args.columns.split(",")]
        missing = [c for c in cols if c not in rows[0]]
        if missing:
            sys.exit(f"unknown column(s): {', '.join(missing)}")

    if args.json:
        print(json.dumps([{c: r[c] for c in cols} for r in sel], indent=1, ensure_ascii=False))
        return

    widths = {c: max(len(c), *(len(str(r[c])) for r in sel)) if sel else len(c) for c in cols}
    print("  ".join(c.ljust(widths[c]) for c in cols))
    print("  ".join("-" * widths[c] for c in cols))
    for r in sel:
        print("  ".join(str(r[c]).ljust(widths[c]) for c in cols))
    print(f"\n{len(sel)} of {len(rows)} models · snapshot 11 Dec 2026 · prices incl. VAT/ETT, dealer fees extra")


if __name__ == "__main__":
    main()
