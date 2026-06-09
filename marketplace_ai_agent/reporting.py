from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.utils.dataframe import dataframe_to_rows

from marketplace_ai_agent.analysis import AnalysisBundle


HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(color="FFFFFF", bold=True)
OOS_FILL = PatternFill("solid", fgColor="F4CCCC")
LOW_STOCK_FILL = PatternFill("solid", fgColor="FFF2CC")


def save_processed(frame: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(output_path, index=False, encoding="utf-8-sig")


def _append_frame(workbook: Workbook, sheet_name: str, frame: pd.DataFrame) -> None:
    sheet = workbook.create_sheet(sheet_name)
    for row in dataframe_to_rows(frame, index=False, header=True):
        sheet.append(row)

    sheet.freeze_panes = "A2"
    if sheet.max_row > 1 and sheet.max_column > 1:
        sheet.auto_filter.ref = sheet.dimensions

    for cell in sheet[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT

    for column_index, column_name in enumerate(frame.columns, start=1):
        letter = get_column_letter(column_index)
        sample_width = max([len(str(column_name))] + [len(str(value)) for value in frame[column_name].head(100)])
        sheet.column_dimensions[letter].width = min(max(sample_width + 4, 12), 48)

        if column_name in {"revenue", "avg_price"}:
            number_format = '#,##0.00'
        elif column_name.endswith("rate") or column_name.endswith("share"):
            number_format = "0.0%"
        elif column_name in {"qty", "returns_qty", "orders", "stock", "reserved", "available_stock"}:
            number_format = '#,##0'
        else:
            number_format = None
        if number_format:
            for row_index in range(2, sheet.max_row + 1):
                sheet.cell(row_index, column_index).number_format = number_format


def _highlight_stock_status(workbook: Workbook) -> None:
    sheet = workbook["Stock Risks"]
    headers = [cell.value for cell in sheet[1]]
    if "stock_status" not in headers:
        return
    status_column = headers.index("stock_status") + 1
    for row_index in range(2, sheet.max_row + 1):
        cell = sheet.cell(row_index, status_column)
        if cell.value == "OUT_OF_STOCK":
            cell.fill = OOS_FILL
        elif cell.value == "LOW_STOCK":
            cell.fill = LOW_STOCK_FILL


def write_excel_report(bundle: AnalysisBundle, report_path: Path) -> None:
    report_path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    default_sheet = workbook.active
    workbook.remove(default_sheet)

    summary_rows = [["Показатель", "Значение"]]
    summary_rows.extend([[key, value] for key, value in bundle.summary.items()])
    summary_rows.append(["", ""])
    summary_rows.append(["Executive summary", ""])
    for line in bundle.executive_summary:
        summary_rows.append([line, ""])
    summary_frame = pd.DataFrame(summary_rows[1:], columns=summary_rows[0])

    _append_frame(workbook, "Executive Summary", summary_frame)
    workbook["Executive Summary"].column_dimensions["A"].width = 95
    workbook["Executive Summary"].column_dimensions["B"].width = 24

    _append_frame(workbook, "Sales by SKU", bundle.sales_by_sku)
    _append_frame(workbook, "Sales by Category", bundle.sales_by_category)
    _append_frame(workbook, "ABC XYZ", bundle.abc_xyz)
    _append_frame(workbook, "Stock Risks", bundle.stock_risks)
    _highlight_stock_status(workbook)

    workbook.save(report_path)
