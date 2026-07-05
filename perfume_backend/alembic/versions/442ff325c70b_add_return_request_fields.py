"""add return request fields

Revision ID: 442ff325c70b
Revises: 6f586709cc63
Create Date: 2026-06-26 23:13:19.934935

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '442ff325c70b'
down_revision: Union[str, Sequence[str], None] = '6f586709cc63'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:

    op.add_column(
        "order_items",
        sa.Column(
            "return_requested_at",
            sa.DateTime(),
            nullable=True
        )
    )

    op.add_column(
        "order_items",
        sa.Column(
            "return_reason",
            sa.String(length=500),
            nullable=True
        )
    )


def upgrade() -> None:

    op.add_column(
        "order_items",
        sa.Column(
            "return_requested_at",
            sa.DateTime(),
            nullable=True
        )
    )

    op.add_column(
        "order_items",
        sa.Column(
            "return_reason",
            sa.String(length=500),
            nullable=True
        )
    )


def downgrade() -> None:

    op.drop_column(
        "order_items",
        "return_reason"
    )

    op.drop_column(
        "order_items",
        "return_requested_at"
    )