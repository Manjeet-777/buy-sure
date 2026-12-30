"""Extend products, product_listings, price_snapshots, and customer_reviews for seed_v2 integration."""

from __future__ import annotations

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0004_seed_v2_columns"
down_revision: Union[str, Sequence[str], None] = "0003_curated_catalog_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONVariant = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def upgrade() -> None:
    with op.batch_alter_table("products") as batch_op:
        batch_op.alter_column("id", type_=sa.String(length=64), existing_nullable=False)
        batch_op.add_column(sa.Column("model", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("variant", JSONVariant, nullable=True))
        batch_op.add_column(sa.Column("description", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("description_type", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("specifications", JSONVariant, nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("editorial", JSONVariant, nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("image_info", JSONVariant, nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("source_urls", JSONVariant, nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("source_records", JSONVariant, nullable=False, server_default="[]"))
        batch_op.add_column(sa.Column("metadata_json", JSONVariant, nullable=False, server_default="{}"))
        batch_op.add_column(sa.Column("is_seed_data", sa.Boolean(), nullable=False, server_default=sa.false()))

    with op.batch_alter_table("product_listings") as batch_op:
        batch_op.alter_column("id", type_=sa.String(length=64), existing_nullable=False)
        batch_op.alter_column("product_id", type_=sa.String(length=64), existing_nullable=True)
        batch_op.alter_column("canonical_url", type_=sa.Text(), nullable=True)
        batch_op.add_column(sa.Column("discount_percent", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("rating", sa.Numeric(precision=3, scale=2), nullable=True))
        batch_op.add_column(sa.Column("rating_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("written_review_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("availability_status", sa.String(length=48), nullable=True))
        batch_op.add_column(sa.Column("seller_name", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("listing_kind", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("data_status", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("search_url", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("is_seed_data", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True))

    with op.batch_alter_table("price_snapshots") as batch_op:
        batch_op.alter_column("id", type_=sa.String(length=64), existing_nullable=False)
        batch_op.alter_column("listing_id", type_=sa.String(length=64), existing_nullable=False)
        batch_op.add_column(sa.Column("product_id", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("history_type", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("display_label", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("warning", sa.Text(), nullable=True))
    op.create_index("ix_price_snapshots_product_id", "price_snapshots", ["product_id"], unique=False)

    with op.batch_alter_table("customer_reviews") as batch_op:
        batch_op.alter_column("id", type_=sa.String(length=64), existing_nullable=False)
        batch_op.alter_column("listing_id", type_=sa.String(length=64), existing_nullable=True)
        batch_op.add_column(sa.Column("product_id", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("review_title", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("review_date_label", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("sentiment", sa.String(length=32), nullable=True))
        batch_op.add_column(sa.Column("is_synthetic", sa.Boolean(), nullable=False, server_default=sa.false()))
        batch_op.add_column(sa.Column("review_record_type", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("display_label", sa.String(length=120), nullable=True))
        batch_op.add_column(sa.Column("quoted_verbatim", sa.Boolean(), nullable=True))
        batch_op.add_column(sa.Column("source_url", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("topic_tags", JSONVariant, nullable=False, server_default="[]"))
    op.create_index("ix_customer_reviews_product_id", "customer_reviews", ["product_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_customer_reviews_product_id", table_name="customer_reviews")
    with op.batch_alter_table("customer_reviews") as batch_op:
        batch_op.drop_column("topic_tags")
        batch_op.drop_column("source_url")
        batch_op.drop_column("quoted_verbatim")
        batch_op.drop_column("display_label")
        batch_op.drop_column("review_record_type")
        batch_op.drop_column("is_synthetic")
        batch_op.drop_column("sentiment")
        batch_op.drop_column("review_date_label")
        batch_op.drop_column("review_title")
        batch_op.drop_column("product_id")

    op.drop_index("ix_price_snapshots_product_id", table_name="price_snapshots")
    with op.batch_alter_table("price_snapshots") as batch_op:
        batch_op.drop_column("warning")
        batch_op.drop_column("display_label")
        batch_op.drop_column("history_type")
        batch_op.drop_column("is_synthetic")
        batch_op.drop_column("product_id")

    with op.batch_alter_table("product_listings") as batch_op:
        batch_op.drop_column("checked_at")
        batch_op.drop_column("is_seed_data")
        batch_op.drop_column("search_url")
        batch_op.drop_column("data_status")
        batch_op.drop_column("listing_kind")
        batch_op.drop_column("seller_name")
        batch_op.drop_column("availability_status")
        batch_op.drop_column("written_review_count")
        batch_op.drop_column("rating_count")
        batch_op.drop_column("rating")
        batch_op.drop_column("discount_percent")

    with op.batch_alter_table("products") as batch_op:
        batch_op.drop_column("is_seed_data")
        batch_op.drop_column("metadata_json")
        batch_op.drop_column("source_records")
        batch_op.drop_column("source_urls")
        batch_op.drop_column("image_info")
        batch_op.drop_column("editorial")
        batch_op.drop_column("specifications")
        batch_op.drop_column("description_type")
        batch_op.drop_column("description")
        batch_op.drop_column("variant")
        batch_op.drop_column("model")
