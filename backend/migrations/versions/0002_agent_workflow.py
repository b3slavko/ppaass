"""Add bounded analyst-agent workflow persistence."""

import sqlalchemy as sa
from alembic import op

revision = "0002_agent_workflow"
down_revision = "0001_document_evidence"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent_workflows",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("analysis_id", sa.String(36), nullable=False, unique=True),
        sa.Column("project_id", sa.String(128), nullable=False),
        sa.Column("analyst_id", sa.String(128), nullable=False),
        sa.Column("status", sa.String(40), nullable=False),
        sa.Column("step", sa.String(80), nullable=False),
        sa.Column("state_version", sa.Integer(), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "project_id", "analysis_id", name="uq_workflow_project_analysis"
        ),
    )
    op.create_index(
        "ix_agent_workflows_analysis_id", "agent_workflows", ["analysis_id"]
    )
    op.create_index(
        "ix_agent_workflows_project_id", "agent_workflows", ["project_id"]
    )
    op.create_table(
        "agent_workflow_operations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "workflow_id",
            sa.String(36),
            sa.ForeignKey("agent_workflows.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("operation_id", sa.String(128), nullable=False),
        sa.Column("request_fingerprint", sa.String(64), nullable=False),
        sa.Column("outcome", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("workflow_id", "operation_id", name="uq_workflow_operation"),
    )
    op.create_index(
        "ix_agent_workflow_operations_workflow_id",
        "agent_workflow_operations",
        ["workflow_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_agent_workflow_operations_workflow_id",
        table_name="agent_workflow_operations",
    )
    op.drop_table("agent_workflow_operations")
    op.drop_index("ix_agent_workflows_project_id", table_name="agent_workflows")
    op.drop_index("ix_agent_workflows_analysis_id", table_name="agent_workflows")
    op.drop_table("agent_workflows")
