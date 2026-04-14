"""create article_tasks and articles tables

Revision ID: 002
Revises: 001
Create Date: 2026-04-14 17:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create article_tasks and articles tables."""
    # Create article_tasks table
    op.create_table(
        'article_tasks',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('topic', sa.String(length=500), nullable=False),
        sa.Column('status', sa.String(length=50), nullable=False, server_default='pending'),
        sa.Column('selected_title', sa.String(length=255), nullable=True),
        sa.Column('outline_json', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index('ix_article_tasks_user_id', 'article_tasks', ['user_id'])

    # Create articles table
    op.create_table(
        'articles',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('task_id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('body_markdown', sa.Text(), nullable=True),
        sa.Column('cover_image_url', sa.String(length=500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['task_id'], ['article_tasks.id']),
    )
    op.create_index('ix_articles_task_id', 'articles', ['task_id'])


def downgrade() -> None:
    """Drop articles and article_tasks tables."""
    op.drop_index('ix_articles_task_id', table_name='articles')
    op.drop_table('articles')
    op.drop_index('ix_article_tasks_user_id', table_name='article_tasks')
    op.drop_table('article_tasks')