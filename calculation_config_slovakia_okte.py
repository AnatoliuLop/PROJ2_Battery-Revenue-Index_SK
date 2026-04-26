import argparse
import copy
import datetime
import os
import traceback

import pandas as pd

import analysismodes.single_market_analysis as sm


def build_battery_config(energy, cycles):
    battery_config = {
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
    battery_config["aging_costs"] = (
        battery_config["costs"]
        * 1000
        / (battery_config["service_life"] * battery_config["cycle_limit"] * 365)
    )
    return battery_config


def build_market_config(da_delivery_hours):
    return {
        "DA": {
            "t_delivery": da_delivery_hours,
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
    }


def parse_list(raw):
    return [int(item.strip()) for item in raw.split(",") if item.strip()]


def main():
    parser = argparse.ArgumentParser(
        description="Run the Slovak OKTE-only battery revenue index."
    )
    parser.add_argument("--start-day", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end-day", required=True, help="YYYY-MM-DD")
    parser.add_argument("--energies", default="1,2", help="Comma-separated MWh values")
    parser.add_argument("--cycles", default="1,2", help="Comma-separated cycle limits")
    parser.add_argument(
        "--da-delivery-hours",
        type=float,
        default=0.25,
        help="Use 0.25 for modern 15-minute DAM, 1 for older hourly DAM.",
    )
    args = parser.parse_args()

    day_list = (
        pd.date_range(start=args.start_day, end=args.end_day, freq="D")
        .strftime("%Y-%m-%d")
        .tolist()
    )
    market_list = ["DA", "IDA1", "ID1", "IMB"]
    current_date = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M")

    for energy in parse_list(args.energies):
        for cycles in parse_list(args.cycles):
            battery_config = build_battery_config(energy, cycles)
            market_config = build_market_config(args.da_delivery_hours)
            result_folder = os.path.join(
                "results",
                f"Slovakia_OKTE_results_{current_date}_{energy}_{cycles}",
            )
            os.makedirs(result_folder, exist_ok=True)

            for day in day_list:
                try:
                    sm.process_day(
                        day,
                        copy.deepcopy(battery_config),
                        copy.deepcopy(market_config),
                        result_folder,
                        market_list,
                    )
                except Exception as exc:
                    print(f"Error for day {day}: {exc}")
                    print(traceback.format_exc())


if __name__ == "__main__":
    main()
