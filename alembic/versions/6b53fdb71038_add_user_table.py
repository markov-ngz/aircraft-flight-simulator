"""add user table

Revision ID: 6b53fdb71038
Revises: 0e8c712f81ef
Create Date: 2023-07-09 14:37:36.911443

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '6b53fdb71038'
down_revision = '0e8c712f81ef'
branch_labels = None
depends_on = None


def upgrade() -> None:
        op.create_table('users',
                    sa.Column('id', sa.Integer(), nullable=False),
                    sa.Column('email', sa.String(), nullable=False),
                    sa.Column('password', sa.String(), nullable=False),
                    sa.Column('created_at', sa.TIMESTAMP(timezone=True),
                              server_default=sa.text('now()'), nullable=False),
                    sa.PrimaryKeyConstraint('id'),
                    sa.UniqueConstraint('email')
                    )
        pass


def downgrade() -> None:
    op.drop_table('users')
    pass
