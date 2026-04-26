# Slovakia Battery Revenue Index v1: методология, логика и адаптация

Дата документа: 2026-04-26

Этот документ объясняет, что сейчас считает проект, зачем нужен такой расчёт,
какие формулы используются, насколько это совместимо со словацким рынком и что
нужно адаптировать, потому что исходный проект был сделан под немецкий рынок.

## 1. Что мы хотим получить

Цель проекта - не просто посчитать одну красивую цифру, а построить индекс
доходности батареи для Словакии.

Индекс должен отвечать на вопрос:

```text
Сколько теоретически могла бы заработать батарея заданного размера
на доступных рынках за выбранный день или месяц?
```

Базовая батарея сейчас:

```text
energy = 1 MWh
power = 1 MW
cycle_limit = 1 discharge cycle/day
round_trip_efficiency = 95%
start_SOC = 50%
end_SOC = 50%
```

Почему `end_SOC = start_SOC`: без этого оптимизатор мог бы искусственно
заработать в конце дня, просто разрядив батарею и не оставив энергию на
следующий день. Для дневного индекса это было бы завышение.

## 2. Из каких частей состоит текущий v1

Текущий v1 состоит из двух разных типов расчёта.

### 2.1 SEPS/Damas capacity часть

Это FCR и aFRR Capacity.

Эта часть считается по данным SEPS/Damas и является наиболее объяснимой:
мы получаем оплату за резервирование мощности, а не за активную торговлю
электроэнергией.

Файлы:

- `marketdata/FCR`
- `marketdata/aFRR_capacity`
- `tools/build_capacity_report.py`
- `reports/march_2026_capacity/`

### 2.2 OKTE price benchmark

Это DA, IDA1, IDM и IMB.

Эта часть считается по ценам OKTE через LP-оптимизацию батареи. Это не торговый
бот и не прогноз. Это benchmark с perfect foresight: мы считаем, сколько можно
было бы заработать, если заранее знать цены выбранного дня.

Файлы:

- `marketdata/DA`
- `marketdata/IDA1`
- `marketdata/ID1`
- `marketdata/IMB`
- `tools/download_okte_slovakia.py`
- `tools/run_slovakia_v1_okte_lp.py`

## 3. Источники данных

### OKTE

OKTE API используется для краткосрочных рынков и imbalance данных.

Используемые endpoints:

```text
DA:
https://isot.okte.sk/api/v1/dam/results

IDA1:
https://isot.okte.sk/api/v1/ida/results?auction=IDA1

IDM:
https://isot.okte.sk/api/v1/idm/results?productType=15

IMB:
https://iszo.okte.sk/api/v1/SystemImbalance

Demand/Supply Balance:
https://iszo.okte.sk/api/v1/DemandSupplyBalance
```

Документация OKTE:

- https://www.okte.sk/en/api-documentation/short-term-market/dam-results/
- https://www.okte.sk/en/api-documentation/short-term-market/ida-results/
- https://www.okte.sk/en/api-documentation/short-term-market/idm-results/
- https://www.okte.sk/en/api-documentation/imbalance-settlement/system-imbalance-and-regulation-electricity/
- https://www.okte.sk/en/api-documentation/imbalance-settlement/demand-supply-balance/

Важное:

- Для IMB нужно явно выбирать `evaluationType`.
- Самый надёжный тип для исторического индекса - `final`.
- `preliminarydaily` можно использовать для почти-real-time версии, но такую
  цифру нужно помечать как preliminary.

### SEPS/Damas

SEPS/Damas используется для PpS/capacity данных:

- FCR
- aFRR Capacity
- потенциально aFRR Energy
- regulation energy
- regulation reserves

Сейчас в v1 полностью используется только capacity часть:

```text
Kontrakty PpS - denne
```

## 4. Формулы OKTE LP benchmark

В `tools/run_slovakia_v1_okte_lp.py` используется линейная оптимизация.

Для каждого 15-минутного интервала `t` есть переменные:

```text
charge_t      MW
discharge_t   MW
SOC_t         MWh
```

Шаг времени:

```text
dt = 0.25 h
```

Целевая функция:

```text
max sum_t price_t * (discharge_t - charge_t) * dt
```

Если батарея заряжается, `charge_t > 0`, это покупка энергии и revenue
становится отрицательным.

Если батарея разряжается, `discharge_t > 0`, это продажа энергии и revenue
становится положительным.

Ограничения мощности:

```text
0 <= charge_t <= power_mw
0 <= discharge_t <= power_mw
```

Ограничения SOC:

```text
0 <= SOC_t <= energy_mwh
SOC_0 = start_soc * energy_mwh
SOC_N = start_soc * energy_mwh
```

Уравнение SOC:

```text
SOC_{t+1} = SOC_t
           + charge_t * sqrt(efficiency) * dt
           - discharge_t / sqrt(efficiency) * dt
```

Почему `sqrt(efficiency)`: round-trip efficiency делится симметрично между
зарядкой и разрядкой. При `efficiency = 0.95`:

```text
charge_eff = sqrt(0.95)
discharge_eff = sqrt(0.95)
```

Лимит циклов:

```text
sum_t discharge_t * dt <= cycle_limit * energy_mwh
```

Для батареи 1 MWh и 1 cycle/day это значит:

```text
за день можно разрядить максимум 1 MWh
```

## 5. Что означает результат DA, IDA1, IDM

DA, IDA1 и IDM в v1 - это не фактический trading result, а верхняя оценка
ценовой возможности.

Она показывает:

```text
Если бы батарея заранее знала цены за день и могла идеально выбирать
интервалы зарядки/разрядки, сколько она могла бы заработать?
```

Это полезно для индекса, потому что:

- можно сравнивать дни между собой;
- можно сравнивать рынки между собой;
- можно видеть волатильность и потенциальную ценность батареи;
- расчёт прозрачен и воспроизводим.

Но это не равно реальному доходу, потому что в реальности нужны:

- прогноз цен;
- торговая стратегия;
- правила gate closure;
- ликвидность;
- bid/ask spread;
- fees;
- балансирование позиции;
- штрафы и settlement.

## 6. Что означает IMB

IMB сейчас считается как experimental.

Причина: imbalance settlement price - это не обычный рынок, где батарея просто
купила и продала энергию. Это цена расчёта отклонений. Чтобы превратить IMB в
реальный revenue, нужно моделировать роль субъекта ответственности за
отклонение, план, фактическую поставку, settlement и регуляторные ограничения.

Текущий IMB benchmark показывает:

```text
Какую ценность имел бы imbalance price signal для батареи,
если смотреть на него как на ценовой ряд.
```

Но его нельзя подавать как fully tradable revenue без отдельной IMB-методологии.

Рекомендация:

```text
IMB оставить в индексе, но помечать как experimental / signal value.
```

## 7. Формулы FCR

Текущий FCR расчёт находится в `markets/FCR_market.py`.

Из-за немецкого наследия колонка называется:

```text
GERMANY_SETTLEMENTCAPACITY_PRICE_[EUR/MW]
```

Но для Словакии мы туда кладём уже подготовленную цену из SEPS/Damas.

В текущей логике:

```text
FCR_marketable_power = battery_power * power_share / 1.25
```

Для батареи 1 MW:

```text
FCR_marketable_power = 1 / 1.25 = 0.8 MW
```

Revenue:

```text
FCR_revenue_block = FCR_block_price_EUR_per_MW * 0.8 MW
FCR_revenue_day = sum_blocks FCR_revenue_block
```

Почему это работает как первый approximation:

- FCR - capacity product;
- revenue напрямую связан с резервированной мощностью;
- нет необходимости моделировать каждую сделку на energy market.

Что нужно проверить для Словакии:

- правильность `1 / 1.25`;
- минимальный bid size;
- требования prequalification;
- energy buffer/SOC требования;
- является ли цена в SEPS export уже block price или `EUR/MW/h`.

## 8. Формулы aFRR Capacity

Текущий aFRR Capacity расчёт находится в `markets/aFRR_market.py`.

В v1 используется только capacity revenue:

```text
aFRR_power = min(energy_mwh / 4, power_mw * power_share)
```

Для 1 MWh / 1 MW:

```text
aFRR_power = min(1 / 4, 1) = 0.25 MW
```

Логика: если блок длится 4 часа, то батарея 1 MWh не может симметрично
держать 1 MW на весь блок. Поэтому мощность ограничивается энергией.

Revenue:

```text
aFRR_revenue_block =
    (aFRR_UP_price + aFRR_DOWN_price) * block_hours * aFRR_power

block_hours = 4
```

Для 1 MWh / 1 MW:

```text
aFRR_revenue_block =
    (UP_price + DOWN_price) * 4 * 0.25
```

Что нужно проверить для Словакии:

- можно ли одновременно считать UP и DOWN как симметрический продукт;
- есть ли отдельные правила для positive/negative capacity;
- минимальный размер заявки;
- блоки и продуктовая структура SEPS;
- требования SOC/energy availability;
- как учитывать activation energy.

## 9. Почему старый немецкий код нельзя просто использовать как есть

Исходный проект был заточен под немецкую структуру данных и рынков. Это видно
по названиям колонок:

```text
GERMANY_SETTLEMENTCAPACITY_PRICE_[EUR/MW]
GERMANY_AVERAGE_CAPACITY_PRICE_[(EUR/MW)/h]
```

А также по assumptions:

- немецкие FCR/PQ ограничения;
- немецкая логика aFRR merit order;
- немецкие форматы файлов;
- `Europe/Berlin` timezone;
- ID1 naming вместо словацкого IDM;
- старый greedy wholesale алгоритм.

### Старый wholesale алгоритм

`markets/wholesale_market.py` считает price spreads между всеми парами
интервалов:

```text
spread = price_sell - price_buy
```

Потом сортирует spreads и жадно выбирает сделки, которые проходят SOC
ограничения.

Проблема:

```text
greedy spread selection не гарантирует глобальный оптимум.
```

Поэтому для словацкого v1 мы добавили LP-оптимизатор. Он лучше подходит для
индекса, потому что:

- формулы проще объяснить;
- решение глобально оптимально для заданного ценового ряда и constraints;
- работает быстро;
- легко добавлять новые ограничения.

## 10. Совместимость текущего v1 со Словакией

### Хорошо совместимо

DA:

- OKTE даёт price по delivery period;
- 15-min MTU поддерживается;
- LP benchmark хорошо подходит как market volatility index.

IDA1:

- OKTE API имеет явный `auction=IDA1`;
- расчёт аналогичен DA;
- подходит как benchmark.

IDM:

- OKTE API имеет `productType=15`;
- используем weighted average / last price в зависимости от данных;
- подходит как benchmark, но нужно аккуратно выбрать price definition.

FCR/aFRR Capacity:

- данные SEPS/Damas напрямую относятся к словацким PpS;
- расчёт capacity revenue объясним;
- нужно финально подтвердить единицы и prequalification assumptions.

### Частично совместимо

IMB:

- OKTE даёт `SystemImbalance` и `isp`;
- price signal корректный как исторический ряд;
- но без settlement-стратегии это не полноценный рынок.

aFRR Energy:

- SEPS/Damas данные есть;
- старый немецкий код нельзя брать напрямую;
- нужно адаптировать merit order, signs, activation direction и SOC management.

### Требует адаптации

Cross-market stacking:

- нельзя просто сложить DA + IDA1 + IDM + FCR + aFRR Capacity + IMB;
- одна и та же батарея не может одновременно использовать одну и ту же мощность
  на всех рынках;
- нужен optimizer, который распределяет мощность и SOC между рынками.

## 11. Что стоит поменять в расчётах

### 11.1 Переименовать немецкие колонки

Сейчас мы используем немецкие названия колонок как compatibility layer.

Нужно сделать словацкие внутренние названия:

```text
capacity_price_eur_mw
capacity_price_eur_mw_h
reserve_direction
product_block
```

А старые немецкие колонки оставить только как adapter для старых классов.

### 11.2 Заменить старый wholesale расчёт на LP

Для Slovakia v1/v2:

```text
DA / IDA1 / IDM должны считаться через LP, а не через greedy spread.
```

Старый код можно оставить для сравнения, но не использовать как основную
методологию индекса.

### 11.3 Явно разделить уровни доверия

Предлагаемые уровни:

```text
higher:
  FCR, aFRR Capacity после проверки единиц SEPS

benchmark:
  DA, IDA1, IDM через LP perfect foresight

experimental:
  IMB, aFRR Energy до отдельной методологии
```

### 11.4 Добавить Slovakia-specific config

Нужен отдельный файл assumptions:

```text
configs/slovakia_market_assumptions.yml
```

В нём:

```text
battery:
  energy_mwh
  power_mw
  efficiency
  cycles
  start_soc

markets:
  DA:
    source: OKTE
    tradable: benchmark
  IDA1:
    source: OKTE
    tradable: benchmark
  IDM:
    source: OKTE
    price_field: simple_orders_weighted_average
  IMB:
    source: OKTE/ISZO
    confidence: experimental
  FCR:
    source: SEPS/Damas
    capacity_formula: true
  aFRR_capacity:
    source: SEPS/Damas
    capacity_formula: true
```

### 11.5 Добавить fees и degradation

Сейчас v1 LP не вычитает:

- trading fees;
- imbalance costs для торговых рынков;
- battery degradation cost;
- grid fees;
- taxes;
- aggregator fee;
- availability penalties.

Для индекса можно оставить gross revenue, но в отчёте нужно явно писать:

```text
gross revenue before fees, taxes, degradation and market access costs
```

### 11.6 Добавить realistic forecast mode

Perfect foresight нужен для индекса, но для практической стратегии нужен ещё:

```text
forecast mode
```

Например:

- forecast day D+1;
- решить schedule на основе прогноза;
- сравнить с фактическими ценами;
- посчитать realised benchmark error.

## 12. Как должен выглядеть будущий индекс

Не один total, а несколько слоёв:

```text
Capacity Index:
  FCR
  aFRR Capacity

Energy Arbitrage Benchmark:
  DA
  IDA1
  IDM

Imbalance Signal:
  IMB experimental

Stacked Index:
  оптимизированное совместное использование батареи
```

Почему так:

- capacity revenue более проверяемый;
- energy arbitrage зависит от стратегии;
- IMB требует отдельной юридической/settlement логики;
- stacking нельзя делать простым сложением.

## 13. Что можно показывать уже сейчас

Уже можно показывать:

```text
1. FCR + aFRR Capacity за март 2026 как первый доверяемый capacity report.
2. DA / IDA1 / IDM как OKTE LP perfect-foresight benchmark.
3. IMB как experimental signal benchmark.
4. Methodology с формулами и assumptions.
```

Нельзя пока показывать как финальную правду:

```text
1. сумму всех рынков как общий доход батареи;
2. IMB как гарантированно торгуемый revenue;
3. aFRR Energy без Slovakia-specific adaptation;
4. net profit без CAPEX/OPEX/fees/degradation.
```

## 14. Приоритетный план адаптации

### Шаг 1: закрепить v1 методологию

- оставить LP для DA/IDA1/IDM;
- capacity считать отдельно;
- IMB помечать как experimental;
- все outputs подписывать `gross`, `benchmark`, `experimental`.

### Шаг 2: привести названия и адаптеры к Словакии

- убрать немецкие названия из новых отчётов;
- оставить старые классы только как legacy;
- создать `slovakia_*` modules или отдельный `slovakia_index` package.

### Шаг 3: проверить SEPS units и PpS правила

Нужно подтвердить:

- единицы цен FCR/aFRR;
- длительность блоков;
- minimum bid;
- symmetric/asymmetric rules;
- SOC/energy requirements.

### Шаг 4: сделать stacked optimizer

Это будет настоящая основа индекса:

```text
max total revenue across markets
subject to one shared battery SOC and power constraints
```

Тогда можно будет отвечать:

```text
какой рынок лучше выбрать в каждый интервал или блок?
```

### Шаг 5: сделать forecast/backtest режим

Нужны два режима:

```text
perfect_foresight_index:
  индекс потенциала рынка

forecast_backtest:
  приближение к реально исполнимой стратегии
```

## 15. Короткий вывод

Текущий v1 уже полезен как рабочая исследовательская основа.

Самая сильная часть:

```text
FCR + aFRR Capacity
```

Самая чистая новая часть:

```text
DA / IDA1 / IDM через LP benchmark
```

Самая осторожная часть:

```text
IMB experimental
```

Главная архитектурная мысль:

```text
Для словацкого индекса нужно постепенно уходить от немецкого legacy-кода
к Slovakia-specific adapters, Slovakia-specific assumptions и единому
optimizer-ядру.
```

