import argparse
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

import pandas as pd


ISOT_BASE = "https://isot.okte.sk/api/v1"
ISZO_BASE = "https://iszo.okte.sk/api/v1"


def fetch_json(url):
    with urlopen(url, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def ensure_market_dir(workspace, market):
    path = workspace / "marketdata" / market
    path.mkdir(parents=True, exist_ok=True)
    return path


def write_raw(workspace, name, data):
    raw_dir = workspace / "raw"
    raw_dir.mkdir(exist_ok=True)
    with open(raw_dir / name, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


def day_range(start, end):
    return pd.date_range(start=start, end=end, freq="D").strftime("%Y-%m-%d").tolist()


def local_ts(day, period, minutes):
    return pd.Timestamp(day) + pd.Timedelta(minutes=minutes * (int(period) - 1))


def download_dam(workspace, start, end):
    query = urlencode({"deliveryDayFrom": start, "deliveryDayTo": end})
    data = fetch_json(f"{ISOT_BASE}/dam/results?{query}")
    write_raw(workspace, f"okte_dam_{start}_{end}.json", data)

    by_day = {}
    for row in data:
        by_day.setdefault(row["deliveryDay"], []).append(row)

    for day, rows in by_day.items():
        minutes = 15 if max(row["period"] for row in rows) > 24 else 60
        records = [
            {"timestamp": local_ts(day, row["period"], minutes), "price": row["price"]}
            for row in sorted(rows, key=lambda item: item["period"])
        ]
        df = pd.DataFrame(records).set_index("timestamp")
        df.to_csv(ensure_market_dir(workspace, "DA") / f"DA_{day}.csv")


def download_ida1(workspace, start, end):
    query = urlencode({"deliveryDayFrom": start, "deliveryDayTo": end, "auction": "IDA1"})
    data = fetch_json(f"{ISOT_BASE}/ida/results?{query}")
    write_raw(workspace, f"okte_ida_{start}_{end}.json", data)

    by_day = {}
    for row in data:
        if row.get("auction") == "IDA1":
            by_day.setdefault(row["deliveryDay"], []).append(row)

    for day, rows in by_day.items():
        records = [
            {"timestamp": local_ts(day, row["period"], 15), "0": row["price"]}
            for row in sorted(rows, key=lambda item: item["period"])
        ]
        df = pd.DataFrame(records).set_index("timestamp")
        df.to_csv(ensure_market_dir(workspace, "IDA1") / f"IDA1 {day}.csv")


def download_id1_proxy(workspace, start, end):
    query = urlencode(
        {"deliveryDayFrom": start, "deliveryDayTo": end, "productType": 15}
    )
    data = fetch_json(f"{ISOT_BASE}/idm/results?{query}")
    write_raw(workspace, f"okte_idm_{start}_{end}.json", data)

    by_day = {}
    for row in data:
        by_day.setdefault(row["deliveryDay"], []).append(row)

    for day, rows in by_day.items():
        records = []
        for row in sorted(rows, key=lambda item: item["period"]):
            price = row.get("lastPrice")
            if price is None:
                price = row.get("priceWeightedAverage")
            if price is None:
                price = row.get("priceAverage")
            for quarter in range(4):
                records.append(
                    {
                        "timestamp": local_ts(day, row["period"], 60)
                        + pd.Timedelta(minutes=15 * quarter),
                        "price": price,
                    }
                )
        df = pd.DataFrame(records).set_index("timestamp")
        df.to_csv(ensure_market_dir(workspace, "ID1") / f"ID1_{day}.csv")


def download_imbalance(workspace, start, end, evaluation_type):
    query = urlencode(
        {"datefrom": start, "dateto": end, "evaluationtype": evaluation_type}
    )
    data = fetch_json(f"{ISZO_BASE}/SystemImbalance?{query}")
    write_raw(workspace, f"okte_system_imbalance_{evaluation_type}_{start}_{end}.json", data)

    for day_block in data:
        day = day_block.get("deliveryDay") or day_block.get("date")
        if not day:
            continue
        day = str(day)[:10]
        records = []
        for row in sorted(day_block.get("periods", []), key=lambda item: item["period"]):
            price = row.get("isp")
            records.append(
                {"timestamp": local_ts(day, row["period"], 15), "price": price}
            )
        if records:
            df = pd.DataFrame(records).set_index("timestamp")
            df.to_csv(ensure_market_dir(workspace, "IMB") / f"IMB_{day}.csv")


def download_demand_supply_balance(workspace, start, end):
    query = urlencode({"datefrom": start, "dateto": end})
    data = fetch_json(f"{ISZO_BASE}/DemandSupplyBalance?{query}")
    write_raw(workspace, f"okte_demand_supply_balance_{start}_{end}.json", data)

    by_day = {}
    for row in data:
        day = str(row.get("date", ""))[:10]
        if day:
            by_day.setdefault(day, []).append(row)

    out_dir = ensure_market_dir(workspace, "DemandSupplyBalance")
    for day, rows in by_day.items():
        records = []
        for row in sorted(rows, key=lambda item: item["period"]):
            records.append(
                {
                    "timestamp": local_ts(day, row["period"], 15),
                    "supply": row.get("supply"),
                    "demand": row.get("demand"),
                    "balance": row.get("balance"),
                }
            )
        pd.DataFrame(records).set_index("timestamp").to_csv(
            out_dir / f"DemandSupplyBalance_{day}.csv"
        )


def main():
    parser = argparse.ArgumentParser(
        description="Download public Slovak OKTE/ISZO data into marketdata/."
    )
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--start", required=True, help="YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="YYYY-MM-DD")
    parser.add_argument(
        "--markets",
        nargs="+",
        default=["DA", "IDA1", "ID1", "IMB"],
        choices=["DA", "IDA1", "ID1", "IMB", "DSB"],
    )
    parser.add_argument(
        "--imb-evaluation-type",
        default="final",
        choices=["preliminarydaily", "regulardaily", "decadal", "monthly", "final"],
    )
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    downloaded = []
    if "DA" in args.markets:
        download_dam(workspace, args.start, args.end)
        downloaded.append("DA")
    if "IDA1" in args.markets:
        download_ida1(workspace, args.start, args.end)
        downloaded.append("IDA1")
    if "ID1" in args.markets:
        download_id1_proxy(workspace, args.start, args.end)
        downloaded.append("ID1 proxy")
    if "IMB" in args.markets:
        download_imbalance(workspace, args.start, args.end, args.imb_evaluation_type)
        downloaded.append("IMB")
    if "DSB" in args.markets:
        download_demand_supply_balance(workspace, args.start, args.end)
        downloaded.append("Demand/Supply Balance")

    print(f"Downloaded {', '.join(downloaded)} for {args.start}..{args.end}")


if __name__ == "__main__":
    main()
