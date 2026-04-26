# Slovakia Battery Revenue Index Dashboard Target

Reference: https://battery-charts.de/revenue-index/#daily-revenues

## Target

The Slovak project should become a dashboard similar to the ISEA Battery Revenue
Index, but based on OKTE and SEPS/Damas data.

## Dashboard Sections

### 1. Daily Results

Daily revenue by market and battery configuration.

Markets for Slovakia v0:

- DA
- IDA1
- ID1 / IDM index
- IMB
- FCR Capacity
- aFRR Capacity

Experimental markets:

- aFRR Energy
- mFRR
- Cross-Market

Controls:

- System type: 1h / 2h
- Cycle limit per day: 1 / 2
- Time window: last 3 / 6 / 12 months, custom month
- Aggregation: absolute, 30-day average, 365-day average

### 2. Detailed Cross-Market

A simplified multi-market strategy:

- Decide per 4-hour block whether FCR or aFRR Capacity is more attractive.
- Use remaining battery capacity for ID1/IDM or another energy strategy.
- Later add aFRR Energy when Slovak activation logic is validated.

### 3. Monthly Revenues

Monthly and annualized revenue by market.

Required output:

- EUR/MW/month
- EUR/MW/year equivalent
- market contribution split

### 4. Top-Bottom Spreads

Daily top-bottom spread benchmark for:

- DA
- IDA1
- IDM/ID1
- IMB

This is a simple transparent benchmark for arbitrage potential.

### 5. Methodology

Document:

- battery assumptions
- data sources
- market assumptions
- limitations
- reproducibility steps

## Current Project Status

Already available:

- March 2026 raw data stored in `raw/march_2026/`.
- Converted market data for DA, IDA1, ID1, IMB, FCR, aFRR Capacity.
- Daily v0 calculation for selected days.
- Monthly capacity calculation for March 2026.
- Simple baseline forecast.

Still needed:

- Stable monthly run for all energy markets.
- Faster or optimized arbitrage calculation.
- Full DST handling for all market paths.
- Slovak-specific aFRR Energy logic.
- Dashboard/frontend or static report generator.

## Recommended Next Implementation

1. Create a monthly summary exporter for all calculated markets.
2. Add top-bottom spread calculations.
3. Add a static HTML/Plotly report:
   - daily revenues line chart
   - monthly revenues bar chart
   - market comparison table
   - top-bottom spread chart
4. After the report works, build a web dashboard.
