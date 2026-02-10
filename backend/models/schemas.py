from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime


class ProjectCreate(BaseModel):
    name: str


class ProjectUpdate(BaseModel):
    name: Optional[str] = None


class ColumnInfo(BaseModel):
    name: str
    dtype: str
    sample_values: List[Any]


class FilePreview(BaseModel):
    file_name: str
    file_size_bytes: int
    row_count: int
    column_count: int
    columns: List[ColumnInfo]
    preview_rows: List[dict]


class Project(BaseModel):
    id: str
    name: str
    created_at: datetime
    status: str  # "created" | "uploaded" | "analyzing" | "complete" | "critical"
    file_name: Optional[str] = None
    file_preview: Optional[FilePreview] = None
    analysis_result: Optional[dict] = None


class AnomalyItem(BaseModel):
    type: str
    count: int
    percentage: float
    severity: str


class CategoryScore(BaseModel):
    category: str
    score: int
    rating: str
    record_count: int
    issue_count: int
    top_issue: str
    trend: str


class Issue(BaseModel):
    id: str
    severity: str
    category: str
    anomaly_type: str
    column_name: str
    row_range: str
    description: str
    recommendation: str


class AnalysisResult(BaseModel):
    project_id: str
    analyzed_at: datetime
    duration_seconds: float
    overall_score: int
    overall_rating: str
    total_records: int
    total_issues: int
    critical_issues: int
    pass_rate: float
    anomaly_breakdown: List[AnomalyItem]
    category_scores: List[CategoryScore]
    issues: List[Issue]
