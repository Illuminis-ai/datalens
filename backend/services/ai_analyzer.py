"""
AI-powered data quality analyzer.
1. Runs the statistical data profiler on the uploaded file(s).
2. Sends findings to Claude (Anthropic API) for interpretation.
3. Parses the structured JSON response into the schema the frontend expects.
"""

import os
import json
import time
import logging
from datetime import datetime, timezone

import anthropic

from services.data_profiler import profile_data, profile_multiple_files, classify_column

logger = logging.getLogger(__name__)

ANTHROPIC_MODEL = "claude-sonnet-4-5-20250929"

SYSTEM_PROMPT = """\
You are DataLens, an expert data quality analyst for private equity firms.

You will receive a structured profiling report of a dataset that was uploaded for quality assessment.
The profiling report contains statistical findings: missing values, outliers, duplicates, format \
inconsistencies, type mismatches, stale dates, negative values, and out-of-range values.

Your job is to analyze these findings and return a JSON object with the EXACT schema below. \
Do NOT include any text outside the JSON. Return ONLY valid JSON.

Required JSON schema:
{
  "overall_score": <int 0-100>,
  "overall_rating": "<High|Medium|Low>",
  "summary": "<2-3 sentence executive summary of data quality>",
  "headline": "<A single impactful headline sentence summarizing the most important data quality finding, e.g. 'Critical gaps in revenue data threaten portfolio valuation accuracy'>",
  "key_takeaways": [
    "<takeaway 1>",
    "<takeaway 2>",
    "<takeaway 3>"
  ],
  "recommendations": [
    "<recommendation 1>",
    "<recommendation 2>",
    "<recommendation 3>"
  ],
  "anomaly_breakdown": [
    {
      "type": "<anomaly type name>",
      "count": <int>,
      "percentage": <float>,
      "severity": "<High|Medium|Low>"
    }
  ],
  "category_scores": [
    {
      "category": "<category name>",
      "score": <int 0-100>,
      "rating": "<High|Medium|Low>",
      "record_count": <int>,
      "issue_count": <int>,
      "top_issue": "<most common anomaly type for this category>",
      "trend": "<improving|degrading>"
    }
  ],
  "issues": [
    {
      "id": "<issue-001 format>",
      "severity": "<High|Medium|Low>",
      "category": "<category name>",
      "anomaly_type": "<anomaly type>",
      "column_name": "<column from the dataset>",
      "row_range": "<e.g. Row 45 or Rows 45-52>",
      "description": "<clear, specific description referencing actual column names and values>",
      "recommendation": "<actionable fix recommendation>"
    }
  ]
}

Rules:
- overall_score 80-100 = "High", 50-79 = "Medium", 0-49 = "Low"
- The anomaly types are: Missing Values, Duplicate Records, Format Inconsistencies, Outliers, \
Misclassified Data, Referential Gaps, Stale Data
- Categories: Revenue, COGS / Cost of Goods Sold, Operating Expenses, Headcount & HR, \
Facilities & Real Estate, Customer Data, Debt & Capital Structure, Working Capital, \
General / Uncategorized
- Generate issues for EVERY finding in the profiling report. Reference actual column names, \
row numbers, and values from the data.
- Percentage fields in anomaly_breakdown should sum to ~100%.
- Be specific: mention actual column names, actual values, actual row numbers from the profiler data.
- For category_scores, only include categories that have columns mapped to them.
- trend should be "degrading" if issue_count is high relative to record_count, else "improving".
- headline should be a single powerful sentence highlighting the most critical data quality concern.
- key_takeaways should be 3-5 concise bullet points summarizing the most important findings.
- recommendations should be 3-5 actionable steps the team should take to improve data quality.
"""


def _build_user_prompt(findings: dict) -> str:
    """Format the profiler findings into a clear prompt for Claude."""
    parts = []
    parts.append(f"## Dataset: {findings['file_name']}")
    parts.append(f"- Rows: {findings['row_count']}")
    parts.append(f"- Columns: {findings['column_count']}")
    parts.append("")

    # Column overview
    parts.append("## Columns")
    for col in findings["columns"]:
        parts.append(
            f"- **{col['name']}** (dtype: {col['dtype']}, category: {col['category']}, "
            f"nulls: {col['null_count']} [{col['null_pct']}%], "
            f"unique: {col['unique_count']}, "
            f"samples: {col['sample_values'][:3]})"
        )
    parts.append("")

    # Missing values
    if findings["missing_values"]:
        parts.append("## Missing Values")
        for mv in findings["missing_values"]:
            parts.append(
                f"- **{mv['column']}** [{mv['category']}]: {mv['count']} missing "
                f"({mv['pct']}%), example rows: {mv['example_rows']}"
            )
        parts.append("")

    # Duplicates
    if findings["duplicates"]:
        d = findings["duplicates"]
        parts.append("## Duplicate Records")
        parts.append(
            f"- Total duplicate rows: {d['total_duplicate_rows']} "
            f"({d['unique_duplicate_groups']} unique duplicate groups)"
        )
        parts.append(f"- Example rows: {d['example_rows']}")
        parts.append("")

    # Outliers
    if findings["outliers"]:
        parts.append("## Outliers (IQR method, 3x threshold)")
        for o in findings["outliers"]:
            parts.append(
                f"- **{o['column']}** [{o['category']}]: {o['count']} outliers. "
                f"Median: {o['median']}, IQR bounds: [{o['iqr_lower']:.2f}, {o['iqr_upper']:.2f}]. "
                f"Example values: {o['example_values']} at rows {o['example_rows']}"
            )
        parts.append("")

    # Format inconsistencies
    if findings["format_inconsistencies"]:
        parts.append("## Format Inconsistencies")
        for fi in findings["format_inconsistencies"]:
            parts.append(f"- {fi['description']}")
        parts.append("")

    # Type mismatches
    if findings["type_mismatches"]:
        parts.append("## Type Mismatches (non-numeric in numeric columns)")
        for tm in findings["type_mismatches"]:
            parts.append(
                f"- **{tm['column']}** [{tm['category']}]: {tm['count']} non-numeric values. "
                f"Examples: {tm['example_values']} at rows {tm['example_rows']}"
            )
        parts.append("")

    # Stale dates
    if findings["stale_dates"]:
        parts.append("## Stale Dates (older than 18 months)")
        for sd in findings["stale_dates"]:
            parts.append(
                f"- **{sd['column']}** [{sd['category']}]: {sd['count']} stale records. "
                f"Examples: {sd['example_values']} at rows {sd['example_rows']} "
                f"(cutoff: {sd['cutoff']})"
            )
        parts.append("")

    # Negative values
    if findings["negative_values"]:
        parts.append("## Unexpected Negative Values")
        for nv in findings["negative_values"]:
            parts.append(
                f"- **{nv['column']}** [{nv['category']}]: {nv['count']} negative values. "
                f"Examples: {nv['example_values']} at rows {nv['example_rows']}"
            )
        parts.append("")

    # Out of range
    if findings["out_of_range"]:
        parts.append("## Out-of-Range Values")
        for oor in findings["out_of_range"]:
            parts.append(
                f"- **{oor['column']}** [{oor['category']}]: {oor['count']} values outside "
                f"{oor['expected_range']}. Examples: {oor['example_values']} at rows {oor['example_rows']}"
            )
        parts.append("")

    # Summary stats
    if findings["summary_stats"]:
        parts.append("## Summary Statistics (numeric columns)")
        for col_name, stats in findings["summary_stats"].items():
            parts.append(
                f"- **{col_name}**: mean={stats['mean']}, median={stats['median']}, "
                f"std={stats['std']}, min={stats['min']}, max={stats['max']}"
            )
        parts.append("")

    parts.append("---")
    parts.append("Analyze the above findings and return the JSON result.")

    return "\n".join(parts)


def _parse_llm_response(text: str, project_id: str, findings: dict, duration: float) -> dict:
    """Parse Claude's JSON response and wrap it in the full result envelope."""
    # Strip markdown code fences if present
    cleaned = text.strip()
    if cleaned.startswith("```"):
        first_newline = cleaned.index("\n")
        last_fence = cleaned.rfind("```")
        cleaned = cleaned[first_newline + 1:last_fence].strip()

    data = json.loads(cleaned)

    # Count totals
    total_issues = len(data.get("issues", []))
    critical_issues = sum(1 for i in data.get("issues", []) if i.get("severity") == "High")

    pass_rate = round(
        100.0 * (1 - total_issues / max(findings["row_count"], 1)), 1
    )
    pass_rate = max(0.0, min(100.0, pass_rate))

    return {
        "project_id": project_id,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": round(duration, 1),
        "overall_score": data["overall_score"],
        "overall_rating": data["overall_rating"],
        "total_records": findings["row_count"],
        "total_issues": total_issues,
        "critical_issues": critical_issues,
        "pass_rate": pass_rate,
        "summary": data.get("summary", ""),
        "headline": data.get("headline", ""),
        "key_takeaways": data.get("key_takeaways", []),
        "recommendations": data.get("recommendations", []),
        "anomaly_breakdown": data.get("anomaly_breakdown", []),
        "category_scores": data.get("category_scores", []),
        "issues": data.get("issues", []),
    }


def run_ai_analysis(project_id: str, file_preview: dict = None, files: list = None) -> dict:
    """
    Main entry point: profile data, call Claude, return structured results.
    Accepts either a single file_preview (backward compat) or a files list (multi-file).
    Raises if ANTHROPIC_API_KEY is not set.
    """
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        raise EnvironmentError("ANTHROPIC_API_KEY environment variable is not set.")

    # Step 1: Run statistical profiler
    logger.info("Running data profiler for project %s", project_id)
    start = time.time()

    if files and len(files) > 0:
        findings = profile_multiple_files(project_id, files)
    elif file_preview:
        findings = profile_data(project_id, file_preview)
    else:
        raise ValueError("No files or file_preview provided for analysis.")

    profile_duration = time.time() - start
    logger.info("Profiling completed in %.1fs — found %d columns, %d missing-value issues, %d outliers",
                profile_duration, len(findings["columns"]),
                len(findings["missing_values"]), len(findings["outliers"]))

    # Step 2: Build prompt and call Claude
    user_prompt = _build_user_prompt(findings)
    logger.info("Sending %d-char prompt to Claude (%s)", len(user_prompt), ANTHROPIC_MODEL)

    client = anthropic.Anthropic(api_key=api_key)
    llm_start = time.time()
    response = client.messages.create(
        model=ANTHROPIC_MODEL,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )
    llm_duration = time.time() - llm_start
    total_duration = time.time() - start

    llm_text = response.content[0].text
    logger.info("Claude responded in %.1fs (%d chars)", llm_duration, len(llm_text))

    # Step 3: Parse response
    result = _parse_llm_response(llm_text, project_id, findings, total_duration)
    logger.info("Analysis complete: score=%d, issues=%d", result["overall_score"], result["total_issues"])

    return result
