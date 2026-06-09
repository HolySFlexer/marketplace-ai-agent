from __future__ import annotations

from pathlib import Path

import pandas as pd

from marketplace_ai_agent.schema import build_column_map


SUPPORTED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def ensure_output_dirs(root: Path) -> None:
    (root / "data" / "processed").mkdir(parents=True, exist_ok=True)
    (root / "reports").mkdir(parents=True, exist_ok=True)


def list_input_files(input_path: Path) -> list[Path]:
    if input_path.is_file():
        return [input_path] if input_path.suffix.lower() in SUPPORTED_EXTENSIONS else []
    return [
        path
        for path in sorted(input_path.rglob("*"))
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]


def read_export_file(path: Path) -> list[pd.DataFrame]:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        frame = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
        frame["source_file"] = path.name
        frame["source_sheet"] = ""
        return [frame]
    if suffix in {".xlsx", ".xls"}:
        frames = []
        for sheet_name, frame in pd.read_excel(path, sheet_name=None).items():
            frame = frame.copy()
            frame["source_file"] = path.name
            frame["source_sheet"] = str(sheet_name)
            frames.append(frame)
        return frames
    return []


def load_exports(input_path: Path) -> pd.DataFrame:
    frames: list[pd.DataFrame] = []
    for file_path in list_input_files(input_path):
        frames.extend(read_export_file(file_path))
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True, sort=False)


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    column_map = build_column_map(list(frame.columns))
    renamed = {source: canonical for canonical, source in column_map.items()}
    normalized = frame.rename(columns=renamed).copy()
    for column in ["date", "qty", "revenue", "returns_qty", "stock", "reserved"]:
        if column not in normalized.columns:
            continue
        if column == "date":
            normalized[column] = pd.to_datetime(normalized[column], errors="coerce")
        else:
            normalized[column] = pd.to_numeric(normalized[column], errors="coerce").fillna(0)
    for column in ["sku", "offer_id", "product_name", "category", "warehouse"]:
        if column in normalized.columns:
            normalized[column] = normalized[column].astype(str).str.strip()
    return normalized
