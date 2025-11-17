from __future__ import annotations

import uuid
from datetime import datetime
from enum import Enum

from sqlalchemy import CheckConstraint, Enum as PgEnum, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, TIMESTAMP, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base_class import Base


class DatasetSource(str, Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"
    SYNTHETIC = "synthetic"


class FileStatus(str, Enum):
    REGISTERED = "registered"
    INGESTING = "ingesting"
    READY = "ready"
    FAILED = "failed"


class AnalysisType(str, Enum):
    DESCRIPTIVE = "descriptive"
    QUALITY = "quality"
    CORRELATION = "correlation"
    TIMESERIES = "timeseries"
    DISTRIBUTION = "distribution"


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class ExperimentStatus(str, Enum):
    DRAFT = "draft"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class FeatureOperationType(str, Enum):
    IMPUTE = "impute"
    ENCODE = "encode"
    SCALE = "scale"
    NORMALIZE = "normalize"


class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    schema: Mapped[dict] = mapped_column(JSONB, default=dict)
    row_count: Mapped[int] = mapped_column(Integer, default=0)
    source: Mapped[DatasetSource] = mapped_column(
        PgEnum(DatasetSource, name="dataset_source"), default=DatasetSource.INTERNAL
    )
    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True),
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )
    is_deleted: Mapped[bool] = mapped_column(default=False)

    files: Mapped[list["DatasetFile"]] = relationship(
        "DatasetFile", back_populates="dataset", cascade="all, delete-orphan"
    )
    analysis_jobs: Mapped[list["AnalysisJob"]] = relationship(
        "AnalysisJob", back_populates="dataset"
    )
    experiments: Mapped[list["Experiment"]] = relationship(
        "Experiment", back_populates="dataset"
    )
    feature_operations: Mapped[list["FeatureOperation"]] = relationship(
        "FeatureOperation", back_populates="dataset"
    )


class DatasetFile(Base):
    __tablename__ = "dataset_files"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    path: Mapped[str] = mapped_column(String(1024), nullable=False)
    checksum: Mapped[str] = mapped_column(String(128), nullable=False)
    file_type: Mapped[str] = mapped_column(String(64), default="csv")
    status: Mapped[FileStatus] = mapped_column(
        PgEnum(FileStatus, name="dataset_file_status"), default=FileStatus.REGISTERED
    )
    ingested_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True), nullable=True)

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="files")

    __table_args__ = (UniqueConstraint("dataset_id", "path", name="uq_datasetfile_path"),)


class AnalysisJob(Base):
    __tablename__ = "analysis_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)
    dataset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False)
    type: Mapped[AnalysisType] = mapped_column(PgEnum(AnalysisType, name="analysis_type"))
    status: Mapped[JobStatus] = mapped_column(PgEnum(JobStatus, name="job_status"), default=JobStatus.QUEUED, index=True)
    params: Mapped[dict] = mapped_column(JSONB, default=dict)
    progress_pct: Mapped[float] = mapped_column(default=0.0)
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text)

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="analysis_jobs")
    results: Mapped[list["AnalysisResult"]] = relationship(
        "AnalysisResult", back_populates="job", cascade="all, delete-orphan"
    )


class AnalysisResult(Base):
    __tablename__ = "analysis_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("analysis_jobs.id", ondelete="CASCADE"), nullable=False)
    summary: Mapped[dict] = mapped_column(JSONB, default=dict)
    metrics: Mapped[dict] = mapped_column(JSONB, default=dict)
    visualizations: Mapped[dict] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True), default=datetime.utcnow)

    job: Mapped[AnalysisJob] = relationship("AnalysisJob", back_populates="results")


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(255), nullable=False)
    hyperparameters: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[ExperimentStatus] = mapped_column(PgEnum(ExperimentStatus, name="experiment_status"), default=ExperimentStatus.DRAFT)
    started_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(TIMESTAMP(timezone=True))

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="experiments")
    runs: Mapped[list["ExperimentRun"]] = relationship(
        "ExperimentRun", back_populates="experiment", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("ix_experiments_dataset_id", "dataset_id"),)


class ExperimentRun(Base):
    __tablename__ = "experiment_runs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    experiment_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False)
    fold: Mapped[int] = mapped_column(Integer, default=0)
    metrics: Mapped[dict] = mapped_column(JSONB, default=dict)
    artifacts: Mapped[dict] = mapped_column(JSONB, default=dict)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)

    experiment: Mapped[Experiment] = relationship("Experiment", back_populates="runs")


class FeatureOperation(Base):
    __tablename__ = "feature_operations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False)
    operation: Mapped[FeatureOperationType] = mapped_column(PgEnum(FeatureOperationType, name="feature_operation"))
    status: Mapped[JobStatus] = mapped_column(PgEnum(JobStatus, name="feature_job_status"), default=JobStatus.QUEUED)
    config: Mapped[dict] = mapped_column(JSONB, default=dict)
    output_location: Mapped[str | None] = mapped_column(String(512))

    dataset: Mapped[Dataset] = relationship("Dataset", back_populates="feature_operations")
    results: Mapped[list["FeatureResult"]] = relationship(
        "FeatureResult", back_populates="operation", cascade="all, delete-orphan"
    )


class FeatureResult(Base):
    __tablename__ = "feature_results"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    operation_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("feature_operations.id", ondelete="CASCADE"), nullable=False)
    preview: Mapped[dict] = mapped_column(JSONB, default=dict)
    metrics: Mapped[dict] = mapped_column(JSONB, default=dict)

    operation: Mapped[FeatureOperation] = relationship("FeatureOperation", back_populates="results")


class AnalyticsJob(Base):
    __tablename__ = "analytics_jobs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    inputs: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[JobStatus] = mapped_column(PgEnum(JobStatus, name="analytics_job_status"), default=JobStatus.QUEUED, index=True)
    result: Mapped[dict | None] = mapped_column(JSONB, nullable=True)


class CachedMetric(Base):
    __tablename__ = "cached_metrics"

    key: Mapped[str] = mapped_column(String(255), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB, default=dict)
    expires_at: Mapped[datetime] = mapped_column(TIMESTAMP(timezone=True))

    __table_args__ = (
        CheckConstraint("expires_at IS NOT NULL", name="ck_cached_metrics_expires"),
    )

