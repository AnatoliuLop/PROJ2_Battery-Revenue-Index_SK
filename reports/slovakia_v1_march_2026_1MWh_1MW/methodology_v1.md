# Slovakia Battery Revenue Index v1 - OKTE LP + SEPS Capacity

Obdobie: 2026-03-01 - 2026-03-31

Batéria: 1 MWh / 1 MW
Limit cyklov: 1 discharge cyklov za deň
Round-trip efficiency: 0.950

## Čo sa počíta

V1 spája dve časti:

1. SEPS/Damas capacity časť: FCR + aFRR Capacity.
2. OKTE price benchmark: DA, IDA1, IDM a IMB cez LP optimalizáciu batérie.

## OKTE LP vzorec

Pre každý 15-minútový interval sa optimalizujú premenné:

- charge_mw
- discharge_mw
- SOC

Cieľ:

`max sum(price_t * (discharge_t - charge_t) * 0.25h)`

Obmedzenia:

- `0 <= charge_mw <= power_mw`
- `0 <= discharge_mw <= power_mw`
- `0 <= SOC <= energy_mwh`
- `SOC_end = SOC_start`, aby denný výsledok nebol umelo nafúknutý vybitím batérie na konci dňa
- `sum(discharge_mw * 0.25h) <= cycles * energy_mwh`
- účinnosť je aplikovaná v SOC rovnici cez symetrickú odmocninu z round-trip efficiency

## Dôvera k výsledkom

FCR a aFRR Capacity majú vyššiu dôveru, lebo ide o priamy výpočet z kapacitných cien.

DA, IDA1 a IDM sú benchmark s dokonalou znalosťou cien. Ukazujú horný odhad hodnoty volatility, nie reálny trading bot.

IMB je experimentálny. Imbalance settlement price nie je bežný obchodný trh; výsledok ukazuje hodnotu cenového signálu, ale bez pravidiel BRP/settlement stratégie ho nemožno považovať za plne obchodovateľný revenue.

## Dáta

OKTE:

- DA: marketdata/DA
- IDA1: marketdata/IDA1
- IDM: marketdata/ID1
- IMB: marketdata/IMB

SEPS/Damas:

- FCR: marketdata/FCR
- aFRR Capacity: marketdata/aFRR_capacity
