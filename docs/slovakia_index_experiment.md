# Slovakia Battery Revenue Index Experiment

## Goal

Build a Slovak battery revenue index that can be used operationally and extended
from public market data. The index should separate final historical results from
experimental/provisional signals and forecasts.

## Recommended Index Structure

The core index should be a daily revenue benchmark for a standard battery,
reported by market and battery configuration:

- Battery configurations: 1 MWh/1 MW with 1 cycle, 1 MWh/1 MW with 2 cycles,
  2 MWh/1 MW with 1 cycle, 2 MWh/1 MW with 2 cycles.
- Time granularity: 15-minute settlement timeline.
- Main output: EUR/MW/day or EUR/MWh/day revenue per market, plus total index.
- Markets:
  - DA: day-ahead arbitrage.
  - IDA1: intraday auction arbitrage.
  - ID1/IDM: intraday continuous/index arbitrage.
  - IMB: imbalance price arbitrage or imbalance-price proxy.
  - FCR: capacity revenue.
  - aFRR capacity: positive and negative reserve capacity revenue.
  - aFRR energy: activation revenue and balancing/SOC management.

This structure is based on how a merchant battery can earn revenue in Slovakia:
energy spread capture in spot markets, capacity reservation in ancillary
services, and activation/imbalance exposure. A single "total" index without
market components would hide whether profit comes from energy arbitrage,
reserve capacity, or volatile imbalance periods.

## Data Required For A Full Correct Index

### OKTE / ISOT / ISZO

- DA prices: delivery-period clearing price, currently 15-minute MTU in 2026.
  Needed because DA is the main reference arbitrage market.
- IDA1 prices: 15-minute auction clearing prices.
  Needed because IDA gives a closer-to-delivery auction opportunity.
- IDM/ID1 prices or trades: ideally 15-minute continuous market index or
  transaction/order-book data.
  Needed because continuous intraday is not the same market as IDA.
- System imbalance prices: `isp` and, where available, `sipr`.
  Needed to test imbalance exposure and imbalance-price strategies.
- Evaluation type for imbalance:
  - `preliminarydaily` for operational experiments.
  - `final` for settled historical index values.

### SEPS

- FCR capacity auction results: 6 block prices per day, 4-hour blocks.
  Needed because FCR revenue is capacity payment, not spread arbitrage.
- aFRR capacity auction results: POS and NEG prices for each 4-hour block.
  Needed because the battery must reserve upward and downward capacity.
- aFRR energy merit order: accepted bids, direction, quarter-hour product,
  allocated capacity, energy price and payment direction.
  Needed to estimate activation revenue and clearing prices.
- aFRR activation/setpoint time series.
  Needed to know how much energy the battery actually delivers and how SOC
  evolves.

## Current Data Coverage

Downloaded for April 2026:

- DA: available for 2026-04-01 to 2026-04-26.
- ID1 proxy from OKTE IDM: available for 2026-04-01 to 2026-04-26.
- IDA1: available through 2026-04-25 at the time of download.
- IMB preliminarydaily: available through 2026-04-25 at the time of download.

Important limitation: the current ID1 file is experimental. It uses OKTE IDM
public `lastPrice` repeated over the four quarter-hours of each hour when the
public endpoint provides hourly periods. For production, replace it with a real
15-minute ID index or transaction-derived index.

## What Is Missing

- SEPS FCR daily capacity prices in the exact 6-block format.
- SEPS aFRR capacity POS/NEG prices in the exact 12-row daily format.
- SEPS/aFRR energy merit-order data.
- SEPS/aFRR activation data.
- A production-grade ID1/IDM 15-minute continuous market index.

Likely source locations:

- OKTE API documentation for DA, IDA, IDM and imbalance settlement:
  https://www.okte.sk/en/api-documentation/
- OKTE ISOT API base:
  https://isot.okte.sk/api/v1
- OKTE ISZO SystemImbalance API:
  https://iszo.okte.sk/api/v1/SystemImbalance
- SEPS system services:
  https://www.sepsas.sk/en/services/system-services/

## Implemented Experiment

New tools:

```powershell
.\.venv\Scripts\python.exe tools\download_okte_slovakia.py --workspace . --start 2026-04-01 --end 2026-04-26 --markets DA IDA1 ID1 IMB --imb-evaluation-type preliminarydaily
```

```powershell
.\.venv\Scripts\python.exe tools\forecast_next_day_baseline.py --workspace . --target-day 2026-04-25 --lookback-days 14 --method median --markets DA IDA1 ID1 IMB
```

```powershell
.\.venv\Scripts\python.exe calculation_config_slovakia_okte.py --start-day 2026-04-25 --end-day 2026-04-25 --energies 1 --cycles 1 --da-delivery-hours 0.25
```

The baseline forecast predicts each interval of the next day as the median of
the same interval over the previous 14 available days. This is intentionally
simple: it is a benchmark that any better model must beat.

## Results

Backtest forecast for 2026-04-25:

| Market | Train days | MAE | RMSE |
| --- | ---: | ---: | ---: |
| DA | 14 | 78.403 | 98.727 |
| IDA1 | 13 | 97.934 | 136.514 |
| ID1 proxy | 14 | 93.184 | 120.006 |
| IMB preliminary | 14 | 71.046 | 86.856 |

MAPE is not reliable here because electricity prices can be zero, near-zero, or
negative. MAE and RMSE are better first diagnostics.

Revenue run for 2026-04-25, battery 1 MWh / 1 MW / 1 cycle:

| Market | Revenue |
| --- | ---: |
| DA | 313.288 |
| IDA1 | 420.065 |
| ID1 proxy | 471.058 |
| IMB preliminary | 251.040 |

## Current Conclusion

The OKTE-only index is usable as an experimental Slovak energy-market index.
It can already download public data, run DA/IDA1/ID1-proxy/IMB calculations,
and create a simple next-day forecast benchmark.

It is not yet a full correct Slovak battery revenue index because ancillary
services are missing. The next production step is to integrate SEPS FCR and
aFRR capacity data, then decide whether aFRR energy should be included as a
full activation model or kept as a separate experimental module.
