"""add order item status

Revision ID: f02a31de9d87
Revises: a7770b329827
Create Date: 2026-06-17 21:39:58.678889

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f02a31de9d87'
down_revision: Union[str, Sequence[str], None] = 'a7770b329827'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.add_column(
        "order_items",
        sa.Column(
            "item_status",
            sa.String(length=20),
            nullable=False,
            server_default="ACTIVE"
        )
    )

    op.add_column(
        "order_items",
        sa.Column(
            "cancelled_at",
            sa.DateTime(),
            nullable=True
        )
    )


def downgrade() -> None:

    op.drop_column("order_items", "cancelled_at")
    op.drop_column("order_items", "item_status")