"""Add curated_products and curated_video_references tables."""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_curated_catalog_schema"
down_revision: Union[str, Sequence[str], None] = "0002_review_intelligence_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONVariant = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    op.create_table(
        "curated_products",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("brand", sa.String(length=120), nullable=False),
        sa.Column("model", sa.String(length=160), nullable=False),
        sa.Column("variant", sa.String(length=160), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("subcategory", sa.String(length=80), nullable=False),
        sa.Column("manufacturer_url", sa.Text(), nullable=False),
        sa.Column("flipkart_pid", sa.String(length=64), nullable=True),
        sa.Column("flipkart_url", sa.Text(), nullable=True),
        sa.Column("amazon_asin", sa.String(length=32), nullable=True),
        sa.Column("amazon_url", sa.Text(), nullable=True),
        sa.Column("specifications", JSONVariant, nullable=False),
        sa.Column("source_urls", JSONVariant, nullable=False),
        sa.Column("image_references", JSONVariant, nullable=False),
        sa.Column("alternative_product_ids", JSONVariant, nullable=False),
        sa.Column("provenance_label", sa.String(length=48), nullable=False),
        sa.Column("verification_status", sa.String(length=48), nullable=False),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("flipkart_pid"),
        sa.UniqueConstraint("amazon_asin"),
    )
    op.create_index("ix_curated_products_brand", "curated_products", ["brand"], unique=False)
    op.create_index("ix_curated_products_category", "curated_products", ["category"], unique=False)
    op.create_index("ix_curated_products_flipkart_pid", "curated_products", ["flipkart_pid"], unique=True)
    op.create_index("ix_curated_products_amazon_asin", "curated_products", ["amazon_asin"], unique=True)

    op.create_table(
        "curated_video_references",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("curated_product_id", sa.String(length=64), nullable=False),
        sa.Column("video_id", sa.String(length=32), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("channel", sa.String(length=160), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("video_category", sa.String(length=48), nullable=False),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["curated_product_id"], ["curated_products.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_curated_video_references_curated_product_id",
        "curated_video_references",
        ["curated_product_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_curated_video_references_curated_product_id", table_name="curated_video_references")
    op.drop_table("curated_video_references")

    op.drop_index("ix_curated_products_amazon_asin", table_name="curated_products")
    op.drop_index("ix_curated_products_flipkart_pid", table_name="curated_products")
    op.drop_index("ix_curated_products_category", table_name="curated_products")
    op.drop_index("ix_curated_products_brand", table_name="curated_products")
    op.drop_table("curated_products")
