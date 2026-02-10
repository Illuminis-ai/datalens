import pandas as pd
import os
from typing import Any


def infer_dtype(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series):
        return "boolean"
    if pd.api.types.is_integer_dtype(series) or pd.api.types.is_float_dtype(series):
        return "number"
    if pd.api.types.is_datetime64_any_dtype(series):
        return "date"
    # Try to parse as dates
    try:
        non_null = series.dropna()
        if len(non_null) > 0:
            pd.to_datetime(non_null.head(20))
            return "date"
    except (ValueError, TypeError):
        pass
    return "string"


def safe_value(val: Any) -> Any:
    if pd.isna(val):
        return None
    if isinstance(val, (pd.Timestamp,)):
        return str(val)
    if hasattr(val, 'item'):
        return val.item()
    return val


def parse_file(file_path: str, file_name: str) -> dict:
    ext = os.path.splitext(file_name)[1].lower()
    if ext == ".csv":
        df = pd.read_csv(file_path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(file_path, engine="openpyxl")
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    file_size = os.path.getsize(file_path)

    columns = []
    for col in df.columns:
        dtype = infer_dtype(df[col])
        samples = [safe_value(v) for v in df[col].dropna().head(3).tolist()]
        columns.append({
            "name": str(col),
            "dtype": dtype,
            "sample_values": samples,
        })

    preview_rows = []
    for _, row in df.head(20).iterrows():
        preview_rows.append({str(k): safe_value(v) for k, v in row.items()})

    return {
        "file_name": file_name,
        "file_size_bytes": file_size,
        "row_count": len(df),
        "column_count": len(df.columns),
        "columns": columns,
        "preview_rows": preview_rows,
    }
