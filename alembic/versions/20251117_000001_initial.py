"""Initial schema"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20251117_000001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    dataset_source = postgresql.ENUM("internal", "external", "synthetic", name="dataset_source")
    dataset_source.create(op.get_bind(), checkfirst=True)

    file_status = postgresql.ENUM("registered", "ingesting", "ready", "failed", name="dataset_file_status")
    file_status.create(op.get_bind(), checkfirst=True)

    analysis_type = postgresql.ENUM("descriptive", "quality", "correlation", "timeseries", "distribution", name="analysis_type")
    analysis_type.create(op.get_bind(), checkfirst=True)

    job_status = postgresql.ENUM("queued", "running", "succeeded", "failed", name="job_status")
    job_status.create(op.get_bind(), checkfirst=True)

    experiment_status = postgresql.ENUM("draft", "running", "completed", "failed", "cancelled", name="experiment_status")
    experiment_status.create(op.get_bind(), checkfirst=True)

    feature_operation = postgresql.ENUM("impute", "encode", "scale", "normalize", name="feature_operation")
    feature_operation.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "datasets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False, server_default=""),
        sa.Column("schema", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("row_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("source", sa.Enum(name="dataset_source", create_type=False), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )

    op.create_table(
        "dataset_files",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("datasets.id", ondelete="CASCADE")),
        sa.Column("path", sa.String(length=1024), nullable=False),
        sa.Column("checksum", sa.String(length=128), nullable=False),
        sa.Column("file_type", sa.String(length=64), nullable=False, server_default="csv"),
        sa.Column("status", sa.Enum(name="dataset_file_status", create_type=False), nullable=False),
        sa.Column("ingested_at", sa.TIMESTAMP(timezone=True)),
        sa.UniqueConstraint("dataset_id", "path", name="uq_datasetfile_path"),
    )

    op.create_table(
        "analysis_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("datasets.id")),
        sa.Column("type", sa.Enum(name="analysis_type", create_type=False)),
        sa.Column("status", sa.Enum(name="job_status", create_type=False), nullable=False, server_default=sa.text("'queued'::job_status")),
        sa.Column("params", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("progress_pct", sa.Float(), server_default="0"),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("finished_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("error_message", sa.Text()),
    )
    op.create_index("ix_analysis_status", "analysis_jobs", ["status"])

    op.create_table(
        "analysis_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("analysis_jobs.id", ondelete="CASCADE")),
        sa.Column("summary", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("metrics", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("visualizations", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "experiments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("datasets.id")),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("algorithm", sa.String(length=255), nullable=False),
        sa.Column("hyperparameters", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("status", sa.Enum(name="experiment_status", create_type=False), nullable=False),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True)),
        sa.Index("ix_experiments_dataset_id", "dataset_id"),
    )

    op.create_table(
        "experiment_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("experiment_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("experiments.id", ondelete="CASCADE")),
        sa.Column("fold", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("metrics", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("artifacts", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("duration_ms", sa.Integer(), nullable=False, server_default="0"),
    )

    op.create_table(
        "feature_operations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("dataset_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("datasets.id")),
        sa.Column("operation", sa.Enum(name="feature_operation", create_type=False)),
        sa.Column("status", sa.Enum(name="job_status", create_type=False)),
        sa.Column("config", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("output_location", sa.String(length=512)),
    )

    op.create_table(
        "feature_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("operation_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("feature_operations.id", ondelete="CASCADE")),
        sa.Column("preview", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("metrics", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
    )

    op.create_table(
        "analytics_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("inputs", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("status", sa.Enum(name="job_status", create_type=False), nullable=False),
        sa.Column("result", postgresql.JSONB()),
    )

    op.create_table(
        "cached_metrics",
        sa.Column("key", sa.String(length=255), primary_key=True),
        sa.Column("payload", postgresql.JSONB(), server_default=sa.text("'{}'::jsonb")),
        sa.Column("expires_at", sa.TIMESTAMP(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("cached_metrics")
    op.drop_table("analytics_jobs")
    op.drop_table("feature_results")
    op.drop_table("feature_operations")
    op.drop_table("experiment_runs")
    op.drop_table("experiments")
    op.drop_table("analysis_results")
    op.drop_table("analysis_jobs")
    op.drop_table("dataset_files")
    op.drop_table("datasets")

    for enum in [
        "feature_operation",
        "experiment_status",
        "job_status",
        "analysis_type",
        "dataset_file_status",
        "dataset_source",
    ]:
        postgresql.ENUM(name=enum).drop(op.get_bind(), checkfirst=True)

