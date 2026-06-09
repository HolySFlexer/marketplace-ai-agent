# Marketplace AI Agent

AI-агент для управления продажами на маркетплейсе Ozon: анализ CSV/XLSX выгрузок, ABC/XYZ, остатки, out-of-stock и Excel-отчеты для руководителя.

## Возможности

- Загрузка CSV/XLSX выгрузок Ozon.
- Нормализация русских и английских заголовков.
- Отчеты по продажам SKU и категорий.
- Executive summary простым бизнес-языком.
- ABC/XYZ анализ ассортимента.
- Анализ остатков, low stock и out-of-stock.
- Сохранение обработанных данных в `data/processed`.
- Сохранение готовых отчетов в `reports`.

## Быстрый старт

```powershell
pip install -r requirements.txt
python scripts/sales_report.py report data/raw --output-name ozon_sales_report.xlsx
```

Скрипт читает исходные выгрузки из `data/raw`, но не изменяет их.

## Структура

- `marketplace_ai_agent` - Python-модуль анализа.
- `scripts` - CLI-скрипты запуска.
- `skills` - рабочие навыки агента.
- `docs` - документация и схема данных.
- `data/processed` - обработанные данные.
- `reports` - итоговые Excel-отчеты.
- `data/raw` - исходные выгрузки, только чтение.

## Минимальные колонки

Для анализа продаж нужны дата, SKU, количество и выручка. Поддерживаемые варианты названий описаны в `docs/data_schema.md`.
