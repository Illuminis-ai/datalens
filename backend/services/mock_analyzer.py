import random
import math
from datetime import datetime, timezone
from typing import List


ANOMALY_TYPES = [
    {"type": "Missing Values", "base_weight": 0.30, "severity": "High"},
    {"type": "Duplicate Records", "base_weight": 0.10, "severity": "Medium"},
    {"type": "Format Inconsistencies", "base_weight": 0.15, "severity": "Medium"},
    {"type": "Outliers", "base_weight": 0.20, "severity": "High"},
    {"type": "Misclassified Data", "base_weight": 0.08, "severity": "Low"},
    {"type": "Referential Gaps", "base_weight": 0.07, "severity": "Medium"},
    {"type": "Stale Data", "base_weight": 0.10, "severity": "Low"},
]

CATEGORIES = [
    {"category": "Revenue", "base_score": 88, "keywords": ["rev", "sales", "mrr", "arr", "income"]},
    {"category": "COGS / Cost of Goods Sold", "base_score": 72, "keywords": ["cost", "cogs"]},
    {"category": "Operating Expenses", "base_score": 70, "keywords": ["expense", "opex", "sga", "r&d", "marketing"]},
    {"category": "Headcount & HR", "base_score": 65, "keywords": ["employee", "head", "salary", "comp", "hire", "turnover", "hr"]},
    {"category": "Facilities & Real Estate", "base_score": 55, "keywords": ["lease", "rent", "sqft", "property", "facility", "real estate"]},
    {"category": "Customer Data", "base_score": 85, "keywords": ["customer", "churn", "ltv", "segment", "client", "account"]},
    {"category": "Debt & Capital Structure", "base_score": 68, "keywords": ["debt", "loan", "interest", "covenant", "capital"]},
    {"category": "Working Capital", "base_score": 58, "keywords": ["ar", "ap", "inventory", "receivable", "payable", "working"]},
]

ISSUE_TEMPLATES = [
    {
        "anomaly_type": "Missing Values",
        "severity": "High",
        "desc": "Missing values in '{col}' for rows {r1}–{r2}. {n} records affected.",
        "rec": "Review and fill missing {col} values. Consider imputing from related data or flagging for manual review.",
    },
    {
        "anomaly_type": "Outliers",
        "severity": "High",
        "desc": "Outlier detected: '{col}' value of {val} in row {r1} is {mult}x the column median.",
        "rec": "Verify the {col} entry in row {r1}. This may be a data entry error (extra zero or misplaced decimal).",
    },
    {
        "anomaly_type": "Format Inconsistencies",
        "severity": "Medium",
        "desc": "Format inconsistency in '{col}': {n} records use a different format than the majority.",
        "rec": "Standardize the format for '{col}' across all records to ensure consistency.",
    },
    {
        "anomaly_type": "Duplicate Records",
        "severity": "Medium",
        "desc": "Potential duplicate: Rows {r1} and {r2} share identical values across {n} of {total} columns.",
        "rec": "Review rows {r1} and {r2} and remove or merge the duplicate entry.",
    },
    {
        "anomaly_type": "Misclassified Data",
        "severity": "Low",
        "desc": "Values in '{col}' appear to be misclassified. {n} records contain unexpected data types.",
        "rec": "Verify data entry for '{col}'. Values may have been entered in the wrong column.",
    },
    {
        "anomaly_type": "Referential Gaps",
        "severity": "Medium",
        "desc": "Referential gap in '{col}': {n} records reference values not found in expected lookup data.",
        "rec": "Reconcile '{col}' references with the source data. {n} records may need manual correction.",
    },
    {
        "anomaly_type": "Stale Data",
        "severity": "Low",
        "desc": "Stale data: {n} records in '{col}' have timestamps older than 18 months.",
        "rec": "Review stale records in '{col}' and determine if they should be archived or refreshed.",
    },
]

MOCK_HEADLINES = [
    "Critical data gaps in financial records may compromise portfolio valuation accuracy",
    "Widespread format inconsistencies across HR and facilities data require immediate standardization",
    "Revenue data quality is strong but working capital records show significant anomalies",
    "Missing values in key financial columns pose risk to quarterly reporting accuracy",
    "Data quality issues concentrated in operational datasets could impact due diligence timelines",
]

MOCK_TAKEAWAYS = [
    "Missing values are concentrated in financial columns, particularly revenue and cost fields, affecting {pct}% of records.",
    "Duplicate records account for {dup_pct}% of total entries, primarily in customer and transaction data.",
    "Format inconsistencies in date fields create reconciliation challenges across {n_files} data sources.",
    "Outlier values in monetary columns suggest potential data entry errors that could skew financial analysis.",
    "Stale date entries older than 18 months indicate data refresh processes may not be running consistently.",
    "Category-level analysis shows Facilities & Real Estate data has the lowest quality score at {low_score}/100.",
    "High-severity issues make up {crit_pct}% of all findings, requiring immediate attention before reporting.",
]

MOCK_RECOMMENDATIONS = [
    "Implement automated null-value checks on all financial columns before data ingestion.",
    "Establish a standardized date format (ISO 8601) across all data sources and enforce via validation rules.",
    "Run deduplication routines on customer and transaction tables, prioritizing records with identical key fields.",
    "Set up outlier alerting thresholds for monetary columns using IQR-based bounds from this analysis.",
    "Schedule quarterly data freshness audits to flag and remediate stale records proactively.",
    "Create a data quality scorecard dashboard to track improvements across categories over time.",
    "Assign data stewards per category to own quality metrics and drive remediation efforts.",
]


def _classify_column(col_name: str) -> str:
    col_lower = col_name.lower()
    for cat in CATEGORIES:
        for kw in cat["keywords"]:
            if kw in col_lower:
                return cat["category"]
    return "General / Uncategorized"


def _rating(score: int) -> str:
    if score >= 80:
        return "High"
    if score >= 50:
        return "Medium"
    return "Low"


def run_mock_analysis(project_id: str, file_preview: dict = None, files: list = None) -> dict:
    rng = random.Random(hash(project_id))

    # Build combined column info from files or single file_preview
    if files and len(files) > 0:
        row_count = sum(f["file_preview"]["row_count"] for f in files)
        all_columns = {}
        for f in files:
            for c in f["file_preview"]["columns"]:
                if c["name"] not in all_columns:
                    all_columns[c["name"]] = c
        columns = list(all_columns.values())
        col_count = len(columns)
    elif file_preview:
        row_count = file_preview["row_count"]
        col_count = file_preview["column_count"]
        columns = file_preview["columns"]
    else:
        row_count = 100
        col_count = 10
        columns = []

    col_names = [c["name"] for c in columns] if columns else ["col_a", "col_b", "col_c"]

    overall_score = rng.randint(45, 92)
    total_issues = max(10, int(row_count * rng.uniform(0.05, 0.25)))
    critical_issues = max(1, int(total_issues * rng.uniform(0.03, 0.08)))
    pass_rate = round(100.0 * (1 - total_issues / max(row_count, 1)), 1)
    pass_rate = max(50.0, min(99.0, pass_rate))
    duration = round(rng.uniform(1.5, 5.0), 1)

    # Anomaly breakdown
    remaining = total_issues
    anomaly_breakdown = []
    for i, atype in enumerate(ANOMALY_TYPES):
        if i == len(ANOMALY_TYPES) - 1:
            count = remaining
        else:
            weight = atype["base_weight"] * rng.uniform(0.6, 1.4)
            count = max(1, int(total_issues * weight))
            count = min(count, remaining - (len(ANOMALY_TYPES) - i - 1))
        remaining -= count
        anomaly_breakdown.append({
            "type": atype["type"],
            "count": count,
            "percentage": round(100.0 * count / total_issues, 1),
            "severity": atype["severity"],
        })

    # Category scores
    col_to_cat = {c: _classify_column(c) for c in col_names}
    cat_cols = {}
    for c, cat in col_to_cat.items():
        cat_cols.setdefault(cat, []).append(c)

    all_cats = set(c["category"] for c in CATEGORIES) | set(col_to_cat.values())
    category_scores = []
    for cat_def in CATEGORIES:
        cat = cat_def["category"]
        base = cat_def["base_score"]
        score = max(30, min(98, base + rng.randint(-15, 10)))
        cat_col_list = cat_cols.get(cat, [])
        rec_count = max(0, int(row_count * len(cat_col_list) / max(col_count, 1)))
        if rec_count == 0:
            rec_count = rng.randint(50, 300)
        issue_count = max(0, int(rec_count * rng.uniform(0.01, 0.15)))
        top_issue_type = rng.choice(ANOMALY_TYPES)["type"]
        trend = rng.choice(["improving", "degrading"])
        category_scores.append({
            "category": cat,
            "score": score,
            "rating": _rating(score),
            "record_count": rec_count,
            "issue_count": issue_count,
            "top_issue": top_issue_type,
            "trend": trend,
        })

    if "General / Uncategorized" in all_cats:
        cat_col_list = cat_cols.get("General / Uncategorized", [])
        rec_count = max(50, int(row_count * len(cat_col_list) / max(col_count, 1)))
        score = rng.randint(50, 80)
        category_scores.append({
            "category": "General / Uncategorized",
            "score": score,
            "rating": _rating(score),
            "record_count": rec_count,
            "issue_count": max(1, int(rec_count * rng.uniform(0.02, 0.1))),
            "top_issue": rng.choice(ANOMALY_TYPES)["type"],
            "trend": rng.choice(["improving", "degrading"]),
        })

    # Generate detailed issues
    num_issues = rng.randint(30, 80)
    issues: List[dict] = []
    for i in range(num_issues):
        template = rng.choice(ISSUE_TEMPLATES)
        col = rng.choice(col_names)
        cat = col_to_cat.get(col, "General / Uncategorized")
        r1 = rng.randint(2, max(3, row_count - 10))
        r2 = r1 + rng.randint(1, 8)
        n = rng.randint(2, 25)
        val = f"${rng.uniform(1, 50):.1f}M"
        mult = round(rng.uniform(3.0, 15.0), 1)

        desc = template["desc"].format(col=col, r1=r1, r2=r2, n=n, total=col_count, val=val, mult=mult)
        rec = template["rec"].format(col=col, r1=r1, r2=r2, n=n)

        if r1 == r2 or "row {r1}" in template["desc"]:
            row_range = f"Row {r1}"
        else:
            row_range = f"Rows {r1}–{r2}"

        issues.append({
            "id": f"issue-{i+1:03d}",
            "severity": template["severity"],
            "category": cat,
            "anomaly_type": template["anomaly_type"],
            "column_name": col,
            "row_range": row_range,
            "description": desc,
            "recommendation": rec,
        })

    # Generate headline, takeaways, and recommendations
    headline = rng.choice(MOCK_HEADLINES)

    lowest_cat = min(category_scores, key=lambda c: c["score"])
    takeaway_pool = list(MOCK_TAKEAWAYS)
    rng.shuffle(takeaway_pool)
    key_takeaways = []
    for t in takeaway_pool[:rng.randint(3, 5)]:
        key_takeaways.append(
            t.format(
                pct=round(rng.uniform(5, 25), 1),
                dup_pct=round(rng.uniform(2, 12), 1),
                n_files=rng.randint(2, 5),
                low_score=lowest_cat["score"],
                crit_pct=round(100 * critical_issues / max(total_issues, 1), 1),
            )
        )

    rec_pool = list(MOCK_RECOMMENDATIONS)
    rng.shuffle(rec_pool)
    recommendations = rec_pool[:rng.randint(3, 5)]

    return {
        "project_id": project_id,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": duration,
        "overall_score": overall_score,
        "overall_rating": _rating(overall_score),
        "total_records": row_count,
        "total_issues": total_issues,
        "critical_issues": critical_issues,
        "pass_rate": pass_rate,
        "summary": f"Analysis of {row_count:,} records across {col_count} columns identified {total_issues} data quality issues. "
                   f"Overall quality score is {overall_score}/100 ({_rating(overall_score)}).",
        "headline": headline,
        "key_takeaways": key_takeaways,
        "recommendations": recommendations,
        "anomaly_breakdown": anomaly_breakdown,
        "category_scores": category_scores,
        "issues": issues,
    }
