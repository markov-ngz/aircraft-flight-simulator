"""add fk to post table

Revision ID: 927bab826595
Revises: 6b53fdb71038
Create Date: 2023-07-09 14:45:12.458442

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '927bab826595'
down_revision = '6b53fdb71038'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('posts', sa.Column('user_id', sa.Integer(), nullable=False))
    op.create_foreign_key('post_users_fk', source_table="posts", referent_table="users", local_cols=[
                          'user_id'], remote_cols=['id'], ondelete="CASCADE")
    pass


def downgrade() -> None:
    op.drop_constraint('post_users_fk', table_name="posts")
    op.drop_column('posts', 'user_id')
    pass
