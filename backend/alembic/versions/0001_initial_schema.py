"""Initial normalized 17-table schema for F&O Algo Trader."""

from alembic import op
from app.core.database import Base
import app.db.schema  # noqa: F401

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
