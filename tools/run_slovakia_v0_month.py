import argparse
import copy
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import analysismodes.single_market_analysis as sm


def battery_config(energy, cycles):
    config = {
        "energy": energy,
        "power": 1,
        "cycle_limit": cycles,
        "service_life": 10,
        "efficiency": 0.95,
        "maxSOC": 1,
        "minSOC": 0,
        "startSOC": 0.5,
        "DoD": 1,
        "costs": 250,
    }
    config["aging_costs"] = (
        config["costs"] * 1000 / (config["service_life"] * config["cycle_limit"] * 365)
    )
    return config


def market_config(energy):
    return {
        "DA": {
            "t_delivery": 0.25,
            "power_share": 1,
            "capture_rate": 1,
            "capacity_share": 1,
        },
        "IDA1": {
            "t_delivery": 0.25,
            "power_share": 1,
            "capture_rate": 1,
            "capacity_share": 1,
        },
        "ID1": {
            "t_delivery": 0.25,
            "power_share": 1,
            "capture_rate": 1,
            "capacity_share": 1,
        },
        "IMB": {
            "t_delivery": 0.25,
            "power_share": 1,
            "capture_rate": 1,
            "capacity_share": 1,
        },
        "FCR": {
            "t_delivery": 4,
            "power_share": 1,
            "capture_rate": 1,
            "capacity_share": 1,
            "cycle_share": 0.5,
        },
        "aFRR Capacity": {
            "t_delivery": 4,
            "power_share": min(1, energy / 4),
            "capture_rate": 1,
            "capacity_share": 1,
        },
        "aFRR Energy": {
            "t_delivery": 0.25,
            "power_share": 0,
            "capture_rate": 0,
            "capacity_share": 0,
            "init_position": 0,
            "cycle_share": 0,
        },
    }


def parse_markets(raw):
    if raw.lower() == "all":
        return ["DA", "IDA1", "ID1", "IMB", "FCR", "aFRR Capacity"]
    if raw.lower() == "capacity":
        return ["FCR", "aFRR Capacity"]
    return [item.strip() for item in raw.split(",") if item.strip()]


def collect_summary(result_dir):
    rows = []
    for path in sorted(result_dir.glob("*.json")):
        data = json.loads(path.read_text())
        for market, value in data["results"]["daily_revenue"].items():
            if market != "Total":
                rows.append(
                    {
                        "date": path.name[:10],
                        "market": market,
                        "revenue": float(value),
                        "file": path.name,
                    }
                )
    return pd.DataFrame(rows)


def main():
    parser = argparse.ArgumentParser(description="Run Slovak v0 index for a date range.")
    parser.add_argument("--start-day", required=True)
    parser.add_argument("--end-day", required=True)
    parser.add_argument("--energy", type=float, default=1)
    parser.add_argument("--cycles", type=float, default=1)
    parser.add_argument("--markets", default="all", help="all, capacity, or comma list")
    parser.add_argument("--output", default=None)
    args = parser.parse_args()

    markets = parse_markets(args.markets)
    result_dir = Path(
        args.output
        or f"results/slovakia_v0_{args.start_day}_{args.end_day}_{args.energy:g}_{args.cycles:g}"
    )
    result_dir.mkdir(parents=True, exist_ok=True)

    bconf = battery_config(args.energy, args.cycles)
    mconf = market_config(args.energy)
    for day in pd.date_range(args.start_day, args.end_day).strftime("%Y-%m-%d"):
        print(f"Processing {day}: {', '.join(markets)}")
        sm.process_day(day, copy.deepcopy(bconf), copy.deepcopy(mconf), result_dir, markets)

    summary = collect_summary(result_dir)
    if not summary.empty:
        summary.to_csv(result_dir / "summary_daily_revenue.csv", index=False)
        print(summary.groupby("market")["revenue"].agg(["count", "sum", "mean", "min", "max"]).round(3).to_string())
        print(f"Summary: {result_dir / 'summary_daily_revenue.csv'}")


if __name__ == "__main__":
    main()
