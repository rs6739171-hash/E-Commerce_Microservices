"""Add customer table, unique emails, unified order links, and pending refund uniqueness

Revision ID: c7a1d2e3f4b5
Revises: 586081e05a02
Create Date: 2026-12-29 14:45:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel.sql.sqltypes
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "c7a1d2e3f4b5"
down_revision: Union[str, Sequence[str], None] = "586081e05a02"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema safely for existing production and dev databases."""
    # 1. Create customer table
    op.create_table(
        "customer",
        sa.Column("name", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("email", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column("password_hash", sqlmodel.sql.sqltypes.AutoString(), nullable=False),
        sa.Column(
            "email_verified",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column("id", postgresql.UUID(), nullable=False),
        sa.Column("address", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
        sa.Column("zip_code", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_customer_email", "customer", ["email"], unique=True)

    # 2. Deduplicate unreferenced duplicate seller rows (keep newest row per email)
    op.execute(
        """
        DELETE FROM seller s
        WHERE s.id NOT IN (
            SELECT id FROM (
                SELECT DISTINCT ON (lower(email)) id
                FROM seller
                ORDER BY lower(email), created_at DESC
            ) keep
        )
        AND NOT EXISTS (
            SELECT 1 FROM products p WHERE p.seller_id = s.id
        )
        """
    )

    # 3. Enforce unique emails on seller and delivery_partner
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_seller_email ON seller (email)"
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_delivery_partner_email ON delivery_partner (email)"
    )

    # 4. Unify orders with customer, product, and delivery_partner (nullable for legacy rows)
    op.add_column("orders", sa.Column("customer_id", postgresql.UUID(), nullable=True))
    op.add_column("orders", sa.Column("product_id", postgresql.UUID(), nullable=True))
    op.add_column(
        "orders", sa.Column("delivery_partner_id", postgresql.UUID(), nullable=True)
    )
    op.add_column(
        "orders",
        sa.Column("quantity", sa.Integer(), nullable=False, server_default=sa.text("1")),
    )
    op.add_column(
        "orders",
        sa.Column("shipping_address", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    )
    op.add_column("orders", sa.Column("destination_zip", sa.Integer(), nullable=True))
    op.add_column(
        "orders",
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("ix_orders_customer_id", "orders", ["customer_id"], unique=False)
    op.create_index("ix_orders_product_id", "orders", ["product_id"], unique=False)
    op.create_foreign_key(
        "fk_orders_customer_id", "orders", "customer", ["customer_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_orders_product_id", "orders", "products", ["product_id"], ["id"]
    )
    op.create_foreign_key(
        "fk_orders_delivery_partner_id",
        "orders",
        "delivery_partner",
        ["delivery_partner_id"],
        ["id"],
    )

    # 5. Add audit/idempotency columns and partial unique index on refund_requests
    op.add_column(
        "refund_requests",
        sa.Column("requested_by_customer_id", postgresql.UUID(), nullable=True),
    )
    op.add_column(
        "refund_requests",
        sa.Column("reason", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    )
    op.add_column(
        "refund_requests",
        sa.Column("manager_note", sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    )
    op.create_index(
        "ix_refund_requests_requested_by_customer_id",
        "refund_requests",
        ["requested_by_customer_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_refund_requests_requested_by_customer_id",
        "refund_requests",
        "customer",
        ["requested_by_customer_id"],
        ["id"],
    )
    op.execute(
        """
        CREATE UNIQUE INDEX IF NOT EXISTS uq_refund_requests_order_pending
        ON refund_requests (order_id)
        WHERE decision = 'pending'
        """
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("DROP INDEX IF EXISTS uq_refund_requests_order_pending")
    op.drop_constraint(
        "fk_refund_requests_requested_by_customer_id",
        "refund_requests",
        type_="foreignkey",
    )
    op.drop_index(
        "ix_refund_requests_requested_by_customer_id", table_name="refund_requests"
    )
    op.drop_column("refund_requests", "manager_note")
    op.drop_column("refund_requests", "reason")
    op.drop_column("refund_requests", "requested_by_customer_id")

    op.drop_constraint("fk_orders_delivery_partner_id", "orders", type_="foreignkey")
    op.drop_constraint("fk_orders_product_id", "orders", type_="foreignkey")
    op.drop_constraint("fk_orders_customer_id", "orders", type_="foreignkey")
    op.drop_index("ix_orders_product_id", table_name="orders")
    op.drop_index("ix_orders_customer_id", table_name="orders")
    op.drop_column("orders", "created_at")
    op.drop_column("orders", "destination_zip")
    op.drop_column("orders", "shipping_address")
    op.drop_column("orders", "quantity")
    op.drop_column("orders", "delivery_partner_id")
    op.drop_column("orders", "product_id")
    op.drop_column("orders", "customer_id")

    op.execute("DROP INDEX IF EXISTS ix_delivery_partner_email")
    op.execute("DROP INDEX IF EXISTS ix_seller_email")
    op.drop_index("ix_customer_email", table_name="customer")
    op.drop_table("customer")
