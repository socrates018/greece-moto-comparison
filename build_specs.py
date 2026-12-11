#!/usr/bin/env python3
"""Enrich the shortlist with full specs -> models_specs.csv

Input : models.csv (curated shortlist, with catalogue URLs)
        data/athenianrider-specs.json (per-model specs scraped from the catalogue pages)
Output: models_specs.csv  (column order puts hp, wet weight, fuel use, price first)

Missing fuel figures are filled from a same-brand / same-capacity sibling and
labelled as such in `fuel_source`; nothing is invented.
"""
import csv, json, pathlib, re, statistics

HERE = pathlib.Path(__file__).parent
ROWS = list(csv.DictReader(open(HERE / "models.csv", encoding="utf-8")))
SPECS = json.load(open(HERE / "data" / "athenianrider-specs.json", encoding="utf-8"))

# Figures taken from manufacturer spec sheets, for models the catalogue doesn't page.
MANUAL = {
    ("FANTIC", "CABALLERO 460 SCRAMBLER"): dict(torque_nm=42, fuel=4.2, fuel_source="manufacturer",
                                                cylinders=1, cooling="Liquid-cooled", kg=150,
                                                basis="dry weight (maker)"),
    ("FANTIC", "CABALLERO 460 DELUXE"): dict(torque_nm=42, fuel=4.2, fuel_source="manufacturer",
                                             cylinders=1, cooling="Liquid-cooled", kg=150,
                                             basis="dry weight (maker)"),
    ("FANTIC", "CABALLERO 460 RALLY"): dict(torque_nm=42, fuel=4.2, fuel_source="manufacturer",
                                            cylinders=1, cooling="Liquid-cooled", kg=150,
                                            basis="dry weight (maker)"),
    ("MOTO MORINI", "X-CAPE 700"): dict(torque_nm=68, fuel=4.8, fuel_source="manufacturer",
                                        cylinders=2, cooling="Liquid-cooled", kg=216,
                                        basis="dry weight (maker); 233 kg curb"),
    ("MOTO MORINI", "CALIBRO CUSTOM 700"): dict(torque_nm=68, fuel=5.0, fuel_source="manufacturer",
                                                cylinders=2, cooling="Liquid-cooled", kg=200,
                                                basis="dry weight (maker)"),
    ("MOTO MORINI", "CALIBRO BAGGER 700"): dict(torque_nm=68, fuel=5.0, fuel_source="manufacturer",
                                               cylinders=2, cooling="Liquid-cooled", kg=200,
                                               basis="dry weight (maker)"),
    ("VOGE", "650DS"): dict(torque_nm=60, fuel=4.4, fuel_source="manufacturer", cylinders=1,
                            cooling="Liquid-cooled", kg=219, basis="kerb weight"),
    ("VOGE", "650DSX"): dict(torque_nm=60, fuel=4.2, fuel_source="manufacturer", cylinders=1,
                             cooling="Liquid-cooled", kg=219, basis="kerb weight"),
}


def fnum(v):
    try:
        return float(str(v).split()[0].replace(",", "."))
    except (ValueError, IndexError):
        return None


def spec(row):
    page = SPECS.get(row["url"], {})
    out = dict(torque_nm=fnum(page.get("ov_Torque")), fuel=fnum(page.get("ov_Consumption")),
               cc=fnum(page.get("ov_Engine size")), cylinders=page.get("Cylinders"),
               cooling=page.get("Cooling"), drive=page.get("Transmission"),
               gearbox=page.get("ov_Gearbox"), abs_=page.get("ABS"), tft=page.get("TFT display"),
               a0_100=fnum(page.get("0 - 100 Km/h (sec.)")), a0_50=fnum(page.get("0 - 50 Km/h (sec.)")),
               roll=fnum(page.get("60–120 km/h (sec.), 4th gear")),
               brake=fnum(page.get("100–0 km/h (metres)")))
    out["fuel_source"] = "catalogue" if out["fuel"] else ""
    out["weight_page"] = fnum(page.get("ov_Weight"))
    return out


for r in ROWS:
    s = spec(r)
    m = MANUAL.get((r["brand"], r["model"]), {})
    for k, v in m.items():
        if k == "fuel":
            s["fuel"], s["fuel_source"] = v, m["fuel_source"]
        elif k == "kg":
            r["kg"] = v
        elif k == "basis":
            s["basis"] = v
        else:
            s[k] = v
    r["s"] = s
    r["cc"] = float(r["cc"]) if r["cc"] else (s["cc"] or 0)
    if not r["kg"]:
        r["kg"] = s["weight_page"] or 0

# Verified weight corrections: the catalogue sometimes carries a dry figure.
WEIGHT_FIX = {
    ("KTM", "390 DUKE ABS"): (165, "kerb, KTM spec (catalogue said 139 kg)"),
    ("KTM", "390 ADVENTURE"): (172, "kerb, 2022-24 model (catalogue said 158 kg)"),
}
for r in ROWS:
    fix = WEIGHT_FIX.get((r["brand"], r["model"]))
    if fix:
        r["kg"], r["s"]["basis"] = fix

# ---- fill gaps in fuel consumption from a same-brand, same-capacity sibling ----
pool = {}
for r in ROWS:
    if r["s"]["fuel"]:
        pool.setdefault((r["brand"], round(r["cc"])), []).append(r["s"]["fuel"])
for r in ROWS:
    s = r["s"]
    if not s["fuel"]:
        cand = pool.get((r["brand"], round(r["cc"])))
        if cand:
            s["fuel"] = round(statistics.median(cand), 1)
            s["fuel_source"] = "same-engine sibling"

OFFROAD = ("Off-road",)
DRY_HINT = {"KOVE", "KTM", "SUZUKI", "BMW"}

TRIM_RULES = [
    ("KOVE", "625X PRO", "625X"), ("KOVE", "625X MAX", "625X"),
    ("KOVE", "800X PRO", "800X"), ("KOVE", "800X TOURING", "800X"), ("KOVE", "800X RALLY", "800X"),
    ("BENELLI", "TRK 702 X", "TRK 702"),
    ("MOTO MORINI", "SEIEMMEZZO 6 1/2 SCR", "SEIEMMEZZO 6 1/2"),
    ("MOTO MORINI", "CALIBRO CUSTOM 700", "CALIBRO 700"),
    ("MOTO MORINI", "CALIBRO BAGGER 700", "CALIBRO 700"),
    ("FANTIC", "CABALLERO 460 DELUXE", "CABALLERO 460"),
    ("FANTIC", "CABALLERO 460 RALLY", "CABALLERO 460"),
    ("PHELON AND MOORE", "CAPETOWN 7X", "CAPETOWN 7"),
]


def family(brand, model):
    """Trim family, so SE / E-Clutch / PRO versions can be collapsed if wanted."""
    for b, m, fam in TRIM_RULES:
        if brand == b and model == m:
            return fam
    return re.sub(r"\s+(E-CLUTCH|SE)$", "", model)


out = []
for r in ROWS:
    s = r["s"]
    ps = float(r["ps"])
    hp = round(ps * 0.98632, 1)
    kw = round(ps * 0.7355, 1)
    kg = float(r["kg"]) if r["kg"] else None
    if s.get("basis"):
        basis = s["basis"]
    elif not kg:
        basis = "not published"
    elif r["category"] in OFFROAD:
        basis = "dry weight (competition bike)"
    else:
        basis = "as published (usually kerb)"

    a2 = "yes" if (kw <= 35 and kg and kw / kg <= 0.2) else "no"
    fam = family(r["brand"], r["model"])
    flags = []
    if hp <= 40:
        flags.append("40 PS = 39.5 hp")
    if r["brand"] == "SUZUKI" and r["model"] == "GSX-8S":
        flags.append("official list €8,995 — verify this offer")
    if r["brand"] == "SUZUKI" and r["model"] == "SV-7GX":
        flags.append("€8,295 is the white version; black is €8,595")
    if r["category"] in OFFROAD:
        flags.append("not road-registerable")
    if s["fuel_source"] == "same-engine sibling":
        flags.append("fuel figure borrowed from same-capacity sibling")
    if not s["fuel"]:
        flags.append("no published fuel figure")
    if s["cc"] and abs(s["cc"] - float(r["cc"])) > 5 and float(r["cc"]):
        flags.append(f"catalogue cc {r['cc']:.0f} vs source {s['cc']:.0f}")

    out.append({
        "rank": 0,
        "brand": r["brand"].title() if r["brand"].isupper() else r["brand"],
        "model": r["model"],
        "category": r["category"],
        "horsepower_hp": hp,
        "weight_kg": f"{kg:.0f}" if kg else "",
        "weight_basis": basis,
        "fuel_l_per_100km": s["fuel"] or "",
        "fuel_source": s["fuel_source"] or "not published",
        "price_eur": r["price_min"],
        "price_max_eur": r["price_max"] if r["price_max"] != r["price_min"] else "",
        "price_note": r["note"],
        "power_ps": ps,
        "power_kw": kw,
        "torque_nm": s["torque_nm"] or "",
        "engine_cc": f"{r['cc']:.0f}" if r["cc"] else "",
        "cylinders": s["cylinders"] or "",
        "cooling": s["cooling"] or "",
        "final_drive": s["drive"] or "",
        "gearbox": s["gearbox"] or "",
        "a2_legal": a2,
        "accel_0_100_s": s["a0_100"] or "",
        "accel_0_50_s": s["a0_50"] or "",
        "roll_on_60_120_s": s["roll"] or "",
        "brake_100_0_m": s["brake"] or "",
        "abs": s["abs_"] or "",
        "tft_display": s["tft"] or "",
        "family": fam,
        "listings_merged": r["variants"],
        "flags": " · ".join(flags),
        "source": r["source"],
        "source_url": r["url"],
    })

out.sort(key=lambda x: (float(x["price_eur"]), x["brand"], x["model"]))
for i, x in enumerate(out, 1):
    x["rank"] = i

# pretty brand casing
BRAND = {"Cfmoto": "CFMOTO", "Ktm": "KTM", "Qjmotor": "QJMOTOR", "Swm": "SWM",
         "Bmw": "BMW", "Sym": "SYM", "Kove": "KOVE", "Voge": "VOGE", "Zontes": "ZONTES",
         "Phelon  And Moore": "Phelon & Moore", "Phelon And Moore": "Phelon & Moore"}
for x in out:
    x["brand"] = BRAND.get(x["brand"], x["brand"])

FIELDS = list(out[0].keys())
with open(HERE / "models_specs.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(out)

# Second view: same rows, same columns, re-ordered by horsepower per euro.
by_value = sorted(out, key=lambda x: (-float(x["horsepower_hp"]) / float(x["price_eur"]),
                                      x["brand"], x["model"]))
for i, x in enumerate(by_value, 1):
    x["rank"] = i
with open(HERE / "models_specs_by_value.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(by_value)

withfuel = sum(1 for x in out if x["fuel_l_per_100km"])
print(f"{len(out)} rows, {withfuel} with fuel use, "
      f"{sum(1 for x in out if not x['weight_kg'])} without weight")
