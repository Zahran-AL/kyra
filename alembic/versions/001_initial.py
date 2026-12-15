import sqlalchemy as sa

from alembic import op

revision = "001"
down_revision = None


def upgrade():
    op.create_table(
        "verification_logs",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column(
            "timestamp",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("experiment_id", sa.Text),
        sa.Column("pair_id", sa.Text),
        sa.Column("model_type", sa.Text, nullable=False),
        sa.Column("similarity_score", sa.Float, nullable=False),
        sa.Column("threshold", sa.Float, nullable=False),
        sa.Column("ground_truth", sa.Integer),
        sa.Column("decision", sa.Text, nullable=False),
        sa.Column("inference_latency_ms", sa.Float, nullable=False),
        sa.Column("is_correct", sa.Integer),
    )
    op.create_index(
        "ix_verification_logs_timestamp", "verification_logs", ["timestamp"]
    )


def downgrade():
    op.drop_table("verification_logs")
