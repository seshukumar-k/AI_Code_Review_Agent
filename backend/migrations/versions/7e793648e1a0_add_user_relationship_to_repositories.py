
"""add user relationship to repositories

Revision ID: 7e793648e1a0
Revises: 9f83e7464730
Create Date: 2026-11-28 18:11:38.984454

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7e793648e1a0'
down_revision: Union[str, Sequence[str], None] = '9f83e7464730'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    op.add_column(
        'repositories',
        sa.Column('user_id', sa.Integer(), nullable=True)
    )

    op.create_foreign_key(
        'fk_repositories_user_id_users',
        'repositories',
        'users',
        ['user_id'],
        ['id']
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.drop_constraint(
        'fk_repositories_user_id_users',
        'repositories',
        type_='foreignkey'
    )

    op.drop_column('repositories', 'user_id')
