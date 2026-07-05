"""rename return fields to support fields

Revision ID: ce245b1d6975
Revises: 442ff325c70b
Create Date: 2026-06-26 23:38:57.156421

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'ce245b1d6975'
down_revision: Union[str, Sequence[str], None] = '442ff325c70b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Rename return_requested_at -> support_requested_at
    op.execute("""
        ALTER TABLE order_items
        CHANGE COLUMN return_requested_at
        support_requested_at DATETIME NULL
    """)

    # Rename return_reason -> support_reason
    op.execute("""
        ALTER TABLE order_items
        CHANGE COLUMN return_reason
        support_reason VARCHAR(500) NULL
    """)

    # Add request_type
    op.add_column(
        "order_items",
        sa.Column(
            "request_type",
            sa.String(20),
            nullable=True
        )
    )


def downgrade() -> None:
    """Downgrade schema."""

    # Remove request_type
    op.drop_column(
        "order_items",
        "request_type"
    )

    # Rename support_requested_at -> return_requested_at
    op.execute("""
        ALTER TABLE order_items
        CHANGE COLUMN support_requested_at
        return_requested_at DATETIME NULL
    """)

    # Rename support_reason -> return_reason
    op.execute("""
        ALTER TABLE order_items
        CHANGE COLUMN support_reason
        return_reason VARCHAR(500) NULL
    """)