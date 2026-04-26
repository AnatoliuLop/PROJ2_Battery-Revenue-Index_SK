import argparse
import math
from pathlib import Path

import pandas as pd
import pulp


MARKET_FILES = {
    "DA": ("marketdata/DA/DA_{day}.csv", "price"),
    "IDA1": ("marketdata/IDA1/IDA1 {day}.csv", "0"),
    "IDM": ("marketdata/ID1/ID1_{day}.csv", "price"),
    "IMB": ("marketdata/IMB/IMB_{day}.csv", "price"),
}


def read_prices(day, market):
    template, column = MARKET_FILES[market]
    path = Path(template.format(day=day))
    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path, parse_dates=["timestamp"])
    df = df.dropna(subset=[column]).sort_values("timestamp")
    if df.empty:
        raise ValueError(f"No prices in {path}")

    return df[["timestamp", column]].rename(columns={column: "price"})


def optimize_day(prices, energy_mwh, power_mw, cycles, efficiency, start_soc):
    n = len(prices)
    dt = 0.25
    charge_eff = math.sqrt(efficiency)
    discharge_eff = math.sqrt(efficiency)
    max_discharge_energy = cycles * energy_mwh

    model = pulp.LpProblem("battery_arbitrage", pulp.LpMaximize)
    charge = pulp.LpVariable.dicts("charge_mw", range(n), lowBound=0, upBound=power_mw)
    discharge = pulp.LpVariable.dicts(
        "discharge_mw", range(n), lowBound=0, upBound=power_mw
    )
    soc = pulp.LpVariable.dicts("soc_mwh", range(n + 1), lowBound=0, upBound=energy_mwh)

    model += soc[0] == start_soc * energy_mwh
    model += soc[n] == start_soc * energy_mwh
    model += (
        pulp.lpSum(discharge[t] * dt for t in range(n)) <= max_discharge_energy
    )

    for t in range(n):
        model += (
            soc[t + 1]
            == soc[t]
            + charge[t] * charge_eff * dt
            - discharge[t] * (1 / discharge_eff) * dt
        )

    model += pulp.lpSum(
        prices[t] * (discharge[t] - charge[t]) * dt for t in range(n)
    )

    solver = pulp.PULP_CBC_CMD(msg=False)
    status = model.solve(solver)
    if pulp.LpStatus[status] != "Optimal":
        raise RuntimeError(f"LP status: {pulp.LpStatus[status]}")

    rows = []
    revenue = 0.0
    for t, price in enumerate(prices):
        charge_mw = float(charge[t].value() or 0)
        discharge_mw = float(discharge[t].value() or 0)
        interval_revenue = price * (discharge_mw - charge_mw) * dt
        revenue += interval_revenue
        rows.append(
            {
                "price_eur_mwh": price,
                "charge_mw": charge_mw,
                "discharge_mw": discharge_mw,
                "soc_start_mwh": float(soc[t].value() or 0),
                "soc_end_mwh": float(soc[t + 1].value() or 0),
                "interval_revenue_eur": interval_revenue,
            }
        )

    return revenue, pd.DataFrame(rows)


def capacity_summary(capacity_dir):
    path = Path(capacity_dir) / "summary_daily_revenue.csv"
    if not path.exists():
        path = Path(capacity_dir) / "daily_capacity_revenue_v2.csv"
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    if "revenue_eur" in df.columns and "revenue" not in df.columns:
        df = df.rename(columns={"revenue_eur": "revenue"})
    df = df[df["market"].isin(["FCR", "aFRR_Capacity"])].copy()
    if "source" not in df.columns:
        df["source"] = "SEPS/Damas"
    if "method" not in df.columns:
        df["method"] = "capacity_formula"
    if "confidence" not in df.columns:
        df["confidence"] = "higher"
    return df[["date", "market", "revenue", "source", "method", "confidence"]]


def write_methodology(path, start_day, end_day, energy, power, cycles, efficiency):
    text = f"""# Slovakia Battery Revenue Index v1 - OKTE LP + SEPS Capacity

Obdobie: {start_day} - {end_day}

Batéria: {energy:g} MWh / {power:g} MW
Limit cyklov: {cycles:g} discharge cyklov za deň
Round-trip efficiency: {efficiency:.3f}

## Čo sa počíta

V1 spája dve časti:

1. SEPS/Damas capacity časť: FCR + aFRR Capacity.
2. OKTE price benchmark: DA, IDA1, IDM a IMB cez LP optimalizáciu batérie.

## OKTE LP vzorec

Pre každý 15-minútový interval sa optimalizujú premenné:

- charge_mw
- discharge_mw
- SOC

Cieľ:

`max sum(price_t * (discharge_t - charge_t) * 0.25h)`

Obmedzenia:

- `0 <= charge_mw <= power_mw`
- `0 <= discharge_mw <= power_mw`
- `0 <= SOC <= energy_mwh`
- `SOC_end = SOC_start`, aby denný výsledok nebol umelo nafúknutý vybitím batérie na konci dňa
- `sum(discharge_mw * 0.25h) <= cycles * energy_mwh`
- účinnosť je aplikovaná v SOC rovnici cez symetrickú odmocninu z round-trip efficiency

## Dôvera k výsledkom

FCR a aFRR Capacity majú vyššiu dôveru, lebo ide o priamy výpočet z kapacitných cien.

DA, IDA1 a IDM sú benchmark s dokonalou znalosťou cien. Ukazujú horný odhad hodnoty volatility, nie reálny trading bot.

IMB je experimentálny. Imbalance settlement price nie je bežný obchodný trh; výsledok ukazuje hodnotu cenového signálu, ale bez pravidiel BRP/settlement stratégie ho nemožno považovať za plne obchodovateľný revenue.

## Dáta

OKTE:

- DA: marketdata/DA
- IDA1: marketdata/IDA1
- IDM: marketdata/ID1
- IMB: marketdata/IMB

SEPS/Damas:

- FCR: marketdata/FCR
- aFRR Capacity: marketdata/aFRR_capacity
"""
    path.write_text(text, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(
        description="Run Slovakia v1: explainable LP benchmark for OKTE markets plus capacity summary."
    )
    parser.add_argument("--start-day", required=True)
    parser.add_argument("--end-day", required=True)
    parser.add_argument("--energy", type=float, default=1)
    parser.add_argument("--power", type=float, default=1)
    parser.add_argument("--cycles", type=float, default=1)
    parser.add_argument("--efficiency", type=float, default=0.95)
    parser.add_argument("--start-soc", type=float, default=0.5)
    parser.add_argument(
        "--markets", default="DA,IDA1,IDM,IMB", help="Comma-separated OKTE markets"
    )
    parser.add_argument(
        "--capacity-results",
        default="results/slovakia_v0_march_capacity_1_1",
        help="Folder containing capacity summary_daily_revenue.csv",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="Output folder. Defaults to reports/slovakia_v1_<start>_<end>.",
    )
    args = parser.parse_args()

    out_dir = Path(
        args.output
        or f"reports/slovakia_v1_{args.start_day}_{args.end_day}_{args.energy:g}_{args.power:g}"
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    markets = [item.strip() for item in args.markets.split(",") if item.strip()]
    daily_rows = []

    for day in pd.date_range(args.start_day, args.end_day).strftime("%Y-%m-%d"):
        for market in markets:
            print(f"Optimizing {day} {market}")
            df = read_prices(day, market)
            revenue, schedule = optimize_day(
                df["price"].astype(float).tolist(),
                args.energy,
                args.power,
                args.cycles,
                args.efficiency,
                args.start_soc,
            )
            schedule.insert(0, "timestamp", df["timestamp"].values)
            schedule.insert(0, "market", market)
            schedule.insert(0, "date", day)
            schedule.to_csv(out_dir / f"schedule_{market}_{day}.csv", index=False)
            daily_rows.append(
                {
                    "date": day,
                    "market": market,
                    "revenue": revenue,
                    "source": "OKTE",
                    "method": "lp_perfect_foresight",
                    "confidence": "benchmark" if market != "IMB" else "experimental",
                }
            )

    okte_summary = pd.DataFrame(daily_rows)
    capacity = capacity_summary(args.capacity_results)
    combined = pd.concat([capacity, okte_summary], ignore_index=True)
    combined.to_csv(out_dir / "daily_revenue_v1.csv", index=False)

    monthly = (
        combined.groupby(["market", "source", "method", "confidence"])["revenue"]
        .agg(["count", "sum", "mean", "min", "max"])
        .reset_index()
        .round(3)
    )
    monthly.to_csv(out_dir / "monthly_summary_v1.csv", index=False)
    write_methodology(
        out_dir / "methodology_v1.md",
        args.start_day,
        args.end_day,
        args.energy,
        args.power,
        args.cycles,
        args.efficiency,
    )

    print(monthly.to_string(index=False))
    print(f"V1 report: {out_dir}")


if __name__ == "__main__":
    main()
