import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, DateTime, Float, ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from database import Base


class Project(Base):
    __tablename__ = "projects"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String, nullable=False)
    user_id = Column(String, ForeignKey("data.users.id"), nullable=False)
    status = Column(String, nullable=False, default="created")

    # Uploaded files — list of {file_id, file_name, s3_key, file_preview}
    files = Column(JSONB, nullable=False, default=list)
    file_name = Column(String, nullable=True)
    file_preview = Column(JSONB, nullable=True)

    # Analysis results — individual queryable columns
    headline = Column(String(255), nullable=True)
    summary = Column(Text, nullable=True)
    key_takeaways = Column(JSONB, nullable=True)
    recommendations = Column(JSONB, nullable=True)
    anomaly_type_data_table = Column(JSONB, nullable=True)
    data_category_quality = Column(JSONB, nullable=True)

    # Full analysis result (includes issues, scores, etc. for the API response)
    analysis_result = Column(JSONB, nullable=True)

    # Analysis performance metrics
    analysis_duration_seconds = Column(Float, nullable=True)
    analysis_seconds_per_mb = Column(Float, nullable=True)

    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "user_id": self.user_id,
            "status": self.status,
            "files": self.files or [],
            "file_name": self.file_name,
            "file_preview": self.file_preview,
            "headline": self.headline,
            "summary": self.summary,
            "key_takeaways": self.key_takeaways,
            "recommendations": self.recommendations,
            "anomaly_type_data_table": self.anomaly_type_data_table,
            "data_category_quality": self.data_category_quality,
            "analysis_result": self.analysis_result,
            "analysis_duration_seconds": self.analysis_duration_seconds,
            "analysis_seconds_per_mb": self.analysis_seconds_per_mb,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
