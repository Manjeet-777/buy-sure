"""Add youtube_video_caches table for short-lived YouTube discovery caching.

Revision ID: 0005_youtube_video_cache
Revises: 0004_seed_v2_columns
Create Date: 2026-12-30
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0005_youtube_video_cache"
down_revision = "0004_seed_v2_columns"
branch_labels = None
depends_on = None


def _json_type() -> sa.JSON:
    return sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "youtube_video_caches",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("product_id", sa.String(length=64), nullable=False),
        sa.Column("search_version", sa.String(length=32), nullable=False),
        sa.Column("payload_json", _json_type(), nullable=False),
        sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", "search_version", name="uq_youtube_cache_product_version"),
    )
    op.create_index("ix_youtube_video_caches_product_id", "youtube_video_caches", ["product_id"], unique=False)
    op.create_index("ix_youtube_video_caches_expires_at", "youtube_video_caches", ["expires_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_youtube_video_caches_expires_at", table_name="youtube_video_caches")
    op.drop_index("ix_youtube_video_caches_product_id", table_name="youtube_video_caches")
    op.drop_table("youtube_video_caches")
