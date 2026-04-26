from pathlib import Path

import pandas as pd


RAW = Path("raw/march_2026")
MARKETDATA = Path("marketdata")


def ensure_dir(path):
    path.mkdir(parents=True, exist_ok=True)
    return path


def numeric(series):
    return pd.to_numeric(series, errors="coerce")


def write_price_files(df, market, file_pattern, price_column, output_column="price"):
    out_dir = ensure_dir(MARKETDATA / market)
    df = df.copy()
    df["Delivery day"] = pd.to_datetime(df["Delivery day"]).dt.strftime("%Y-%m-%d")
    for day, day_df in df.groupby("Delivery day"):
        day_df = day_df.sort_values("Period number")
        timestamps = pd.date_range(day, periods=len(day_df), freq="15min")
        out = pd.DataFrame({output_column: numeric(day_df[price_column]).values}, index=timestamps)
        out.index.name = "timestamp"
        out.to_csv(out_dir / file_pattern.format(day=day))


def convert_okte():
    dam_path = next((RAW / "okte" / "dam").glob("*.xlsx"))
    dam = pd.read_excel(dam_path, sheet_name="Results")
    write_price_files(dam, "DA", "DA_{day}.csv", "Price SK (EUR/MWh)")

    ida_path = next((RAW / "okte" / "ida").glob("*.xlsx"))
    ida = pd.read_excel(ida_path, sheet_name="Results 15 min")
    ida1 = ida[ida["Auction"].astype(str).str.upper().eq("IDA1")].copy()
    write_price_files(ida1, "IDA1", "IDA1 {day}.csv", "Price SK (EUR/MWh)", output_column="0")

    idm_path = next((RAW / "okte" / "idm").glob("*.xlsx"))
    idm = pd.read_excel(idm_path, sheet_name="15 min")
    price_col = "Traded Simple Orders Weighted Average (EUR/MWh)"
    if price_col not in idm.columns:
        price_col = "Last price (EUR/MWh)"
    write_price_files(idm, "ID1", "ID1_{day}.csv", price_col)

    imb_path = sorted((RAW / "okte" / "imbalance").glob("SystemImbalance*.xlsx"), key=lambda p: p.stat().st_size)[-1]
    imb = pd.read_excel(imb_path, sheet_name="Data")
    imb = imb.rename(columns={"Date": "Delivery day", "Settlement Term": "Period number"})
    write_price_files(imb, "IMB", "IMB_{day}.csv", "Imbalance Settlement Price (EUR/MWh)")


def load_seps_sheet(path, sheet_name):
    df = pd.read_excel(path, sheet_name=sheet_name, header=None, skiprows=3)
    df = df.dropna(how="all").copy()
    df.columns = ["day", "hour", "quarter"] + [f"value_{i}" for i in range(len(df.columns) - 3)]
    df["day"] = df["day"].ffill()
    df["hour"] = df["hour"].ffill()
    df = df[pd.to_numeric(df["hour"], errors="coerce").notna()]
    df["day"] = pd.to_datetime(df["day"], dayfirst=True).dt.strftime("%Y-%m-%d")
    df["hour"] = pd.to_numeric(df["hour"], errors="coerce").astype(int)
    df["quarter"] = pd.to_numeric(df["quarter"], errors="coerce").astype(int)
    df["period"] = (df["hour"] - 1) * 4 + df["quarter"]
    return df


def convert_seps_capacity():
    contracts_path = next((RAW / "seps" / "pps_contracts_daily").glob("*.xlsx"))

    fcr = load_seps_sheet(contracts_path, "FCR")
    fcr["price_hour"] = numeric(fcr["value_1"])
    out_dir = ensure_dir(MARKETDATA / "FCR")
    for day, day_df in fcr.groupby("day"):
        block_prices = day_df.sort_values("period").groupby((day_df.sort_values("period")["period"] - 1) // 16)["price_hour"].mean()
        out = pd.DataFrame(
            {
                "DATE_FROM": [day] * len(block_prices),
                "GERMANY_SETTLEMENTCAPACITY_PRICE_[EUR/MW]": block_prices.values * 4,
            }
        )
        out.to_csv(out_dir / f"FCR_{day}.csv", index=False)

    afrr = load_seps_sheet(contracts_path, "aFRR")
    afrr["pos_price"] = numeric(afrr["value_1"])
    afrr["neg_price"] = numeric(afrr["value_3"])
    out_dir = ensure_dir(MARKETDATA / "aFRR_capacity")
    for day, day_df in afrr.groupby("day"):
        sorted_df = day_df.sort_values("period")
        block = (sorted_df["period"] - 1) // 16
        pos_prices = sorted_df.groupby(block)["pos_price"].mean()
        neg_prices = sorted_df.groupby(block)["neg_price"].mean()
        rows = []
        for i in range(6):
            rows.append(
                {
                    "DATE_FROM": day,
                    "DATE_TO": day,
                    "TYPE_OF_RESERVES": "aFRR",
                    "PRODUCT": f"POS_{i + 1}",
                    "GERMANY_AVERAGE_CAPACITY_PRICE_[(EUR/MW)/h]": pos_prices.iloc[i],
                }
            )
        for i in range(6):
            rows.append(
                {
                    "DATE_FROM": day,
                    "DATE_TO": day,
                    "TYPE_OF_RESERVES": "aFRR",
                    "PRODUCT": f"NEG_{i + 1}",
                    "GERMANY_AVERAGE_CAPACITY_PRICE_[(EUR/MW)/h]": neg_prices.iloc[i],
                }
            )
        pd.DataFrame(rows).to_csv(out_dir / f"afrr_capacity_{day}.csv")


def main():
    convert_okte()
    convert_seps_capacity()
    counts = {}
    for market in ["DA", "IDA1", "ID1", "IMB", "FCR", "aFRR_capacity"]:
        counts[market] = len(list((MARKETDATA / market).glob("*.csv")))
    print(counts)


if __name__ == "__main__":
    main()
