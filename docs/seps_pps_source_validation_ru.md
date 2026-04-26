# SEPS PpS: откуда берутся данные и что считать более проверенным

Дата: 2026-04-26

## Проверенные файлы

Локальные файлы:

- `C:\Users\lopat\Downloads\Rozhodnutie-URSO-c.-0003_2026_E-PP_Zmena-Prevadzkoveho-poriadku.pdf`
- `C:\Users\lopat\Downloads\Mesačný prehľad vyhodnotenia PpS (20260426 225401).xlsx`
- `C:\Users\lopat\Downloads\Kontrakty PpS - denné (20260426 224137).xlsx`

## Главное подтверждение из Prevádzkový poriadok

В документе `Rozhodnutie-URSO-c.-0003_2026_E-PP_Zmena-Prevadzkoveho-poriadku.pdf`
ключевые места:

- страница 75: рамочная zmluva и контракты PpS определяют период, количество и цену PpS;
- страница 85: PpS закупаются через výberové konania, цена услуги соответствует акцептованной предложенной цене;
- страница 87: для FCR цена установлена в `EUR/MW rezervy a hodinu držania rezervy`;
- страница 87: для aFRR+ и aFRR- цена также установлена в `EUR/MW rezervy a hodinu držania rezervy`;
- страница 88: SEPS делает ежедневное vyhodnotenie объёма и качества PpS; учитывается `uznaný disponibilný výkon`.

Это подтверждает, что экономический смысл capacity price:

```text
EUR / MW reserve / hour
```

а не цена энергии DA/IDM.

## Что показывает Kontrakty PpS - denné

Файл `Kontrakty PpS - denné` показывает контрактные значения по дневной закупке/контрактам.

Для 2026-03-01:

```text
FCR:
  mean contracted MW = 7.6
  mean price = 27.966667

aFRR:
  mean Up MW = 23.541667
  mean Up price = 30.423333
  mean Down MW = 16.583333
  mean Down price = 10.097292
```

Расчёт для батареи 1 MWh / 1 MW:

```text
FCR = 536.96 EUR/day
aFRR Capacity = 243.12375 EUR/day
```

## Что показывает Mesačný prehľad vyhodnotenia PpS

Файл `Mesačný prehľad vyhodnotenia PpS` выглядит более подходящим для
проверенного индекса, потому что содержит:

```text
Obchodne uznaný výkon [MW]
Priemerná cena [€]
```

То есть он отражает не просто контракт/закупку, а уже vyhodnotenie.

Для 2026-03-01:

```text
FCR:
  mean obchodne uznaný výkon = 32.668125 MW
  mean price = 22.429720 EUR/MW/h

aFRR+:
  mean obchodne uznaný výkon = 120.888854 MW
  mean price = 31.720011 EUR/MW/h

aFRR-:
  mean obchodne uznaný výkon = 100.438125 MW
  mean price = 9.956752 EUR/MW/h
```

Расчёт для батареи 1 MWh / 1 MW:

```text
FCR = 430.650620 EUR/day
aFRR Capacity = 250.060581 EUR/day
```

## Вывод

Для explainable индекса лучше использовать:

```text
Mesačný prehľad vyhodnotenia PpS
```

как более проверенный источник для FCR и aFRR Capacity, потому что он содержит
`Obchodne uznaný výkon` и уже относится к vyhodnoteniu PpS.

`Kontrakty PpS - denné` полезен как источник по контрактам/дневной закупке и для
сравнения, но он не должен быть единственным источником final capacity index.

## Новая рекомендуемая формула

Для каждого 15-минутного интервала:

```text
interval_revenue = price_EUR_per_MW_h * battery_reserved_power_MW * 0.25h
```

FCR:

```text
battery_reserved_power_MW = 0.8 MW
```

aFRR Capacity для 1 MWh / 1 MW, если считаем симметрическую доступность:

```text
battery_reserved_power_MW = 0.25 MW
aFRR_interval_revenue =
    (aFRR_plus_price + aFRR_minus_price) * 0.25 MW * 0.25h
```

## Что ещё нужно подтвердить

- Может ли батарея реально получать одновременно aFRR+ и aFRR- оплату в такой постановке.
- Какие minimum bid size и prequalification rules действуют для батареи/агрегатора.
- Как учитывать FCR energy buffer и SOC требования.
- Что именно включает `Obchodne uznaný výkon` в месячном отчёте.

