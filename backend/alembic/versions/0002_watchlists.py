"""Add watchlists, watchlist_instruments, and price_alerts tables."""

from alembic import op
from app.core.database import Base
import app.db.schema  # noqa: F401

revision = "0002_watchlists"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    op.drop_table("price_alerts")
    op.drop_table("watchlist_instruments")
    op.drop_table("watchlists")
