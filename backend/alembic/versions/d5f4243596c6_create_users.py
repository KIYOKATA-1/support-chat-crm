from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'd5f4243596c6'
down_revision: Union[str, Sequence[str], None] = '5c34114dbe24'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('users',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('username', sa.String(length=128), nullable=False),
    sa.Column('password_hash', sa.Text(), nullable=False),
    sa.Column('role_id', sa.SmallInteger(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('role_id IN (0, 1)', name='ck_users_role_id'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('username')
    )
    op.create_index('uq_users_single_manager', 'users', ['role_id'], unique=True, postgresql_where=sa.text('role_id = 0'))


def downgrade() -> None:
    op.drop_index('uq_users_single_manager', table_name='users', postgresql_where=sa.text('role_id = 0'))
    op.drop_table('users')