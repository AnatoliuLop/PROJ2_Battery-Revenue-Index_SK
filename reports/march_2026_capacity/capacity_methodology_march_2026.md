# FCR a aFRR Capacity report - marec 2026

## Cieľ

Tento report vysvetľuje prvú overiteľnú časť slovenského Battery Revenue Indexu:
výnosy z kapacitných služieb FCR a aFRR Capacity.

## Použité dáta

- Zdroj: SEPS/Damas Energy.
- Súbor: `raw/march_2026/seps/pps_contracts_daily/Kontrakty PpS - denné ...xlsx`.
- Granularita: 15 minút.
- Obdobie: 01.03.2026 - 31.03.2026.
- Použité listy: `FCR`, `aFRR`.

## Batéria

- Energia: 1.0 MWh.
- Výkon: 1.0 MW.
- FCR obchodovateľný výkon: 0.8 MW.
- aFRR obchodovateľný výkon: 0.25 MW.

## Vzorce

FCR:

```text
FCR revenue per block = FCR_block_price_EUR_per_MW * 0.8 MW
```

aFRR Capacity:

```text
aFRR revenue per block = (aFRR_UP_price + aFRR_DOWN_price) * 4h * 0.25 MW
```

## Príklad: 2026-03-01

| date       |   block |   fcr_block_price_eur_mw |   fcr_revenue_eur |   afrr_pos_price_eur_mw_h |   afrr_neg_price_eur_mw_h |   afrr_revenue_eur |
|:-----------|--------:|-------------------------:|------------------:|--------------------------:|--------------------------:|-------------------:|
| 2026-03-01 |       1 |                   111.76 |            89.408 |                   29.7025 |                   10.16   |            39.8625 |
| 2026-03-01 |       2 |                   111.84 |            89.472 |                   30.105  |                   10.18   |            40.285  |
| 2026-03-01 |       3 |                   111.92 |            89.536 |                   30.425  |                   10.18   |            40.605  |
| 2026-03-01 |       4 |                   111.92 |            89.536 |                   30.38   |                   10.1038 |            40.4838 |
| 2026-03-01 |       5 |                   111.92 |            89.536 |                   31.585  |                   10.155  |            41.74   |
| 2026-03-01 |       6 |                   111.84 |            89.472 |                   30.3425 |                    9.805  |            40.1475 |

## Mesačný súhrn

| market        |   count |      sum |    mean |     min |     max |
|:--------------|--------:|---------:|--------:|--------:|--------:|
| FCR           |      31 | 16647.9  | 537.029 | 536.96  | 537.216 |
| aFRR_Capacity |      31 |  7706.27 | 248.589 | 220.368 | 264.637 |

## Denné výnosy

| date       |     FCR |   aFRR_Capacity |
|:-----------|--------:|----------------:|
| 2026-03-01 | 536.96  |         243.124 |
| 2026-03-02 | 536.96  |         244.857 |
| 2026-03-03 | 536.96  |         242.122 |
| 2026-03-04 | 537.008 |         243.966 |
| 2026-03-05 | 536.96  |         254.294 |
| 2026-03-06 | 536.96  |         255.171 |
| 2026-03-07 | 536.96  |         261.709 |
| 2026-03-08 | 536.96  |         264.637 |
| 2026-03-09 | 537.072 |         257.374 |
| 2026-03-10 | 537.024 |         246.116 |
| 2026-03-11 | 536.96  |         237.782 |
| 2026-03-12 | 536.96  |         240.277 |
| 2026-03-13 | 536.96  |         248.834 |
| 2026-03-14 | 537.152 |         261.196 |
| 2026-03-15 | 537.216 |         263.875 |
| 2026-03-16 | 537.152 |         246.953 |
| 2026-03-17 | 537.216 |         248.185 |
| 2026-03-18 | 536.96  |         236.536 |
| 2026-03-19 | 536.96  |         220.368 |
| 2026-03-20 | 536.96  |         227.213 |
| 2026-03-21 | 536.96  |         259.176 |
| 2026-03-22 | 536.96  |         260.82  |
| 2026-03-23 | 536.96  |         251.49  |
| 2026-03-24 | 536.96  |         251.489 |
| 2026-03-25 | 536.96  |         240.74  |
| 2026-03-26 | 536.96  |         247.913 |
| 2026-03-27 | 536.96  |         245.487 |
| 2026-03-28 | 537.216 |         257.291 |
| 2026-03-29 | 537.216 |         260.262 |
| 2026-03-30 | 537.216 |         244.949 |
| 2026-03-31 | 537.216 |         242.056 |

## Interpretácia

Táto časť indexu je najľahšie vysvetliteľná, pretože nejde o obchodovanie
energie, ale o platbu za rezervovanú kapacitu. Výpočet závisí hlavne od ceny
SEPS/Damas, rezervovaného výkonu batérie a dĺžky bloku.

## Obmedzenia

- Jednotky cien v Damas sú v exporte označené ako `€/MWh`. V tomto reporte sa
  interpretujú ako kapacitné ceny `EUR/MW/h` pre aFRR a ako 4-hodinová bloková
  cena po konverzii pre FCR. Toto treba finálne potvrdiť s dokumentáciou SEPS.
- Cross-market optimalizácia ešte nie je zahrnutá.
- aFRR Energy nie je zahrnutá v tomto reporte.
