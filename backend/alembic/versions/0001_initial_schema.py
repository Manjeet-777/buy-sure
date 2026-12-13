"""Initial BuySure schema with non-destructive upgrade support for pre-Alembic DBs."""

from __future__ import annotations

from typing import Sequence, Union

from alembic import context, op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

JSONVariant = sa.JSON().with_variant(postgresql.JSONB(), "postgresql")


def _ensure_index(inspector: sa.Inspector, table_name: str, index_name: str, columns: list[str]) -> None:
    existing = {idx["name"] for idx in inspector.get_indexes(table_name)}
    if index_name not in existing:
        op.create_index(index_name, table_name, columns, unique=False)


def upgrade() -> None:
    if context.is_offline_mode():
        inspector = None
        existing_tables: set[str] = set()
    else:
        bind = op.get_bind()
        inspector = sa.inspect(bind)
        existing_tables = set(inspector.get_table_names())

    if "marketplaces" not in existing_tables:
        op.create_table(
            "marketplaces",
            sa.Column("code", sa.String(length=48), nullable=False),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("country_code", sa.String(length=8), nullable=False),
            sa.Column("currency", sa.String(length=8), nullable=False),
            sa.Column("connector_status", sa.String(length=32), nullable=False),
            sa.Column("allowed_domains", JSONVariant, nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("code"),
        )

    if "products" not in existing_tables:
        op.create_table(
            "products",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("canonical_title", sa.Text(), nullable=True),
            sa.Column("brand", sa.Text(), nullable=True),
            sa.Column("category_path", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.PrimaryKeyConstraint("id"),
        )
    else:
        with op.batch_alter_table("products") as batch_op:
            batch_op.alter_column("canonical_title", type_=sa.Text(), existing_nullable=True)
            batch_op.alter_column("brand", type_=sa.Text(), existing_nullable=True)
            batch_op.alter_column("category_path", type_=sa.Text(), existing_nullable=True)

    if "product_listings" not in existing_tables:
        op.create_table(
            "product_listings",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("product_id", sa.String(length=36), nullable=True),
            sa.Column("marketplace_code", sa.String(length=48), nullable=False),
            sa.Column("external_product_id", sa.String(length=128), nullable=False),
            sa.Column("canonical_url", sa.Text(), nullable=False),
            sa.Column("title", sa.Text(), nullable=True),
            sa.Column("brand", sa.Text(), nullable=True),
            sa.Column("description", sa.Text(), nullable=True),
            sa.Column("image_url", sa.Text(), nullable=True),
            sa.Column("currency", sa.String(length=8), nullable=False),
            sa.Column("current_price", sa.Numeric(precision=16, scale=2), nullable=True),
            sa.Column("mrp", sa.Numeric(precision=16, scale=2), nullable=True),
            sa.Column("in_stock", sa.Boolean(), nullable=True),
            sa.Column("data_source", sa.String(length=32), nullable=False),
            sa.Column("connector_status", sa.String(length=32), nullable=False),
            sa.Column("raw_metadata", JSONVariant, nullable=False),
            sa.Column("retrieved_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["marketplace_code"], ["marketplaces.code"], ondelete="RESTRICT"),
            sa.ForeignKeyConstraint(["product_id"], ["products.id"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
            sa.UniqueConstraint("marketplace_code", "external_product_id", name="uq_marketplace_external_product"),
        )
        op.create_index("ix_product_listings_product_id", "product_listings", ["product_id"], unique=False)
        op.create_index("ix_product_listings_external_product_id", "product_listings", ["external_product_id"], unique=False)
    else:
        with op.batch_alter_table("product_listings") as batch_op:
            batch_op.alter_column("canonical_url", type_=sa.Text(), existing_nullable=False)
            batch_op.alter_column("title", type_=sa.Text(), existing_nullable=True)
            batch_op.alter_column("brand", type_=sa.Text(), existing_nullable=True)
            batch_op.alter_column("image_url", type_=sa.Text(), existing_nullable=True)
            batch_op.alter_column("current_price", type_=sa.Numeric(precision=16, scale=2), existing_nullable=True)
            batch_op.alter_column("mrp", type_=sa.Numeric(precision=16, scale=2), existing_nullable=True)
        _ensure_index(inspector, "product_listings", "ix_product_listings_product_id", ["product_id"])
        _ensure_index(inspector, "product_listings", "ix_product_listings_external_product_id", ["external_product_id"])

    if "price_snapshots" not in existing_tables:
        op.create_table(
            "price_snapshots",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("listing_id", sa.String(length=36), nullable=False),
            sa.Column("currency", sa.String(length=8), nullable=False),
            sa.Column("selling_price", sa.Numeric(precision=16, scale=2), nullable=True),
            sa.Column("special_price", sa.Numeric(precision=16, scale=2), nullable=True),
            sa.Column("mrp", sa.Numeric(precision=16, scale=2), nullable=True),
            sa.Column("in_stock", sa.Boolean(), nullable=True),
            sa.Column("data_source", sa.String(length=32), nullable=False),
            sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["listing_id"], ["product_listings.id"], ondelete="CASCADE"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_price_snapshots_listing_observed", "price_snapshots", ["listing_id", "observed_at"], unique=False)
        op.create_index("ix_price_snapshots_observed_at", "price_snapshots", ["observed_at"], unique=False)
    else:
        with op.batch_alter_table("price_snapshots") as batch_op:
            batch_op.alter_column("selling_price", type_=sa.Numeric(precision=16, scale=2), existing_nullable=True)
            batch_op.alter_column("special_price", type_=sa.Numeric(precision=16, scale=2), existing_nullable=True)
            batch_op.alter_column("mrp", type_=sa.Numeric(precision=16, scale=2), existing_nullable=True)
        _ensure_index(inspector, "price_snapshots", "ix_price_snapshots_listing_observed", ["listing_id", "observed_at"])
        _ensure_index(inspector, "price_snapshots", "ix_price_snapshots_observed_at", ["observed_at"])

    if "resolution_logs" not in existing_tables:
        op.create_table(
            "resolution_logs",
            sa.Column("id", sa.String(length=36), nullable=False),
            sa.Column("submitted_url", sa.Text(), nullable=False),
            sa.Column("marketplace_code", sa.String(length=48), nullable=True),
            sa.Column("external_product_id", sa.String(length=128), nullable=True),
            sa.Column("connector_status", sa.String(length=32), nullable=False),
            sa.Column("data_source", sa.String(length=32), nullable=False),
            sa.Column("message", sa.Text(), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.ForeignKeyConstraint(["marketplace_code"], ["marketplaces.code"], ondelete="SET NULL"),
            sa.PrimaryKeyConstraint("id"),
        )
        op.create_index("ix_resolution_logs_marketplace_code", "resolution_logs", ["marketplace_code"], unique=False)
        op.create_index("ix_resolution_logs_created_at", "resolution_logs", ["created_at"], unique=False)
    else:
        with op.batch_alter_table("resolution_logs") as batch_op:
            batch_op.alter_column("submitted_url", type_=sa.Text(), existing_nullable=False)
            batch_op.alter_column("message", type_=sa.Text(), existing_nullable=False)
        _ensure_index(inspector, "resolution_logs", "ix_resolution_logs_marketplace_code", ["marketplace_code"])
        _ensure_index(inspector, "resolution_logs", "ix_resolution_logs_created_at", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_resolution_logs_created_at", table_name="resolution_logs")
    op.drop_index("ix_resolution_logs_marketplace_code", table_name="resolution_logs")
    op.drop_table("resolution_logs")

    op.drop_index("ix_price_snapshots_observed_at", table_name="price_snapshots")
    op.drop_index("ix_price_snapshots_listing_observed", table_name="price_snapshots")
    op.drop_table("price_snapshots")

    op.drop_index("ix_product_listings_external_product_id", table_name="product_listings")
    op.drop_index("ix_product_listings_product_id", table_name="product_listings")
    op.drop_table("product_listings")

    op.drop_table("products")
    op.drop_table("marketplaces")
