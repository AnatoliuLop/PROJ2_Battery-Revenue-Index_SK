# Zmeny pre slovensky battery revenue index

Kratky prehlad uprav v projekte.

## 2026-04-26

- Pridany importer dat z OKTE/SEPS pre marec 2026:
  `tools/convert_march_2026_inputs.py`.
- Pridany stahovac verejnych OKTE dat:
  `tools/download_okte_slovakia.py`.
- Pridany jednoduchy baseline forecast:
  `tools/forecast_next_day_baseline.py`.
- Pridany slovensky OKTE-only konfig:
  `calculation_config_slovakia_okte.py`.
- Doplneny vypocet samostatneho trhu `aFRR Capacity`.
- Upravene spracovanie DA dat tak, aby fungovalo aj s 15-minutovou granularitou.
- Pridane reporty:
  `docs/slovakia_index_experiment.md`,
  `docs/march_2026_run_report.md`.
- Pridane ignorovanie lokalneho virtualneho prostredia `.venv/`.
- Opravena lokalizacia casu pre dni so zmenou casu v single-market vypocte.
- Pridany mesacny runner a CSV suhrn:
  `tools/run_slovakia_v0_month.py`.
- Pridany cielovy navrh dashboardu podla Battery Charts:
  `docs/slovakia_dashboard_target.md`.
- Pridany report pre FCR a aFRR Capacity za marec 2026:
  `tools/build_capacity_report.py`,
  `reports/march_2026_capacity/`.
- Pridany skript `tools/run_slovakia_v1_okte_lp.py`.
  Pocita OKTE DA, IDA1, IDM a IMB cez LP optimalizaciu baterie a spaja ich s FCR/aFRR Capacity vysledkami.
- Vytvoreny vystup `reports/slovakia_v1_march_2026_1MWh_1MW/`.
  Obsahuje denny revenue, mesacny suhrn, intervalove schedule subory a metodiku v1.
- Upraveny OKTE downloader podla API dokumentacie:
  IDA1 pouziva parameter `auction=IDA1`, IDM pouziva `productType=15`, IMB pouziva `isp` a pribudol download Demand/Supply Balance.
- Pridany metodologicky dokument:
  `docs/slovakia_index_methodology_v1_ru.md`.
  Vysvetluje vzorce, logiku vypoctu, doveru k vysledkom a adaptaciu z nemeckeho trhu na slovensky trh.
- Pridana poznamka k validacii SEPS PpS zdrojov:
  `docs/seps_pps_source_validation_ru.md`.
  Porovnava `Kontrakty PpS - denne` a `Mesacny prehlad vyhodnotenia PpS` a vysvetluje cenu v EUR/MW/h.
- Pridany capacity report v2 z `Mesacny prehlad vyhodnotenia PpS`:
  `tools/build_capacity_report_v2_monthly_pps.py`,
  `reports/march_2026_capacity_v2_monthly_pps/`.
- Upraveny `tools/run_slovakia_v1_okte_lp.py`, aby vedel pouzit capacity v2 subor `daily_capacity_revenue_v2.csv`.
- Vytvoreny kombinovany vystup:
  `reports/slovakia_v1_march_2026_1MWh_1MW_capacity_v2/`.
