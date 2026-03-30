"""Initial leads table schema.

Revision ID: 001
Revises:
Create Date: 2026-03-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "leads",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), index=True),
        sa.Column("name_normalized", sa.String(255)),
        sa.Column("phone", sa.String(30)),
        sa.Column("phone_normalized", sa.String(20), index=True),
        sa.Column("phone_hash", sa.String(64), index=True),
        sa.Column("email", sa.String(255)),
        sa.Column("facebook_url", sa.String(512)),
        sa.Column("instagram_handle", sa.String(100)),
        sa.Column("event_location", sa.String(100), index=True),
        sa.Column("event_date", sa.String(100)),
        sa.Column("source_url", sa.String(2048)),
        sa.Column("source_platform", sa.String(50), index=True),
        sa.Column("raw_snippet", sa.Text),
        sa.Column("score", sa.Float, index=True, default=0.0),
        sa.Column("confidence", sa.Float, default=0.0),
        sa.Column("discovered_at", sa.DateTime, index=True),
        sa.Column("run_id", sa.String(36), index=True),
        sa.Column("content_hash", sa.String(64), unique=True, index=True),
        sa.Column("embedding_id", sa.String(100)),
        sa.Column("is_duplicate", sa.Boolean, default=False, index=True),
        sa.Column("contact_status", sa.String(50), default="new", index=True),
    )


def downgrade() -> None:
    op.drop_table("leads")
