from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from marketplace_ai_agent.schema import MissingColumnsError, validate_columns


@dataclass(frozen=True)
class AnalysisBundle:
    summary: dict[str, object]
    sales_by_sku: pd.DataFrame
    sales_by_category: pd.DataFrame
    abc_xyz: pd.DataFrame
    stock_risks: pd.DataFrame
    executive_summary: list[str]


def validate_input(frame: pd.DataFrame) -> None:
    validation = validate_columns(list(frame.columns))
    if not validation.has_sales_data:
        raise MissingColumnsError(validation.missing_sales_columns)


def _sku_dimensions(frame: pd.DataFrame) -> pd.DataFrame:
    columns = ["sku"] + [column for column in ["offer_id", "product_name", "category"] if column in frame.columns]
    return frame[columns].drop_duplicates("sku", keep="last")


def _abc_class(cumulative_share: float) -> str:
    if cumulative_share <= 0.8:
        return "A"
    if cumulative_share <= 0.95:
        return "B"
    return "C"


def _xyz_class(coefficient: float) -> str:
    if pd.isna(coefficient):
        return "Z"
    if coefficient <= 0.10:
        return "X"
    if coefficient <= 0.25:
        return "Y"
    return "Z"


def build_sales_by_sku(frame: pd.DataFrame) -> pd.DataFrame:
    missing = [column for column in ["sku", "qty", "revenue"] if column not in frame.columns]
    if missing:
        raise MissingColumnsError(missing)

    aggregations = {"qty": "sum", "revenue": "sum"}
    if "returns_qty" in frame.columns:
        aggregations["returns_qty"] = "sum"
    if "order_id" in frame.columns:
        aggregations["order_id"] = pd.Series.nunique

    sales = frame.groupby("sku", dropna=False).agg(aggregations).reset_index()
    sales = sales.rename(columns={"order_id": "orders"})
    if "orders" not in sales.columns:
        sales["orders"] = 0
    if "returns_qty" not in sales.columns:
        sales["returns_qty"] = 0
    sales["avg_price"] = sales["revenue"].div(sales["qty"].replace(0, pd.NA)).fillna(0)
    sales["return_rate"] = sales["returns_qty"].div(sales["qty"].replace(0, pd.NA)).fillna(0)
    return sales.merge(_sku_dimensions(frame), on="sku", how="left").sort_values(
        ["revenue", "qty"], ascending=False
    ).reset_index(drop=True)


def build_sales_by_category(sales_by_sku: pd.DataFrame) -> pd.DataFrame:
    if "category" not in sales_by_sku.columns:
        return pd.DataFrame(columns=["category", "qty", "revenue", "sku_count", "return_rate"])
    category = (
        sales_by_sku.groupby("category", dropna=False)
        .agg(
            qty=("qty", "sum"),
            revenue=("revenue", "sum"),
            sku_count=("sku", "nunique"),
            returns_qty=("returns_qty", "sum"),
        )
        .reset_index()
    )
    category["return_rate"] = category["returns_qty"].div(category["qty"].replace(0, pd.NA)).fillna(0)
    return category.sort_values("revenue", ascending=False).reset_index(drop=True)


def build_abc_xyz(frame: pd.DataFrame, sales_by_sku: pd.DataFrame) -> pd.DataFrame:
    result = sales_by_sku.copy()
    total_revenue = result["revenue"].sum()
    if total_revenue > 0:
        result["revenue_share"] = result["revenue"] / total_revenue
        result["cumulative_revenue_share"] = result["revenue_share"].cumsum()
    else:
        result["revenue_share"] = 0
        result["cumulative_revenue_share"] = 0
    result["abc_class"] = result["cumulative_revenue_share"].apply(_abc_class)

    dated = frame.dropna(subset=["date"]).copy() if "date" in frame.columns else pd.DataFrame()
    if dated.empty:
        result["demand_cv"] = pd.NA
        result["xyz_class"] = "Z"
        result["abc_xyz"] = result["abc_class"] + result["xyz_class"]
        return result

    dated["period"] = dated["date"].dt.to_period("W").astype(str)
    pivot = dated.pivot_table(index="sku", columns="period", values="qty", aggfunc="sum", fill_value=0)
    cv = pivot.std(axis=1).div(pivot.mean(axis=1).replace(0, pd.NA))
    result = result.merge(cv.rename("demand_cv").reset_index(), on="sku", how="left")
    result["xyz_class"] = result["demand_cv"].apply(_xyz_class)
    result["abc_xyz"] = result["abc_class"] + result["xyz_class"]
    return result


def build_stock_risks(frame: pd.DataFrame, abc_xyz: pd.DataFrame) -> pd.DataFrame:
    date_min = frame["date"].min() if "date" in frame.columns else pd.NaT
    date_max = frame["date"].max() if "date" in frame.columns else pd.NaT
    days = max(int((date_max - date_min).days) + 1, 1) if pd.notna(date_min) and pd.notna(date_max) else 1

    risks = abc_xyz.copy()
    risks["avg_daily_sales"] = risks["qty"] / days
    if "stock" in frame.columns:
        stock = frame.groupby("sku", dropna=False).agg(stock=("stock", "sum")).reset_index()
        if "reserved" in frame.columns:
            reserved = frame.groupby("sku", dropna=False).agg(reserved=("reserved", "sum")).reset_index()
            stock = stock.merge(reserved, on="sku", how="left")
        else:
            stock["reserved"] = 0
        stock["available_stock"] = (stock["stock"] - stock["reserved"]).clip(lower=0)
        risks = risks.merge(stock[["sku", "stock", "reserved", "available_stock"]], on="sku", how="left")
    else:
        risks["stock"] = pd.NA
        risks["reserved"] = 0
        risks["available_stock"] = pd.NA

    risks["days_of_stock"] = risks["available_stock"].div(risks["avg_daily_sales"].replace(0, pd.NA)).fillna(0)
    risks["stock_status"] = "OK"
    risks.loc[risks["available_stock"].fillna(0) <= 0, "stock_status"] = "OUT_OF_STOCK"
    risks.loc[(risks["available_stock"].fillna(0) > 0) & (risks["days_of_stock"] <= 7), "stock_status"] = "LOW_STOCK"
    risks.loc[(risks["available_stock"].fillna(0) > 0) & (risks["days_of_stock"] > 60), "stock_status"] = "OVERSTOCK"
    return risks.sort_values(["stock_status", "revenue"], ascending=[True, False]).reset_index(drop=True)


def build_summary(frame: pd.DataFrame, sales_by_sku: pd.DataFrame, stock_risks: pd.DataFrame) -> dict[str, object]:
    date_min = frame["date"].min() if "date" in frame.columns else pd.NaT
    date_max = frame["date"].max() if "date" in frame.columns else pd.NaT
    return {
        "rows": int(len(frame)),
        "date_min": date_min.date().isoformat() if pd.notna(date_min) else "",
        "date_max": date_max.date().isoformat() if pd.notna(date_max) else "",
        "sku_count": int(sales_by_sku["sku"].nunique()),
        "revenue": float(sales_by_sku["revenue"].sum()),
        "qty": float(sales_by_sku["qty"].sum()),
        "returns_qty": float(sales_by_sku["returns_qty"].sum()) if "returns_qty" in sales_by_sku else 0,
        "out_of_stock_sku": int((stock_risks["stock_status"] == "OUT_OF_STOCK").sum()),
        "low_stock_sku": int((stock_risks["stock_status"] == "LOW_STOCK").sum()),
    }


def build_executive_summary(
    summary: dict[str, object], sales_by_sku: pd.DataFrame, stock_risks: pd.DataFrame
) -> list[str]:
    lines = [
        f"Период анализа: {summary['date_min'] or 'не определен'} - {summary['date_max'] or 'не определен'}.",
        f"Выручка: {summary['revenue']:,.2f}; продано единиц: {summary['qty']:,.0f}; SKU в анализе: {summary['sku_count']}.",
        f"Риски по остаткам: out-of-stock SKU - {summary['out_of_stock_sku']}, низкий остаток до 7 дней - {summary['low_stock_sku']}.",
    ]
    if not sales_by_sku.empty:
        row = sales_by_sku.iloc[0]
        name = row.get("product_name", row["sku"])
        lines.append(f"Главный SKU по выручке: {name} ({row['sku']}) - {row['revenue']:,.2f}.")
    if stock_risks[stock_risks["stock_status"].isin(["OUT_OF_STOCK", "LOW_STOCK"])].empty:
        lines.append("Критичных рисков out-of-stock по загруженным данным не найдено.")
    else:
        lines.append("Приоритет: проверить поставку и доступность товаров с высоким спросом и низким остатком.")
    return lines


def analyze(frame: pd.DataFrame) -> AnalysisBundle:
    validate_input(frame)
    sales_by_sku = build_sales_by_sku(frame)
    sales_by_category = build_sales_by_category(sales_by_sku)
    abc_xyz = build_abc_xyz(frame, sales_by_sku)
    stock_risks = build_stock_risks(frame, abc_xyz)
    summary = build_summary(frame, sales_by_sku, stock_risks)
    executive_summary = build_executive_summary(summary, sales_by_sku, stock_risks)
    return AnalysisBundle(summary, sales_by_sku, sales_by_category, abc_xyz, stock_risks, executive_summary)
