"""add securities

Revision ID: 9f1c2b7a4e10
Revises: 6d3a4c3dee0d
Create Date: 2026-12-25 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9f1c2b7a4e10'
down_revision: Union[str, Sequence[str], None] = '6d3a4c3dee0d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'securities',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('color', sa.String(length=7), nullable=False),
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('owner_id', 'name', name='uq_securities_owner_name'),
    )
    op.create_index(op.f('ix_securities_owner_id'), 'securities', ['owner_id'], unique=False)
    op.create_table(
        'security_records',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('security_id', sa.Integer(), nullable=False),
        sa.Column('quantity', sa.Numeric(precision=16, scale=4), nullable=False),
        sa.Column('price', sa.Numeric(precision=16, scale=4), nullable=False),
        sa.Column('owner_id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['security_id'], ['securities.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['owner_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('date', 'security_id', name='uq_security_records_date_security'),
    )
    op.create_index(op.f('ix_security_records_owner_id'), 'security_records', ['owner_id'], unique=False)
    op.create_index(op.f('ix_security_records_security_id'), 'security_records', ['security_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_security_records_security_id'), table_name='security_records')
    op.drop_index(op.f('ix_security_records_owner_id'), table_name='security_records')
    op.drop_table('security_records')
    op.drop_index(op.f('ix_securities_owner_id'), table_name='securities')
    op.drop_table('securities')
