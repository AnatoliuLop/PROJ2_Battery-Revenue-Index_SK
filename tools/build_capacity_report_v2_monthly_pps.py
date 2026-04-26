from pathlib import Path

import pandas as pd


RAW_MONTHLY_DIR = Path("raw/march_2026/seps/pps_monthly_overview")
OUT_DIR = Path("reports/march_2026_capacity_v2_monthly_pps")
OLD_CAPACITY_SUMMARY = Path("reports/march_2026_capacity/daily_capacity_revenue_march_2026.csv")

BATTERY = {
    "energy_mwh": 1.0,
    "power_mw": 1.0,
    "fcr_reserved_power_mw": 0.8,
    "afrr_reserved_power_mw": 0.25,
    "interval_hours": 0.25,
}


def safe_print(value):
    print(str(value).encode("ascii", errors="replace").decode("ascii"))


def numeric(series):
    return pd.to_numeric(series, errors="coerce")


def source_file():
    files = sorted(RAW_MONTHLY_DIR.glob("*.xlsx"))
    if not files:
        raise FileNotFoundError(f"No monthly PpS overview file found in {RAW_MONTHLY_DIR}")
    return files[-1]


def parse_monthly_overview(path):
    sheet = pd.ExcelFile(path).sheet_names[0]
    df = pd.read_excel(path, sheet_name=sheet, header=None, skiprows=2).dropna(how="all")
    df = df.copy()
    df.columns = ["day", "hour", "quarter"] + [f"value_{i}" for i in range(len(df.columns) - 3)]
    df["day"] = df["day"].ffill()
    df["hour"] = df["hour"].ffill()
    df = df[pd.to_numeric(df["hour"], errors="coerce").notna()]

    parsed_day = pd.to_datetime(df["day"], dayfirst=True, errors="coerce")
    df = df[parsed_day.notna()].copy()
    df["day"] = parsed_day[parsed_day.notna()].dt.strftime("%Y-%m-%d")
    df["hour"] = pd.to_numeric(df["hour"], errors="coerce").astype(int)
    df["quarter"] = pd.to_numeric(df["quarter"], errors="coerce").astype(int)
    df["period"] = (df["hour"] - 1) * 4 + df["quarter"]
    df["timestamp"] = pd.to_datetime(df["day"]) + pd.to_timedelta(
        (df["period"] - 1) * 15, unit="min"
    )

    out = pd.DataFrame(
        {
            "date": df["day"],
            "timestamp": df["timestamp"],
            "period": df["period"],
            "fcr_recognized_mw": numeric(df["value_0"]),
            "fcr_price_eur_mw_h": numeric(df["value_1"]),
            "afrr_plus_recognized_mw": numeric(df["value_2"]),
            "afrr_plus_price_eur_mw_h": numeric(df["value_3"]),
            "afrr_minus_recognized_mw": numeric(df["value_4"]),
            "afrr_minus_price_eur_mw_h": numeric(df["value_5"]),
        }
    )

    out["fcr_revenue_eur"] = (
        out["fcr_price_eur_mw_h"]
        * BATTERY["fcr_reserved_power_mw"]
        * BATTERY["interval_hours"]
    )
    out["afrr_capacity_revenue_eur"] = (
        (out["afrr_plus_price_eur_mw_h"] + out["afrr_minus_price_eur_mw_h"])
        * BATTERY["afrr_reserved_power_mw"]
        * BATTERY["interval_hours"]
    )
    return out


def daily_summary(intervals):
    fcr = intervals.groupby("date", as_index=False)["fcr_revenue_eur"].sum()
    fcr["market"] = "FCR"
    fcr = fcr.rename(columns={"fcr_revenue_eur": "revenue_eur"})

    afrr = intervals.groupby("date", as_index=False)["afrr_capacity_revenue_eur"].sum()
    afrr["market"] = "aFRR_Capacity"
    afrr = afrr.rename(columns={"afrr_capacity_revenue_eur": "revenue_eur"})

    daily = pd.concat([fcr, afrr], ignore_index=True)
    daily["source"] = "SEPS/Damas monthly PpS overview"
    daily["method"] = "recognized_capacity_price_formula"
    daily["confidence"] = "higher_after_source_validation"
    return daily[["date", "market", "revenue_eur", "source", "method", "confidence"]]


def compare_with_old(daily):
    if not OLD_CAPACITY_SUMMARY.exists():
        return pd.DataFrame()
    old = pd.read_csv(OLD_CAPACITY_SUMMARY)
    old = old.rename(columns={"revenue_eur": "old_contracts_daily_revenue_eur"})
    new = daily.rename(columns={"revenue_eur": "new_monthly_overview_revenue_eur"})
    merged = new.merge(
        old[["date", "market", "old_contracts_daily_revenue_eur"]],
        on=["date", "market"],
        how="left",
    )
    merged["delta_eur"] = (
        merged["new_monthly_overview_revenue_eur"]
        - merged["old_contracts_daily_revenue_eur"]
    )
    merged["delta_pct"] = (
        merged["delta_eur"] / merged["old_contracts_daily_revenue_eur"] * 100
    )
    return merged


def write_markdown(path, source, intervals, daily, comparison):
    monthly = (
        daily.groupby("market")["revenue_eur"]
        .agg(["count", "sum", "mean", "min", "max"])
        .round(3)
    )
    recognized = intervals.groupby("date").agg(
        fcr_recognized_mw_mean=("fcr_recognized_mw", "mean"),
        fcr_price_mean=("fcr_price_eur_mw_h", "mean"),
        afrr_plus_recognized_mw_mean=("afrr_plus_recognized_mw", "mean"),
        afrr_plus_price_mean=("afrr_plus_price_eur_mw_h", "mean"),
        afrr_minus_recognized_mw_mean=("afrr_minus_recognized_mw", "mean"),
        afrr_minus_price_mean=("afrr_minus_price_eur_mw_h", "mean"),
    ).round(4)
    sample = intervals[intervals["date"] == intervals["date"].min()].head(8).round(4)
    if comparison.empty:
        comparison_summary = "Comparison with old contracts-based report is not available."
    else:
        comparison_summary = comparison.groupby("market")[
            [
                "new_monthly_overview_revenue_eur",
                "old_contracts_daily_revenue_eur",
                "delta_eur",
                "delta_pct",
            ]
        ].agg(["sum", "mean"]).round(3).to_markdown()

    text = f"""# Capacity report v2 - SEPS monthly PpS overview

## Source

Primary file:

`{source}`

This v2 report uses `Mesačný prehľad vyhodnotenia PpS` as the primary source for
FCR and aFRR Capacity because it contains:

- `Obchodne uznaný výkon [MW]`
- `Priemerná cena [€]`

The price is interpreted according to Prevádzkový poriadok as:

```text
EUR / MW reserve / hour
```

## Battery

```text
energy = {BATTERY['energy_mwh']} MWh
power = {BATTERY['power_mw']} MW
FCR reserved power = {BATTERY['fcr_reserved_power_mw']} MW
aFRR reserved power = {BATTERY['afrr_reserved_power_mw']} MW
interval = {BATTERY['interval_hours']} h
```

## Formula

For every 15-minute interval:

```text
FCR interval revenue =
    FCR_price_EUR_MW_h * 0.8 MW * 0.25h

aFRR Capacity interval revenue =
    (aFRR_plus_price_EUR_MW_h + aFRR_minus_price_EUR_MW_h)
    * 0.25 MW * 0.25h
```

## Monthly result

{monthly.to_markdown()}

## Daily recognized capacity and prices

{recognized.to_markdown()}

## First interval sample

{sample.to_markdown(index=False)}

## Comparison with previous contracts-based report

{comparison_summary}

## Interpretation

This report should replace the old capacity calculation based only on
`Kontrakty PpS - denné` when the goal is a more defensible index.

`Kontrakty PpS - denné` remains useful as a contracts/procurement reference, but
`Mesačný prehľad vyhodnotenia PpS` is closer to the evaluated and commercially
recognized capacity.
"""
    path.write_text(text, encoding="utf-8")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    source = source_file()
    intervals = parse_monthly_overview(source)
    daily = daily_summary(intervals)
    comparison = compare_with_old(daily)

    intervals.to_csv(OUT_DIR / "interval_capacity_revenue_v2.csv", index=False)
    daily.to_csv(OUT_DIR / "daily_capacity_revenue_v2.csv", index=False)
    monthly = (
        daily.groupby(["market", "source", "method", "confidence"])["revenue_eur"]
        .agg(["count", "sum", "mean", "min", "max"])
        .reset_index()
        .round(3)
    )
    monthly.to_csv(OUT_DIR / "monthly_capacity_summary_v2.csv", index=False)
    if not comparison.empty:
        comparison.to_csv(OUT_DIR / "comparison_with_contracts_daily_v1.csv", index=False)
    write_markdown(OUT_DIR / "capacity_methodology_v2.md", source, intervals, daily, comparison)

    safe_print(f"Source: {source}")
    print(monthly.to_string(index=False))
    safe_print(f"Report: {OUT_DIR}")


if __name__ == "__main__":
    main()
