"""merge fork y upstream

Revision ID: da030890ce87
Revises: a1c3e5f7b9d0, b7a2c9e5d014
Create Date: 2026-12-10 23:41:58.753584

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'da030890ce87'
down_revision = ('a1c3e5f7b9d0', 'b7a2c9e5d014')
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
