import json
from pathlib import Path

import pandas as pd


RESULT_DIR = Path("results/slovakia_v0_march_capacity_1_1")
OUT_DIR = Path("reports/march_2026_capacity")
BATTERY = {
    "energy_mwh": 1.0,
    "power_mw": 1.0,
    "fcr_marketable_power_mw": 0.8,
    "afrr_marketable_power_mw": 0.25,
}


def read_fcr(day):
    df = pd.read_csv(Path("marketdata/FCR") / f"FCR_{day}.csv")
    df = df.reset_index(drop=True)
    df["block"] = df.index + 1
    df["fcr_block_price_eur_mw"] = df["GERMANY_SETTLEMENTCAPACITY_PRICE_[EUR/MW]"]
    df["fcr_revenue_eur"] = df["fcr_block_price_eur_mw"] * BATTERY["fcr_marketable_power_mw"]
    return df[["block", "fcr_block_price_eur_mw", "fcr_revenue_eur"]]


def read_afrr(day):
    df = pd.read_csv(Path("marketdata/aFRR_capacity") / f"afrr_capacity_{day}.csv", index_col=0)
    pos = (
        df[df["PRODUCT"].astype(str).str.contains("POS")]
        .reset_index(drop=True)["GERMANY_AVERAGE_CAPACITY_PRICE_[(EUR/MW)/h]"]
    )
    neg = (
        df[df["PRODUCT"].astype(str).str.contains("NEG")]
        .reset_index(drop=True)["GERMANY_AVERAGE_CAPACITY_PRICE_[(EUR/MW)/h]"]
    )
    out = pd.DataFrame(
        {
            "block": range(1, 7),
            "afrr_pos_price_eur_mw_h": pos,
            "afrr_neg_price_eur_mw_h": neg,
        }
    )
    out["afrr_revenue_eur"] = (
        (out["afrr_pos_price_eur_mw_h"] + out["afrr_neg_price_eur_mw_h"])
        * 4
        * BATTERY["afrr_marketable_power_mw"]
    )
    return out


def collect_daily_revenue():
    rows = []
    for path in sorted(RESULT_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        for market, value in data["results"]["daily_revenue"].items():
            if market != "Total":
                rows.append({"date": path.name[:10], "market": market, "revenue_eur": float(value)})
    return pd.DataFrame(rows)


def build_block_report():
    frames = []
    for fcr_file in sorted(Path("marketdata/FCR").glob("FCR_2026-03-*.csv")):
        day = fcr_file.stem.replace("FCR_", "")
        fcr = read_fcr(day)
        afrr = read_afrr(day)
        merged = fcr.merge(afrr, on="block")
        merged.insert(0, "date", day)
        frames.append(merged)
    return pd.concat(frames, ignore_index=True)


def write_markdown(daily, blocks):
    pivot = daily.pivot_table(index="date", columns="market", values="revenue_eur", aggfunc="sum")
    monthly = daily.groupby("market")["revenue_eur"].agg(["count", "sum", "mean", "min", "max"]).round(3)
    sample = blocks[blocks["date"] == "2026-03-01"].round(4)

    text = f"""# FCR a aFRR Capacity report - marec 2026

## Cieľ

Tento report vysvetľuje prvú overiteľnú časť slovenského Battery Revenue Indexu:
výnosy z kapacitných služieb FCR a aFRR Capacity.

## Použité dáta

- Zdroj: SEPS/Damas Energy.
- Súbor: `raw/march_2026/seps/pps_contracts_daily/Kontrakty PpS - denné ...xlsx`.
- Granularita: 15 minút.
- Obdobie: 01.03.2026 - 31.03.2026.
- Použité listy: `FCR`, `aFRR`.

## Batéria

- Energia: {BATTERY['energy_mwh']} MWh.
- Výkon: {BATTERY['power_mw']} MW.
- FCR obchodovateľný výkon: {BATTERY['fcr_marketable_power_mw']} MW.
- aFRR obchodovateľný výkon: {BATTERY['afrr_marketable_power_mw']} MW.

## Vzorce

FCR:

```text
FCR revenue per block = FCR_block_price_EUR_per_MW * 0.8 MW
```

aFRR Capacity:

```text
aFRR revenue per block = (aFRR_UP_price + aFRR_DOWN_price) * 4h * 0.25 MW
```

## Príklad: 2026-03-01

{sample.to_markdown(index=False)}

## Mesačný súhrn

{monthly.to_markdown()}

## Denné výnosy

{pivot.round(3).to_markdown()}

## Interpretácia

Táto časť indexu je najľahšie vysvetliteľná, pretože nejde o obchodovanie
energie, ale o platbu za rezervovanú kapacitu. Výpočet závisí hlavne od ceny
SEPS/Damas, rezervovaného výkonu batérie a dĺžky bloku.

## Obmedzenia

- Jednotky cien v Damas sú v exporte označené ako `€/MWh`. V tomto reporte sa
  interpretujú ako kapacitné ceny `EUR/MW/h` pre aFRR a ako 4-hodinová bloková
  cena po konverzii pre FCR. Toto treba finálne potvrdiť s dokumentáciou SEPS.
- Cross-market optimalizácia ešte nie je zahrnutá.
- aFRR Energy nie je zahrnutá v tomto reporte.
"""
    (OUT_DIR / "capacity_methodology_march_2026.md").write_text(text, encoding="utf-8")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    daily = collect_daily_revenue()
    blocks = build_block_report()
    daily.to_csv(OUT_DIR / "daily_capacity_revenue_march_2026.csv", index=False)
    blocks.to_csv(OUT_DIR / "block_capacity_inputs_march_2026.csv", index=False)
    write_markdown(daily, blocks)
    print(OUT_DIR)
    print(daily.groupby("market")["revenue_eur"].agg(["count", "sum", "mean"]).round(3))


if __name__ == "__main__":
    main()
