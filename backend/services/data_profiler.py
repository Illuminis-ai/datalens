"""
Statistical data profiler — runs pure Python/pandas analysis on uploaded data
to detect anomalies before sending findings to the LLM.
"""

import os
import tempfile
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Any

from utils.aws_s3 import get_s3_client
from utils.local_storage import local_path_for_key

CATEGORIES = [
    {"category": "Revenue", "keywords": ["rev", "sales", "mrr", "arr", "income"]},
    {"category": "COGS / Cost of Goods Sold", "keywords": ["cost", "cogs"]},
    {"category": "Operating Expenses", "keywords": ["expense", "opex", "sga", "r&d", "marketing"]},
    {"category": "Headcount & HR", "keywords": ["employee", "head", "salary", "comp", "hire", "turnover", "hr"]},
    {"category": "Facilities & Real Estate", "keywords": ["lease", "rent", "sqft", "property", "facility", "real estate"]},
    {"category": "Customer Data", "keywords": ["customer", "churn", "ltv", "segment", "client", "account"]},
    {"category": "Debt & Capital Structure", "keywords": ["debt", "loan", "interest", "covenant", "capital"]},
    {"category": "Working Capital", "keywords": ["ar", "ap", "inventory", "receivable", "payable", "working"]},
]


def classify_column(col_name: str) -> str:
    col_lower = col_name.lower()
    for cat in CATEGORIES:
        for kw in cat["keywords"]:
            if kw in col_lower:
                return cat["category"]
    return "General / Uncategorized"


def _load_dataframe(s3_key: str) -> pd.DataFrame:
    """Load a DataFrame from local cache if available, otherwise download from S3."""
    ext = os.path.splitext(s3_key)[1].lower()

    # Try local file first
    local_path = local_path_for_key(s3_key)
    if os.path.exists(local_path):
        if ext == ".csv":
            return pd.read_csv(local_path)
        else:
            return pd.read_excel(local_path, engine="openpyxl")

    # Fall back to S3
    s3 = get_s3_client()
    data = s3.download_file(s3_key)

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(data)
        tmp_path = tmp.name

    try:
        if ext == ".csv":
            return pd.read_csv(tmp_path)
        else:
            return pd.read_excel(tmp_path, engine="openpyxl")
    finally:
        os.unlink(tmp_path)


def _safe(val: Any) -> Any:
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    if pd.isna(val):
        return None
    return val


def _profile_dataframe(df: pd.DataFrame, file_name: str) -> dict:
    """
    Core profiling logic on a DataFrame.
    Returns a structured dict of findings that the AI analyzer will interpret.
    """
    row_count = len(df)
    col_count = len(df.columns)
    col_to_cat = {col: classify_column(col) for col in df.columns}

    findings = {
        "file_name": file_name,
        "row_count": row_count,
        "column_count": col_count,
        "columns": [],
        "missing_values": [],
        "duplicates": {},
        "outliers": [],
        "format_inconsistencies": [],
        "type_mismatches": [],
        "stale_dates": [],
        "negative_values": [],
        "out_of_range": [],
        "summary_stats": {},
    }

    # ── Column-level profiling ──
    for col in df.columns:
        series = df[col]
        cat = col_to_cat[col]
        col_info = {
            "name": col,
            "category": cat,
            "dtype": str(series.dtype),
            "null_count": int(series.isna().sum()),
            "null_pct": round(100.0 * series.isna().sum() / max(row_count, 1), 1),
            "unique_count": int(series.nunique()),
            "sample_values": [_safe(v) for v in series.dropna().head(5).tolist()],
        }
        findings["columns"].append(col_info)

        # ── Missing values ──
        null_count = int(series.isna().sum())
        if null_count > 0:
            null_rows = df.index[series.isna()].tolist()
            row_examples = null_rows[:10]
            findings["missing_values"].append({
                "column": col,
                "category": cat,
                "count": null_count,
                "pct": round(100.0 * null_count / row_count, 1),
                "example_rows": [int(r) + 2 for r in row_examples],
            })

        # ── Outliers (IQR method on numeric columns) ──
        numeric = pd.to_numeric(series, errors="coerce")
        non_null_numeric = numeric.dropna()
        if len(non_null_numeric) > 10:
            q1 = non_null_numeric.quantile(0.25)
            q3 = non_null_numeric.quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lower = q1 - 3.0 * iqr
                upper = q3 + 3.0 * iqr
                outlier_mask = (numeric < lower) | (numeric > upper)
                outlier_rows = df.index[outlier_mask].tolist()
                if outlier_rows:
                    outlier_values = [_safe(numeric.iloc[r]) for r in outlier_rows[:5]]
                    median_val = _safe(non_null_numeric.median())
                    findings["outliers"].append({
                        "column": col,
                        "category": cat,
                        "count": len(outlier_rows),
                        "example_rows": [int(r) + 2 for r in outlier_rows[:5]],
                        "example_values": outlier_values,
                        "median": median_val,
                        "iqr_lower": _safe(lower),
                        "iqr_upper": _safe(upper),
                    })

            # ── Negative values in columns that should be positive ──
            positive_keywords = ["amount", "total", "cost", "price", "salary", "rent",
                                 "revenue", "balance", "qty", "quantity", "sqft", "value", "tax"]
            if any(kw in col.lower() for kw in positive_keywords):
                neg_mask = numeric < 0
                neg_rows = df.index[neg_mask].tolist()
                if neg_rows:
                    findings["negative_values"].append({
                        "column": col,
                        "category": cat,
                        "count": len(neg_rows),
                        "example_rows": [int(r) + 2 for r in neg_rows[:5]],
                        "example_values": [_safe(numeric.iloc[r]) for r in neg_rows[:5]],
                    })

        # ── Percentage columns out of 0-100 range ──
        if "pct" in col.lower() or "percent" in col.lower() or "rate" in col.lower():
            if len(non_null_numeric) > 0:
                oor_mask = (numeric < 0) | (numeric > 100)
                oor_rows = df.index[oor_mask.fillna(False)].tolist()
                if oor_rows:
                    findings["out_of_range"].append({
                        "column": col,
                        "category": cat,
                        "count": len(oor_rows),
                        "example_rows": [int(r) + 2 for r in oor_rows[:5]],
                        "example_values": [_safe(numeric.iloc[r]) for r in oor_rows[:5]],
                        "expected_range": "0–100",
                    })

        # ── Type mismatches (non-numeric values in mostly-numeric columns) ──
        if len(non_null_numeric) > 0:
            non_null_original = series.dropna()
            coerced = pd.to_numeric(non_null_original, errors="coerce")
            mismatch_count = int(coerced.isna().sum() - series.isna().sum())
            if mismatch_count > 0:
                mismatch_mask = coerced.isna() & non_null_original.notna()
                mismatch_examples = non_null_original[mismatch_mask].head(5).tolist()
                mismatch_rows = non_null_original.index[mismatch_mask].tolist()[:5]
                findings["type_mismatches"].append({
                    "column": col,
                    "category": cat,
                    "count": mismatch_count,
                    "example_rows": [int(r) + 2 for r in mismatch_rows],
                    "example_values": [str(v) for v in mismatch_examples],
                    "expected_type": "numeric",
                })

        # ── Date format inconsistencies ──
        if series.dtype == object:
            date_formats_found = set()
            for val in series.dropna().head(200):
                s = str(val).strip()
                if len(s) == 10:
                    if s[4] == '-' and s[7] == '-':
                        date_formats_found.add("YYYY-MM-DD")
                    elif s[2] == '/' and s[5] == '/':
                        date_formats_found.add("MM/DD/YYYY")
            if len(date_formats_found) > 1:
                findings["format_inconsistencies"].append({
                    "column": col,
                    "category": cat,
                    "type": "mixed_date_formats",
                    "formats_found": list(date_formats_found),
                    "description": f"Mixed date formats in '{col}': {', '.join(date_formats_found)}",
                })

        # ── Casing inconsistencies in categorical columns ──
        if series.dtype == object and series.nunique() < 20 and len(series.dropna()) > 5:
            values = series.dropna().astype(str).tolist()
            lower_groups = {}
            for v in values:
                lower_groups.setdefault(v.lower(), set()).add(v)
            inconsistent = {k: list(vs) for k, vs in lower_groups.items() if len(vs) > 1}
            if inconsistent:
                findings["format_inconsistencies"].append({
                    "column": col,
                    "category": cat,
                    "type": "casing_inconsistency",
                    "examples": {k: v for k, v in list(inconsistent.items())[:3]},
                    "description": f"Casing inconsistency in '{col}': e.g. {list(inconsistent.values())[0]}",
                })

        # ── Stale dates ──
        if series.dtype == object:
            try:
                parsed = pd.to_datetime(series, errors="coerce", format="mixed")
                cutoff = datetime.now() - timedelta(days=18 * 30)
                stale_mask = parsed < cutoff
                stale_mask = stale_mask.fillna(False)
                stale_rows = df.index[stale_mask].tolist()
                if stale_rows:
                    findings["stale_dates"].append({
                        "column": col,
                        "category": cat,
                        "count": len(stale_rows),
                        "example_rows": [int(r) + 2 for r in stale_rows[:5]],
                        "example_values": [str(series.iloc[r]) for r in stale_rows[:5]],
                        "cutoff": cutoff.strftime("%Y-%m-%d"),
                    })
            except Exception:
                pass

    # ── Duplicate rows ──
    dup_mask = df.duplicated(keep=False)
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        dup_rows = df.index[dup_mask].tolist()
        findings["duplicates"] = {
            "total_duplicate_rows": dup_count,
            "unique_duplicate_groups": int(df.duplicated(keep="first").sum()),
            "example_rows": [int(r) + 2 for r in dup_rows[:10]],
        }

    # ── Summary stats for numeric columns ──
    for col in df.select_dtypes(include=[np.number]).columns:
        s = df[col]
        findings["summary_stats"][col] = {
            "mean": _safe(s.mean()),
            "median": _safe(s.median()),
            "std": _safe(s.std()),
            "min": _safe(s.min()),
            "max": _safe(s.max()),
        }

    return findings


def profile_data(project_id: str, file_preview: dict) -> dict:
    """
    Run statistical profiling on a single uploaded file.
    Returns a structured dict of findings that the AI analyzer will interpret.

    Note: This legacy path requires a matching file in S3. Prefer profile_multiple_files.
    """
    file_name = file_preview["file_name"]
    # Attempt to find the file in S3 under the data/ prefix
    s3 = get_s3_client()
    ext = os.path.splitext(file_name)[1].lower()
    for candidate_ext in [ext, ".csv", ".xlsx", ".xls"]:
        s3_key = f"data/{project_id}{candidate_ext}"
        if s3.file_exists(s3_key):
            df = _load_dataframe(s3_key)
            return _profile_dataframe(df, file_name)
    raise FileNotFoundError(f"Uploaded file not found in S3 for project {project_id}")


def profile_multiple_files(project_id: str, files: list) -> dict:
    """
    Profile multiple uploaded files by concatenating them.
    files: list of {file_id, file_name, s3_key, file_preview}
    Returns a combined findings dict.
    """
    dfs = []
    file_names = []
    for f in files:
        df = _load_dataframe(f["s3_key"])
        dfs.append(df)
        file_names.append(f["file_name"])

    if not dfs:
        raise ValueError("No files to profile")

    combined = pd.concat(dfs, ignore_index=True)
    combined_name = ", ".join(file_names)
    return _profile_dataframe(combined, combined_name)
