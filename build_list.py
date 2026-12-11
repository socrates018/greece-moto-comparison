#!/usr/bin/env python3
"""Build the Greece >40 PS / <EUR 8,500 new-motorcycle shortlist.

Input : models138.json  (scraped from athenianrider.gr buying guide, checked 11 Dec 2026)
Output: models.csv, models.md
"""
import json, re, csv, pathlib

HERE = pathlib.Path(__file__).parent
RAWS = json.load(open(HERE / "models138.json", encoding="utf-8"))

# Royal Enfield lists every colour as its own SKU. Collapse to families.
RE_FAMILIES = [
    ("GUERRILLA 450", ["GUERILLA", "GUERRILLA"]),
    ("HIMALAYAN 450", ["HIMALAYAN"]),
    ("INTERCEPTOR 650", ["INTERCEPTOR"]),
    ("CONTINENTAL GT 650", ["CONTINENTAL GT"]),
    ("SHOTGUN 650", ["SHOTGUN"]),
    ("SUPER METEOR 650", ["SUPER METEOR"]),
    ("BEAR 650", ["BEAR 650"]),
    ("CLASSIC 650", ["CLASSIC 650"]),
]
COLOR_TOKENS = {
    "RED", "BLACK", "BLUE", "GREEN", "WHITE", "GREY", "GRAY", "SILVER", "SAND",
    "ORANGE", "BROWN", "YELLOW", "GOLD", "PETROL", "PLASMA", "KAMET", "MANA",
    "HANLE", "KAZA", "POPPY", "SLATE", "BRAVA", "SMOKE", "SHADOW", "VALLAM",
    "CANYON", "SUNSET", "ROCKER", "BARCELONA", "PEARL", "RAY", "MARK2",
    "STENCIL", "DRILL", "BOARDWALK", "HONEY", "GOLDEN", "CELESTIAL",
    "INTERSTELLAR", "ASTRAL", "TUBELESS", "TFT", "SHEET", "METAL", "STRIP",
    "WITH", "ASH", "PLAYA", "SALT", "TWO", "FOUR", "NINE", "WILD", "CHROME",
    "SPECIAL", "EDITION", "TRIBUTE", "TRIPLE", "MR.", "CLEAN", "WHITE.",
}

BRAND_DISPLAY = {
    "CFMOTO": "CFMOTO", "KTM": "KTM", "QJMOTOR": "QJMOTOR", "SWM": "SWM",
    "BMW": "BMW", "SYM": "SYM", "KOVE": "KOVE", "VOGE": "VOGE", "ZONTES": "ZONTES",
    "HONDA": "Honda", "YAMAHA": "Yamaha", "SUZUKI": "Suzuki", "KAWASAKI": "Kawasaki",
    "TRIUMPH": "Triumph", "APRILIA": "Aprilia", "BENELLI": "Benelli",
    "MORBIDELLI": "Morbidelli", "HYOSUNG": "Hyosung", "CYCLONE": "Cyclone",
    "DAYTONA": "Daytona", "PHELON AND MOORE": "Phelon & Moore",
    "PHELON  AND MOORE": "Phelon & Moore", "ROYAL ENFIELD": "Royal Enfield",
    "MOTO MORINI": "Moto Morini", "FANTIC": "Fantic", "BAJAJ": "Bajaj",
    "BENDA": "Benda", "HUSQVARNA": "Husqvarna", "RIEJU": "Rieju",
}

# Tokens that must stay upper-case when we pretty-print a model name.
KEEP_UPPER = {"ABS", "TFT", "LED", "X", "R", "GT", "SE", "RR", "SR", "ADV", "DS",
              "DSX", "RX", "SX", "PRO", "MAX", "UP", "A2", "TCS", "XSR"}


def canon(brand, model):
    up = model.upper().replace(",", " ").replace("\u03a7", "X")
    if brand == "ROYAL ENFIELD":
        for label, keys in RE_FAMILIES:
            if any(k in up for k in keys):
                if "CLASSIC" in up and label != "CLASSIC 650":
                    continue
                return label
    toks = [t for t in up.split() if not re.fullmatch(r"MY\d\d", t) and t not in COLOR_TOKENS]
    return " ".join(toks) or up


def strip_variant_suffix(model):
    """'675 NK A2' -> '675 NK' so the A2 listing folds into the same bike."""
    m = re.sub(r"\s+(A2|UP)$", "", model)
    return m


def tidy(name):
    """Uppercase label, minus model-year tags and trailing colour words."""
    toks = name.upper().replace("\u03a7", "X").replace(",", " ").split()
    while toks and (toks[-1] in COLOR_TOKENS or re.fullmatch(r"MY\d\d", toks[-1])):
        toks.pop()
    return " ".join(toks)


def pretty(name):
    """Human title case that keeps bike-code tokens intact."""
    out = []
    for tok in name.replace("/", " / ").split():
        if tok in KEEP_UPPER or any(ch.isdigit() for ch in tok) or tok.isupper() and len(tok) <= 3:
            out.append(tok)
        else:
            out.append(tok[0] + tok[1:].lower())
    s = " ".join(out)
    return s.replace(" / ", "/").replace("Cb", "CB").replace("Cbr", "CBR")


OFFROAD = ("MX 250", "MX 450", "RM-Z", "ENDURO", "SMC", "TXC", "EXC", "F 450 RR")
ADVENTURE = ("ADVENTURE", "TRK", "V-STROM", "VERSYS", "DS ", "DSX", "SRT", "X-CAPE",
             "ALLTRHIKE", "HIMALAYAN", "MAVERICK", "625X", "800X", "700 MT", "700MT",
             "KLE", "F 450 GS", "TUAREG", "TENERE", "AVENTURA", "NX500", "450 MT",
             "703F", "RX 600", "T502X", "450 RALLY", "CAPETOWN")
CRUISER = ("CRUISER", "REBEL", "CMX", "ELIMINATOR", "VULCAN", "CALIBRO", "CHICHILLA",
           "SUPER METEOR", "SHOTGUN", "CL-C", "CL 500", "SRV")
SPORT = ("RS 457", "SR-R", "NINJA", "CBR", " R3", "RC 390", "703RR", "YZF", "SVT",
         "450 SR", "CONTINENTAL GT")
RETRO = ("CLASSIC", "LEONCINO", "SCRAMBLER", "BEAR", "SPEED 400", "TRACKER", "THRUXTON",
         "SEIEMMEZZO", "INTERCEPTOR", "SVARTPILEN", "VITPILEN", "HOKU", "TRIDENT", "CABALLERO", "AC 525X")


def category(model):
    m = model.upper()
    if any(k in m for k in ("MAXSYM", "SCOOTER")):
        return "Scooter"
    if any(k in m for k in ("703T",)):
        return "Sport-touring"
    if any(k in m for k in OFFROAD):
        return "Off-road"
    if any(k in m for k in ADVENTURE):
        return "Adventure"
    if any(k in m for k in CRUISER):
        return "Cruiser"
    if any(k in m for k in SPORT):
        return "Sport"
    if any(k in m for k in RETRO):
        return "Retro / roadster"
    return "Naked"


groups = {}
for r in RAWS:
    key = (r["brand"], canon(r["brand"], r["model"]))
    groups.setdefault(key, []).append(r)

# fold "A2" / "UP" duplicate listings into their base model
merged = {}
for (brand, model), variants in groups.items():
    base = (brand, strip_variant_suffix(model))
    merged.setdefault(base, []).extend(variants)

rows = []
for (brand, model), variants in merged.items():
    prices = sorted({v["price"] for v in variants})
    cc = max((v["cc"] or 0) for v in variants) or None
    ps = max(v["ps"] for v in variants)
    kg = max((v["kg"] or 0) for v in variants) or None
    names = [v["model"] for v in variants]
    display = tidy(model)
    note = ""
    if len({n.upper() for n in names}) > 1 and any("A2" in n.upper() for n in names):
        note = "catalogue also lists an A2 version at the same price"
    rows.append(dict(brand=brand, model=model, display=display, cc=cc, ps=ps, kg=kg,
                     price_min=prices[0], price_max=prices[-1],
                     category=category(model), variants=len(variants),
                     url=variants[0]["url"], urls=[v["url"] for v in variants],
                     source="athenianrider.gr catalogue (11 Dec 2026)", note=note))

# Greek-market rows the athenianrider catalogue does not track.
EXTRA = [
    ("MOTO MORINI", "ALLTRHIKE 450", 449, 44.8, 190, 5990, 6190, "Adventure",
     "motomorini.eu/el + motovinios.gr; HE version €6,190"),
    ("MOTO MORINI", "SEIEMMEZZO 6 1/2 STR", 649, 55, 193, 6590, 6590, "Retro / roadster",
     "motovinios.gr offer, list €7,690"),
    ("MOTO MORINI", "SEIEMMEZZO 6 1/2 SCR", 649, 55, 193, 6590, 6590, "Retro / roadster",
     "motovinios.gr offer, list €7,990"),
    ("MOTO MORINI", "X-CAPE 650", 649, 60, 213, 6890, 7190, "Adventure",
     "motomorini.eu/el"),
    ("MOTO MORINI", "X-CAPE 700", 693, 70, 213, 6790, 7790, "Adventure",
     "alloy €6,790 / spoked €7,190 / Gold €7,790"),
    ("MOTO MORINI", "CALIBRO CUSTOM 700", 693, 69, 200, 7490, 7490, "Cruiser",
     "motomorini.eu/el"),
    ("MOTO MORINI", "CALIBRO BAGGER 700", 693, 69, 200, 8090, 8090, "Cruiser",
     "motomorini.eu/el"),
    ("FANTIC", "CABALLERO 460 SCRAMBLER", 463, 45.6, 150, 7690, 7690, "Retro / roadster",
     "fantic.gr MY25.5 RRP; 463 cc MM460, 45 hp"),
    ("FANTIC", "CABALLERO 460 DELUXE", 463, 45.6, 150, 7890, 7890, "Retro / roadster",
     "fantic.gr MY25.5 RRP; 45 hp"),
    ("FANTIC", "CABALLERO 460 RALLY", 463, 45.6, 150, 8290, 8290, "Retro / roadster",
     "fantic.gr MY25.5 RRP; 45 hp"),
    ("VOGE", "650DS", 652, 48, 199, 6495, 6495, "Adventure",
     "Voge 2026 Greek price list"),
    ("VOGE", "650DSX", 652, 48, 199, 6895, 6895, "Adventure",
     "Voge 2026 Greek price list"),
    ("RIEJU", "AVENTURA 500", 471, 47.6, 196, 7990, 7990, "Adventure",
     "Rieju Hellas (MotoworkZ); 471 cc twin, 47 hp"),
]
EXTRA_URL = {
    "MOTO MORINI": "https://motomorini.eu/el/",
    "FANTIC": "https://www.fantic.gr/",
    "VOGE": "https://www.voge.gr/",
    "RIEJU": "https://rieju.com/en/",
}
for b, m, cc, ps, kg, pmin, pmax, cat, note in EXTRA:
    rows.append(dict(brand=b, model=m, display=tidy(m), cc=cc, ps=ps, kg=kg,
                     price_min=pmin, price_max=pmax, category=cat, variants=1,
                     url=EXTRA_URL.get(b, ""), urls=[],
                     source="importer / manufacturer price list", note=note))

# Verified against official 2026 Greek price lists / dealers.
CORRECT = {
    ("HONDA", "CB 500 HORNET"): dict(price_min=6650, price_max=7190,
                                     note="€6,650 current offer; official list €7,190"),
    ("HONDA", "NX500"): dict(price_min=6990, price_max=7190,
                             note="€6,990 offer; official list €7,190"),
    ("HONDA", "CL 500"): dict(price_max=6750, note="official list €6,750"),
    ("SUZUKI", "V-STROM 650"): dict(note="suzuki.gr list, 27/07/2026"),
    ("KAWASAKI", "Z 650"): dict(note="KSR Hellas 2026 list price"),
    ("SUZUKI", "GSX-8S"): dict(note="catalogue €8,195; suzuki.gr 2026 list is €8,995, i.e. over "
                                   "the cap — verify the offer before committing"),
    ("SUZUKI", "SV-7GX"): dict(note="white version €8,295; black version €8,595 on suzuki.gr"),
    ("KOVE", "800X RALLY"): dict(cc=799, note="cc not printed in catalogue; 799 cc per 800X family"),
    ("QJMOTOR", "SRV 600V"): dict(note="cc not printed in catalogue"),
}
for r in rows:
    r.update(CORRECT.get((r["brand"], r["model"]), {}))
    if r["model"] == "MAVERICK 510X":
        r["note"] = ("same model name as the other Maverick 510X listing, but a different bike: "
                     "Daytona 471 cc vs KOVE 498 cc")

for r in rows:
    r["hp"] = round(r["ps"] * 0.98632, 1)
    r["strict"] = "yes" if r["hp"] > 40 else "borderline"

rows.sort(key=lambda r: (r["price_min"], r["brand"], r["model"]))

FIELDS = ["brand", "model", "category", "cc", "ps", "hp", "strict", "kg",
          "price_min", "price_max", "variants", "url", "source", "note"]
with open(HERE / "models.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    for r in rows:
        w.writerow({k: r.get(k, "") for k in FIELDS})


def euro(v):
    return f"€{v:,}".replace(",", ".")


def num(v, dec=0):
    return "—" if not v else (f"{v:.0f}" if dec == 0 else f"{v:g}")


counts = {}
for r in rows:
    counts.setdefault(r["brand"], []).append(r)

lines = []
A = lines.append
A("# New motorcycles in Greece — over 40 hp and under €8,500")
A("")
A(f"**{len(rows)} models · {len(counts)} brands.** New bikes only, Greek market, prices as "
  "published incl. VAT and registration tax (ΕΤΤ). Snapshot **11 Dec 2026**.")
A("")
A("Filter: **> 40 hp** and **< €8,500**. Greek price lists quote **PS (ίπποι)**, and 40 PS is only "
  "39.5 hp, so anything rated at exactly 40 PS is kept but marked **⚠ borderline** — remove those "
  "rows if you read \"> 40 hp\" literally. Sorted by entry price; `variants` = the trims/colours the "
  "source lists separately, and the price range spans them.")
A("")
A("| # | Brand | Model | Type | cc | PS | hp | kg | Price | Var. |")
A("|---:|---|---|---|---:|---:|---:|---:|---:|---:|")
for i, r in enumerate(rows, 1):
    price = euro(r["price_min"]) if r["price_min"] == r["price_max"] else f"{euro(r['price_min'])}–{euro(r['price_max'])}"
    flag = " ⚠" if r["strict"] == "borderline" else ""
    A(f"| {i} | {BRAND_DISPLAY.get(r['brand'], r['brand'].title())} | {r['display']}{flag} | "
      f"{r['category']} | {num(r['cc'])} | {r['ps']:g} | {r['hp']:g} | {num(r['kg'])} | "
      f"{price} | {r['variants']} |")
A("")
A("**⚠** = 40 PS (39.5 hp) — at or just under the line. **—** = not published in the source.")
A("")
A("## By brand")
A("")
A("| Brand | Models | Cheapest | Dearest |")
A("|---|---:|---:|---:|")
for b in sorted(counts, key=lambda b: -len(counts[b])):
    rs = counts[b]
    A(f"| {BRAND_DISPLAY.get(b, b.title())} | {len(rs)} | "
      f"{euro(min(x['price_min'] for x in rs))} | {euro(max(x['price_max'] for x in rs))} |")
A("")
A("## Sources")
A("")
A("- **athenianrider.gr** new-bike buying guide — 1,393 Greek-market models, prices checked "
  "11 Dec 2026. Queried with `?pmin=40&max=8500` (PS ≥ 40, € ≤ 8,500), which returns 138 listings "
  "across 25 brands; those collapse to the bulk of the table above.")
A("- **Manufacturer / importer 2026 price lists** for models the catalogue misses: motomorini.eu "
  "and motovinios.gr (Moto Morini), fantic.gr MY25.5 RRP (Caballero 460), Voge 2026 list, "
  "suzuki.gr (27/07/2026), KSR Hellas Kawasaki 2026, Rieju Hellas / MotoworkZ (Aventura 500), "
  "Honda and Yamaha Greek lists, motomag.gr and bikeit.gr launch pricing.")
A("- Specs are the catalogue's own cc / PS / kg figures; every hand-added model uses the "
  "manufacturer's published figures.")
A("")
A("## Caveats")
A("")
A("- **Prices are a dated snapshot, not a quote.** Greek lists change with offers, model-year "
  "run-outs and registration-tax (ΕΤΤ) revisions.")
A("- List prices generally **exclude** dealer assembly/transport (typically €140–€250) and "
  "registration/plates; Kawasaki's own 2026 list says so explicitly.")
A("- Dealer and car.gr asking prices can sit below list. Confirm every figure with a dealer.")
A("- **Off-road competition bikes** (KOVE MX, Suzuki RM-Z, KTM enduro/SMC, BMW F 450 RR) meet the "
  "power and price limits but cannot be road-registered.")
A("- Exactly **40 PS** models (Bajaj Dominar 400, Royal Enfield Guerrilla 450 / Himalayan 450, "
  "Triumph Speed 400 / Scrambler 400 X / XC, CFMOTO 450 CL-C, Suzuki RM-Z 250) are ~39.5 hp.")
A("- Some catalogue rows list an **A2 version at the same price with full-power figures** "
  "(CFMOTO 675 NK / 675 SR-R); treat the A2 figure as the homologated 35 kW, not 95 PS.")
A("- Two Suzuki rows need a price check: GSX-8S is €8,995 on the official list (the catalogue's "
  "€8,195 looks like a stock offer) and SV-7GX is €8,295 only in white, €8,595 in black.")
A("- **Excluded after checking**: Ducati, Moto Guzzi, Harley-Davidson, MV Agusta, Bimota, GasGas, "
  "Kymco, Keeway, Piaggio, Peugeot, Royal Alloy, Lifan — no model under €8,500 with ≥ 40 PS in "
  "Greece. Beta, Sherco and Fantic's off-road range are competition-only or above the price cap. "
  "Macbor lands in Greece via MGK Hellenic Motor in 2027 with no Greek prices yet.")
A("")
A("## Appendix — every raw catalogue listing (138)")
A("")
A("The table above merges colours, model years and A2 duplicates. Here is the unmerged source "
  "data, so nothing is lost: `models138.json` holds the same records machine-readable.")
A("")
A("<details>")
A("")
A("| Brand | Listing | cc | PS | kg | Price |")
A("|---|---|---:|---:|---:|---:|")
for r in sorted(RAWS, key=lambda x: (x["brand"], x["model"])):
    A(f"| {BRAND_DISPLAY.get(r['brand'], r['brand'].title())} | {pretty(r['model'])} | "
      f"{num(r['cc'])} | {r['ps']:g} | {num(r['kg'])} | {euro(r['price'])} |")
A("")
A("</details>")
A("")
A("## Model notes")
A("")
for r in rows:
    if r["note"]:
        A(f"- **{BRAND_DISPLAY.get(r['brand'], r['brand'].title())} {r['display']}** — {r['note']}")

(HERE / "models.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print(f"{len(rows)} models, {len(counts)} brands")
