"""Add the tenant administrator role."""

from alembic import op
from sqlalchemy import text

revision = "f7d08c72b419"
down_revision = "z2a3b4c5d6e7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'TENANT_ADMIN'")


def downgrade() -> None:
    if op.get_bind().execute(text("SELECT 1 FROM users WHERE role = 'TENANT_ADMIN' LIMIT 1")).first():
        raise RuntimeError("Reassign tenant administrator accounts before downgrading")
    op.execute("ALTER TYPE userrole RENAME TO userrole_with_tenant_admin")
    op.execute("CREATE TYPE userrole AS ENUM ('ADMIN', 'STAFF')")
    op.execute("ALTER TABLE users ALTER COLUMN role TYPE userrole USING role::text::userrole")
    op.execute("DROP TYPE userrole_with_tenant_admin")
