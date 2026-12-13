"""Add Product Table

Revision ID: 28fb32cd8567
Revises: 
Create Date: 2026-12-13 22:02:54.257762

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel


# revision identifiers, used by Alembic.
revision: str = '28fb32cd8567'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
    "product",
    sa.Column("id", sa.INTEGER, primary_key=True),
    sa.Column("name", sa.VARCHAR(50), nullable=False),
    sa.Column("description", sa.VARCHAR(200)),
    sa.Column("timestamp", sa.TIMESTAMP,
))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("product")
