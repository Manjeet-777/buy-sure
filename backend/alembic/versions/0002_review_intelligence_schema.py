"""Add review intelligence tables (customer_reviews, review_analysis_runs, aspect_findings, themes)."""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0002_review_intelligence_schema"
down_revision: Union[str, Sequence[str], None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONVariant = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "customer_reviews",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("listing_id", sa.String(length=36), nullable=True),
        sa.Column("marketplace_code", sa.String(length=48), nullable=True),
        sa.Column("external_product_id", sa.String(length=128), nullable=True),
        sa.Column("review_hash", sa.String(length=64), nullable=False),
        sa.Column("original_text", sa.Text(), nullable=False),
        sa.Column("language", sa.String(length=16), nullable=False),
        sa.Column("rating", sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column("review_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_purchase", sa.Boolean(), nullable=True),
        sa.Column("reviewer_label", sa.Text(), nullable=True),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("source_label", sa.String(length=120), nullable=False),
        sa.Column("provenance_notes", sa.Text(), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["listing_id"], ["product_listings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["marketplace_code"], ["marketplaces.code"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_customer_reviews_listing_id", "customer_reviews", ["listing_id"], unique=False)
    op.create_index("ix_customer_reviews_marketplace_code", "customer_reviews", ["marketplace_code"], unique=False)
    op.create_index("ix_customer_reviews_external_product_id", "customer_reviews", ["external_product_id"], unique=False)
    op.create_index("ix_customer_reviews_review_hash", "customer_reviews", ["review_hash"], unique=False)
    op.create_index("ix_customer_reviews_listing_hash", "customer_reviews", ["listing_id", "review_hash"], unique=False)
    op.create_index("ix_customer_reviews_ingested_at", "customer_reviews", ["ingested_at"], unique=False)

    op.create_table(
        "review_analysis_runs",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("listing_id", sa.String(length=36), nullable=True),
        sa.Column("marketplace_code", sa.String(length=48), nullable=True),
        sa.Column("external_product_id", sa.String(length=128), nullable=True),
        sa.Column("analysis_version", sa.String(length=32), nullable=False),
        sa.Column("model_name", sa.String(length=80), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("review_count", sa.Integer(), nullable=False),
        sa.Column("positive_count", sa.Integer(), nullable=False),
        sa.Column("neutral_count", sa.Integer(), nullable=False),
        sa.Column("negative_count", sa.Integer(), nullable=False),
        sa.Column("mixed_count", sa.Integer(), nullable=False),
        sa.Column("average_rating", sa.Numeric(precision=3, scale=2), nullable=True),
        sa.Column("rating_consistency", sa.String(length=32), nullable=True),
        sa.Column("overall_sentiment_score", sa.Float(), nullable=True),
        sa.Column("evidence_confidence", sa.Float(), nullable=True),
        sa.Column("confidence_calibrated", sa.Boolean(), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("limitations", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["listing_id"], ["product_listings.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["marketplace_code"], ["marketplaces.code"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_analysis_runs_listing_id", "review_analysis_runs", ["listing_id"], unique=False)
    op.create_index("ix_review_analysis_runs_created_at", "review_analysis_runs", ["created_at"], unique=False)

    op.create_table(
        "review_aspect_findings",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("analysis_run_id", sa.String(length=36), nullable=False),
        sa.Column("aspect_name", sa.String(length=80), nullable=False),
        sa.Column("sentiment", sa.String(length=24), nullable=False),
        sa.Column("mention_count", sa.Integer(), nullable=False),
        sa.Column("positive_mentions", sa.Integer(), nullable=False),
        sa.Column("negative_mentions", sa.Integer(), nullable=False),
        sa.Column("neutral_mentions", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=True),
        sa.Column("supporting_review_ids", JSONVariant, nullable=False),
        sa.Column("evidence_quotes", JSONVariant, nullable=False),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["review_analysis_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_aspect_findings_analysis_run_id", "review_aspect_findings", ["analysis_run_id"], unique=False)

    op.create_table(
        "review_themes",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("analysis_run_id", sa.String(length=36), nullable=False),
        sa.Column("theme_type", sa.String(length=32), nullable=False),
        sa.Column("label", sa.Text(), nullable=False),
        sa.Column("mention_count", sa.Integer(), nullable=False),
        sa.Column("supporting_review_ids", JSONVariant, nullable=False),
        sa.Column("evidence_quotes", JSONVariant, nullable=False),
        sa.ForeignKeyConstraint(["analysis_run_id"], ["review_analysis_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_review_themes_analysis_run_id", "review_themes", ["analysis_run_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_review_themes_analysis_run_id", table_name="review_themes")
    op.drop_table("review_themes")

    op.drop_index("ix_review_aspect_findings_analysis_run_id", table_name="review_aspect_findings")
    op.drop_table("review_aspect_findings")

    op.drop_index("ix_review_analysis_runs_created_at", table_name="review_analysis_runs")
    op.drop_index("ix_review_analysis_runs_listing_id", table_name="review_analysis_runs")
    op.drop_table("review_analysis_runs")

    op.drop_index("ix_customer_reviews_ingested_at", table_name="customer_reviews")
    op.drop_index("ix_customer_reviews_listing_hash", table_name="customer_reviews")
    op.drop_index("ix_customer_reviews_review_hash", table_name="customer_reviews")
    op.drop_index("ix_customer_reviews_external_product_id", table_name="customer_reviews")
    op.drop_index("ix_customer_reviews_marketplace_code", table_name="customer_reviews")
    op.drop_index("ix_customer_reviews_listing_id", table_name="customer_reviews")
    op.drop_table("customer_reviews")
