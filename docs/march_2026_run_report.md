# March 2026 Slovakia Index Run Report

## Data

Raw input files are stored in `raw/march_2026/`.

Converted market files are stored in `marketdata/`:

- `DA`: 31 daily files from OKTE DAM.
- `IDA1`: 31 daily files from OKTE IDA.
- `ID1`: 31 daily files from OKTE IDM 15-minute sheet.
- `IMB`: 31 daily files from OKTE SystemImbalance.
- `FCR`: 31 daily files from SEPS/Damas daily PpS contracts.
- `aFRR_capacity`: 31 daily files from SEPS/Damas daily PpS contracts.

## Current Index Logic

The current v0 index estimates daily battery revenue for a standard battery:

- Energy capacity: 1 MWh in the verification run.
- Power: 1 MW.
- Cycle limit: 1 cycle/day.
- Efficiency: 95%.
- Start SOC: 50%.
- SOC bounds: 0% to 100%.

Energy markets (`DA`, `IDA1`, `ID1`, `IMB`) are evaluated by a spread-capture
heuristic. The algorithm searches buy/sell interval pairs and accepts profitable
trades while respecting SOC, power and cycle constraints.

Capacity markets:

- `FCR`: uses SEPS/Damas contracted FCR price, aggregated into 4-hour blocks.
- `aFRR Capacity`: uses SEPS/Damas contracted aFRR Up/Down prices, aggregated
  into 4-hour blocks.

`aFRR Energy` is not included in v0. The source data exists, but the current
implementation still needs Slovak-specific validation of sign, pricing and SOC
logic.

## Verification Runs

Full v0 sample runs were completed for:

| Date | DA | IDA1 | ID1 | IMB | FCR | aFRR Capacity |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026-03-01 | 95.987 | 104.136 | 89.193 | 130.899 | 536.960 | 243.124 |
| 2026-03-15 | 132.444 | 154.461 | 111.468 | 185.114 | 537.216 | 263.875 |
| 2026-03-31 | 93.904 | 87.778 | 87.925 | 157.726 | 537.216 | 242.056 |

Capacity-only monthly run after the DST fix:

| Market | Days | Sum | Mean | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| FCR | 31 | 16647.904 | 537.029 | 536.960 | 537.216 |
| aFRR Capacity | 31 | 7706.265 | 248.589 | 220.368 | 264.637 |

Baseline forecast backtest for 2026-03-31:

| Market | Train days | MAE | RMSE | MAPE |
| --- | ---: | ---: | ---: | ---: |
| DA | 13 | 30.071 | 41.615 | 20.173% |
| IDA1 | 13 | 27.717 | 36.601 | 19.592% |
| ID1 | 13 | 23.056 | 27.439 | 17.103% |
| IMB | 13 | 52.586 | 66.078 | 62.169% |

## Issues Found

1. DST handling was partially fixed for the v0 single-market flow.
   The capacity monthly run now works through 2026-03-29. A deeper production
   fix should still move all internal calculations to UTC or variable
   92/96/100 interval days.

2. Runtime is high for energy markets.
   A full v0 day with six markets takes about 2 minutes on the current code.
   A full month with all energy markets would be slow without optimization.

3. The energy-market optimizer is heuristic.
   It greedily accepts spreads rather than solving one global optimization
   problem. Results are useful as a benchmark, but should not be treated as a
   certified maximum revenue until validated against an LP/MILP formulation.

4. FCR/aFRR capacity price units need final confirmation.
   The Damas files label capacity prices as `€/MWh`. For capacity revenue this
   was interpreted as `EUR/MW/h`. FCR prices were multiplied by 4 when converted
   to the existing project format because the current FCR module treats each
   stored price as a 4-hour block price.

5. `aFRR Energy` is not yet included.
   The March data contains activation volume and prices, but the current German
   aFRR energy model expects merit order and activation structures that are not
   identical to the Slovak files.

## Trust Level

Current v0 results are good enough for exploration and market comparison.
They are not yet production-grade.

Most reliable:

- FCR capacity, if the capacity price unit interpretation is confirmed.
- aFRR capacity, if the capacity price unit interpretation is confirmed.

Moderately reliable:

- DA, IDA1, ID1 and IMB spread-capture results.

Experimental:

- Forecasts.
- aFRR Energy.
- mFRR.

## Recommended Next Changes

1. Complete DST handling using timezone-aware UTC/internal indexes or variable
   92/96/100 interval days.
2. Optimize the energy-market calculation or replace it with an LP model.
3. Add a native Slovak `aFRR Energy` module based on the Damas
   `Regulačná elektrina` files.
4. Add a monthly runner and summary exporter.
5. Confirm SEPS/Damas capacity price units with documentation or manual checks.
