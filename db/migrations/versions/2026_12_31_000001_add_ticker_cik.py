"""add_ticker_cik

Revision ID: c6d7e8f9a0b1
Revises: b5c6d7e8f9a0
Create Date: 2026-12-31 00:00:01.000000+00:00

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c6d7e8f9a0b1"
down_revision: str | Sequence[str] | None = "b5c6d7e8f9a0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add cik, the SEC's number of the company behind a ticker."""
    op.execute("SET search_path TO turtle, public")

    op.execute("ALTER TABLE turtle.ticker ADD COLUMN cik TEXT")
    op.execute("""
        COMMENT ON COLUMN turtle.ticker.cik IS
        'SEC company number (CIK), 10 digits with leading zeros. Several tickers can share one. Filled for
         active tickers by download-sec-reports and kept after a delisting; NULL if unknown'
    """)


def downgrade() -> None:
    """Drop cik."""
    op.execute("ALTER TABLE turtle.ticker DROP COLUMN IF EXISTS cik")
