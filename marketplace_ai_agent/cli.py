from __future__ import annotations

import argparse
from pathlib import Path

from marketplace_ai_agent.analysis import analyze
from marketplace_ai_agent.io import ensure_output_dirs, load_exports, normalize_columns
from marketplace_ai_agent.reporting import save_processed, write_excel_report
from marketplace_ai_agent.schema import MissingColumnsError


def run_report(input_path: Path, output_name: str) -> int:
    root = Path.cwd()
    raw_path = root / "data" / "raw"
    resolved_input = input_path.resolve()
    ensure_output_dirs(root)

    if raw_path.exists() and (resolved_input == raw_path.resolve() or raw_path.resolve() in resolved_input.parents):
        print("Читаю data/raw только на чтение. Исходные выгрузки не изменяются.")

    frame = load_exports(input_path)
    if frame.empty:
        print("Не найдено CSV/XLSX файлов для анализа.")
        return 1

    normalized = normalize_columns(frame)
    try:
        bundle = analyze(normalized)
    except MissingColumnsError as error:
        print(error)
        return 1

    processed_path = root / "data" / "processed" / "normalized_ozon_exports.csv"
    report_path = root / "reports" / output_name
    save_processed(normalized, processed_path)
    write_excel_report(bundle, report_path)

    print("Краткий вывод")
    for line in bundle.executive_summary:
        print(f"- {line}")
    print("")
    print(f"Строк проверено: {bundle.summary['rows']}")
    print(f"Период: {bundle.summary['date_min']} - {bundle.summary['date_max']}")
    print(f"Обработанные данные: {processed_path}")
    print(f"Excel-отчет: {report_path}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="AI-агент для анализа продаж Ozon.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    report_parser = subparsers.add_parser("report", help="Создать Excel-отчет по выгрузкам Ozon.")
    report_parser.add_argument("input_path", type=Path, help="Файл или папка с CSV/XLSX выгрузками.")
    report_parser.add_argument("--output-name", default="ozon_sales_report.xlsx", help="Имя Excel-отчета в reports.")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "report":
        return run_report(args.input_path, args.output_name)
    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
