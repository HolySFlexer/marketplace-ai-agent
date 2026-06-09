# Skill: Stock and Out-of-Stock

## Цель

Находить SKU с риском нехватки товара и избыточными остатками.

## Метрики

- `available_stock = stock - reserved`.
- `avg_daily_sales = sold_qty / days_in_period`.
- `days_of_stock = available_stock / avg_daily_sales`.

## Статусы

- `OUT_OF_STOCK`: доступный остаток меньше или равен 0.
- `LOW_STOCK`: остатка хватит на 7 дней или меньше.
- `OVERSTOCK`: остатка больше чем на 60 дней.
- `OK`: прочие SKU.

## Приоритет

Сначала смотреть товары класса `A` и `B` с `OUT_OF_STOCK` или `LOW_STOCK`.
