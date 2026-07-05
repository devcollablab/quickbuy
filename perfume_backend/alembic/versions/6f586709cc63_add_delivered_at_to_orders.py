"""add delivered_at to orders

Revision ID: 6f586709cc63
Revises: f02a31de9d87
Create Date: 2026-06-26 22:50:33.398598

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6f586709cc63'
down_revision: Union[str, Sequence[str], None] = 'f02a31de9d87'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        "orders",
        sa.Column(
            "delivered_at",
            sa.DateTime(),
            nullable=True
        )
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_column(
        "orders",
        "delivered_at"
    )