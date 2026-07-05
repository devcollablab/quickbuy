"""merge refresh token and performance indexes

Revision ID: 2724acec8da1
Revises: 69a8fef09b21, add_performance_indexes
Create Date: 2026-06-17 21:09:33.760643

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2724acec8da1'
down_revision: Union[str, Sequence[str], None] = ('69a8fef09b21', 'add_performance_indexes')
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    pass


def downgrade() -> None:
    """Downgrade schema."""
    pass
