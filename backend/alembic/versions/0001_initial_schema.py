"""Initial schema: resumes, applications, reminders.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-19 23:10:00.000000

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_JSONB_VARIANT = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    op.create_table(
        "resumes",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=True),
        sa.Column("raw_text", sa.Text(), nullable=False),
        sa.Column("parsed_skills", _JSONB_VARIANT, nullable=False),
        sa.Column(
            "uploaded_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_resumes")),
    )

    op.create_table(
        "applications",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("company", sa.String(length=160), nullable=False),
        sa.Column("role", sa.String(length=200), nullable=False),
        sa.Column("location", sa.String(length=160), nullable=True),
        sa.Column("source_url", sa.String(length=1024), nullable=True),
        sa.Column("stage", sa.String(length=32), server_default="saved", nullable=False),
        sa.Column("deadline_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("job_description", sa.Text(), nullable=True),
        sa.Column("match_score", sa.Float(), nullable=True),
        sa.Column("missing_skills", _JSONB_VARIANT, nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("last_resume_id", sa.Uuid(as_uuid=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "stage IN ('saved', 'applied', 'oa', 'interview', 'offer', 'rejected')",
            name=op.f("ck_applications_valid_stage"),
        ),
        sa.CheckConstraint(
            "match_score IS NULL OR (match_score >= 0 AND match_score <= 100)",
            name=op.f("ck_applications_valid_match_score"),
        ),
        sa.ForeignKeyConstraint(
            ["last_resume_id"],
            ["resumes.id"],
            name=op.f("fk_applications_last_resume_id_resumes"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_applications")),
    )
    op.create_index(op.f("ix_applications_company"), "applications", ["company"], unique=False)
    op.create_index(
        op.f("ix_applications_deadline_at"), "applications", ["deadline_at"], unique=False
    )
    op.create_index(
        op.f("ix_applications_last_resume_id"), "applications", ["last_resume_id"], unique=False
    )
    op.create_index(op.f("ix_applications_stage"), "applications", ["stage"], unique=False)

    op.create_table(
        "reminders",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("application_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("remind_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("channel", sa.String(length=32), server_default="in_app", nullable=False),
        sa.Column("status", sa.String(length=32), server_default="pending", nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "channel IN ('in_app', 'console', 'email', 'webhook')",
            name=op.f("ck_reminders_valid_channel"),
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'sent', 'failed', 'cancelled')",
            name=op.f("ck_reminders_valid_status"),
        ),
        sa.ForeignKeyConstraint(
            ["application_id"],
            ["applications.id"],
            name=op.f("fk_reminders_application_id_applications"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_reminders")),
    )
    op.create_index(
        op.f("ix_reminders_application_id"), "reminders", ["application_id"], unique=False
    )
    op.create_index(
        "ix_reminders_status_remind_at",
        "reminders",
        ["status", "remind_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_reminders_status_remind_at", table_name="reminders")
    op.drop_index(op.f("ix_reminders_application_id"), table_name="reminders")
    op.drop_table("reminders")

    op.drop_index(op.f("ix_applications_stage"), table_name="applications")
    op.drop_index(op.f("ix_applications_last_resume_id"), table_name="applications")
    op.drop_index(op.f("ix_applications_deadline_at"), table_name="applications")
    op.drop_index(op.f("ix_applications_company"), table_name="applications")
    op.drop_table("applications")

    op.drop_table("resumes")
