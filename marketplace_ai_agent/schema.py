from __future__ import annotations

from dataclasses import dataclass


CANONICAL_COLUMNS = {
    "date": ["date", "Дата", "Дата заказа", "Дата операции", "Принят в обработку", "created_at"],
    "order_id": ["order_id", "Номер заказа", "Номер отправления", "posting_number"],
    "sku": ["sku", "SKU", "Артикул", "Ozon SKU", "FBO SKU", "FBS SKU"],
    "offer_id": ["offer_id", "Артикул продавца", "Ваш SKU", "Код товара"],
    "product_name": ["product_name", "Название товара", "Наименование", "Товар"],
    "category": ["category", "Категория", "Категория товара"],
    "qty": ["qty", "Количество", "Кол-во", "Количество товаров", "Заказано"],
    "revenue": ["revenue", "Выручка", "Сумма", "Цена с учетом скидок", "Итого", "Сумма отправления"],
    "returns_qty": ["returns_qty", "Возвраты", "Количество возвратов", "Возвращено"],
    "stock": ["stock", "Остаток", "Остатки", "Доступно на складе", "available"],
    "reserved": ["reserved", "В резерве", "Зарезервировано"],
    "warehouse": ["warehouse", "Склад", "Название склада"],
}

REQUIRED_SALES_COLUMNS = ["date", "sku", "qty", "revenue"]
REQUIRED_STOCK_COLUMNS = ["sku", "stock"]


@dataclass(frozen=True)
class ValidationResult:
    missing_sales_columns: list[str]
    missing_stock_columns: list[str]
    has_sales_data: bool
    has_stock_data: bool


class MissingColumnsError(ValueError):
    def __init__(self, missing: list[str]) -> None:
        self.missing = missing
        super().__init__("Не хватает обязательных колонок: " + ", ".join(missing))


def normalize_header(value: object) -> str:
    return str(value).strip().lower().replace("\ufeff", "")


def build_column_map(columns: list[str]) -> dict[str, str]:
    normalized_to_original = {normalize_header(column): column for column in columns}
    result: dict[str, str] = {}
    for canonical, aliases in CANONICAL_COLUMNS.items():
        for alias in aliases:
            normalized = normalize_header(alias)
            if normalized in normalized_to_original:
                result[canonical] = normalized_to_original[normalized]
                break
    return result


def validate_columns(columns: list[str]) -> ValidationResult:
    mapped = build_column_map(columns)
    sales_missing = [column for column in REQUIRED_SALES_COLUMNS if column not in mapped]
    stock_missing = [column for column in REQUIRED_STOCK_COLUMNS if column not in mapped]
    return ValidationResult(
        missing_sales_columns=sales_missing,
        missing_stock_columns=stock_missing,
        has_sales_data=not sales_missing,
        has_stock_data=not stock_missing,
    )
