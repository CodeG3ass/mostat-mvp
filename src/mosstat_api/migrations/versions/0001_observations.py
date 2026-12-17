"""Observation storage and BI view."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("observations",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("dataset", sa.String(64), nullable=False),
        sa.Column("period", sa.String(7), nullable=False),
        sa.Column("year", sa.Integer, nullable=False),
        sa.Column("category", sa.String(500), nullable=False),
        sa.Column("unit", sa.String(100), nullable=False),
        sa.Column("value", sa.Float, nullable=False),
        sa.Column("source_url", sa.String(2000), nullable=False),
        sa.Column("source_sha256", sa.String(64), nullable=False),
        sa.Column("source_cell", sa.String(200), nullable=False),
        sa.UniqueConstraint("dataset", "period", "category", "unit", name="uq_observation"),
        sa.CheckConstraint("year BETWEEN 1900 AND 2100", name="ck_year"))
    for column in ("dataset", "period", "year"):
        op.create_index(f"ix_observations_{column}", "observations", [column])
    op.create_table("import_runs",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("dataset", sa.String(64), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("rows", sa.Integer, nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False))
    op.create_index("ix_import_runs_dataset", "import_runs", ["dataset"])
    op.execute("CREATE VIEW bi_observations AS SELECT dataset, period, year, category, unit, value, source_url, source_sha256, source_cell FROM observations")

def downgrade():
    op.execute("DROP VIEW bi_observations")
    op.drop_table("import_runs")
    op.drop_table("observations")
