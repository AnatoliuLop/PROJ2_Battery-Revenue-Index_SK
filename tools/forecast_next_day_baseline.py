import argparse
from pathlib import Path

import numpy as np
import pandas as pd


MARKET_FILES = {
    "DA": ("DA", "DA_{day}.csv", "price"),
    "IDA1": ("IDA1", "IDA1 {day}.csv", "0"),
    "ID1": ("ID1", "ID1_{day}.csv", "price"),
    "IMB": ("IMB", "IMB_{day}.csv", "price"),
}


def read_market_day(workspace, market, day):
    folder, pattern, column = MARKET_FILES[market]
    path = workspace / "marketdata" / folder / pattern.format(day=day)
    if not path.exists():
        return None
    df = pd.read_csv(path, index_col=0)
    if column not in df.columns:
        return None
    values = pd.to_numeric(df[column], errors="coerce").to_numpy()
    if len(values) not in {24, 92, 96, 100}:
        return None
    return values


def metric_row(market, target_day, forecast, actual, method, train_days):
    error = forecast - actual
    mae = float(np.nanmean(np.abs(error)))
    rmse = float(np.sqrt(np.nanmean(error**2)))
    denominator = np.where(np.abs(actual) < 1e-9, np.nan, np.abs(actual))
    mape = float(np.nanmean(np.abs(error) / denominator) * 100)
    return {
        "market": market,
        "target_day": target_day,
        "method": method,
        "train_days": train_days,
        "mae": mae,
        "rmse": rmse,
        "mape_percent": mape,
    }


def forecast_market(workspace, market, target_day, lookback_days, method):
    target = pd.Timestamp(target_day)
    train = []
    used_days = []
    for day in pd.date_range(
        end=target - pd.Timedelta(days=1), periods=lookback_days, freq="D"
    ):
        day_str = day.strftime("%Y-%m-%d")
        values = read_market_day(workspace, market, day_str)
        if values is not None:
            train.append(values)
            used_days.append(day_str)

    if not train:
        raise ValueError(f"No training data for {market} before {target_day}")

    expected_len = len(train[-1])
    train = [values for values in train if len(values) == expected_len]
    used_days = used_days[-len(train) :]
    matrix = np.vstack(train)
    if method == "median":
        forecast = np.nanmedian(matrix, axis=0)
    elif method == "mean":
        forecast = np.nanmean(matrix, axis=0)
    else:
        forecast = matrix[-1]

    actual = read_market_day(workspace, market, target_day)
    return forecast, actual, used_days


def main():
    parser = argparse.ArgumentParser(
        description="Baseline next-day forecast for downloaded Slovak market prices."
    )
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--target-day", required=True, help="YYYY-MM-DD")
    parser.add_argument("--lookback-days", type=int, default=14)
    parser.add_argument(
        "--method", choices=["median", "mean", "last_day"], default="median"
    )
    parser.add_argument(
        "--markets",
        nargs="+",
        default=["DA", "IDA1", "ID1", "IMB"],
        choices=["DA", "IDA1", "ID1", "IMB"],
    )
    parser.add_argument("--output-dir", default="results/forecast_baseline")
    args = parser.parse_args()

    workspace = Path(args.workspace).resolve()
    output_dir = workspace / args.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    metrics = []
    for market in args.markets:
        forecast, actual, used_days = forecast_market(
            workspace, market, args.target_day, args.lookback_days, args.method
        )
        index = range(1, len(forecast) + 1)
        out = pd.DataFrame({"period": index, "forecast": forecast})
        if actual is not None:
            out["actual"] = actual
            out["error"] = out["forecast"] - out["actual"]
            metrics.append(
                metric_row(
                    market,
                    args.target_day,
                    forecast,
                    actual,
                    args.method,
                    len(used_days),
                )
            )
        out.to_csv(
            output_dir / f"{args.target_day}_{market}_{args.method}_forecast.csv",
            index=False,
        )

    if metrics:
        metrics_df = pd.DataFrame(metrics)
        metrics_df.to_csv(
            output_dir / f"{args.target_day}_{args.method}_metrics.csv", index=False
        )
        print(metrics_df.to_string(index=False))
    else:
        print("Forecasts written. No actual target-day data found for scoring.")


if __name__ == "__main__":
    main()
