"""add_channel_connections_and_external_identities

Revision ID: b7c9d1e3f5a7
Revises: m1n2o3p4q5r6, a1b2c3d4e5f6
Create Date: 2026-03-27 00:00:00.000000

- Add channel_connections table (per-org channel credentials/config)
- Add external_user_identities table (map FB/Zalo users -> customers)
- Add identity_suggestions table (widget extracted info -> staff verification)
- Add message external id + raw payload columns for idempotency/auditing
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = "b7c9d1e3f5a7"
down_revision: Union[str, None] = ("m1n2o3p4q5r6", "a1b2c3d4e5f6")
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # --- HOTFIX: Clean up partially created tables from previous failed migration ---
    op.execute("DROP TABLE IF EXISTS identity_suggestions CASCADE")
    op.execute("DROP TABLE IF EXISTS external_user_identities CASCADE")
    op.execute("DROP TABLE IF EXISTS channel_connections CASCADE")
    # --------------------------------------------------------------------------------
    # Use postgresql.ENUM with create_type=False for columns to prevent DuplicateObject errors
    channel_type_enum = postgresql.ENUM("FACEBOOK", "ZALO_OA", "WIDGET", name="channeltype", create_type=False)
    channel_conn_status_enum = postgresql.ENUM("CONNECTED", "DISCONNECTED", "ERROR", name="channelconnectionstatus", create_type=False)
    identity_suggestion_status_enum = postgresql.ENUM("PENDING", "CONFIRMED", "REJECTED", name="identitysuggestionstatus", create_type=False)

    # 1) Enums (explicitly create with checkfirst=True using generic sa.Enum)
    sa.Enum("FACEBOOK", "ZALO_OA", "WIDGET", name="channeltype").create(op.get_bind(), checkfirst=True)
    sa.Enum("CONNECTED", "DISCONNECTED", "ERROR", name="channelconnectionstatus").create(op.get_bind(), checkfirst=True)
    sa.Enum("PENDING", "CONFIRMED", "REJECTED", name="identitysuggestionstatus").create(op.get_bind(), checkfirst=True)

    # 2) channel_connections
    op.create_table(
        "channel_connections",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("channel", channel_type_enum, nullable=False),
        sa.Column("channel_external_id", sa.String(length=255), nullable=True),
        sa.Column("access_token_encrypted", sa.Text(), nullable=True),
        sa.Column("refresh_token_encrypted", sa.Text(), nullable=True),
        sa.Column("verify_token", sa.String(length=255), nullable=True),
        sa.Column("token_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", channel_conn_status_enum, nullable=False, server_default="DISCONNECTED"),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("config", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("organization_id", "channel", name="uix_channel_connections_org_channel"),
    )
    op.create_index(op.f("ix_channel_connections_organization_id"), "channel_connections", ["organization_id"], unique=False)
    op.create_index(op.f("ix_channel_connections_channel"), "channel_connections", ["channel"], unique=False)
    op.create_index(op.f("ix_channel_connections_channel_external_id"), "channel_connections", ["channel_external_id"], unique=False)
    op.create_index(op.f("ix_channel_connections_status"), "channel_connections", ["status"], unique=False)

    # 3) external_user_identities
    op.create_table(
        "external_user_identities",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("channel", channel_type_enum, nullable=False),
        sa.Column("external_user_id", sa.String(length=255), nullable=False),
        sa.Column("channel_external_id", sa.String(length=255), nullable=True),
        sa.Column("customer_id", sa.UUID(), nullable=True),
        sa.Column("profile", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["customer_id"], ["customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "organization_id",
            "channel",
            "external_user_id",
            name="uix_external_user_identity_org_channel_user",
        ),
    )
    op.create_index(op.f("ix_external_user_identities_organization_id"), "external_user_identities", ["organization_id"], unique=False)
    op.create_index(op.f("ix_external_user_identities_channel"), "external_user_identities", ["channel"], unique=False)
    op.create_index(op.f("ix_external_user_identities_external_user_id"), "external_user_identities", ["external_user_id"], unique=False)
    op.create_index(op.f("ix_external_user_identities_channel_external_id"), "external_user_identities", ["channel_external_id"], unique=False)
    op.create_index(op.f("ix_external_user_identities_customer_id"), "external_user_identities", ["customer_id"], unique=False)

    # 4) identity_suggestions
    op.create_table(
        "identity_suggestions",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("conversation_id", sa.UUID(), nullable=False),
        sa.Column("source_channel", channel_type_enum, nullable=False),
        sa.Column("suggested_name", sa.String(length=255), nullable=True),
        sa.Column("suggested_email", sa.String(length=255), nullable=True),
        sa.Column("suggested_phone", sa.String(length=50), nullable=True),
        sa.Column("extracted_from_message_id", sa.UUID(), nullable=True),
        sa.Column("resolved_customer_id", sa.UUID(), nullable=True),
        sa.Column("status", identity_suggestion_status_enum, nullable=False, server_default="PENDING"),
        sa.Column("review_note", sa.Text(), nullable=True),
        sa.Column("reviewed_by_user_id", sa.UUID(), nullable=True),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("raw_extraction", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default=sa.text("'{}'::jsonb")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["extracted_from_message_id"], ["messages.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["resolved_customer_id"], ["customers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["reviewed_by_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_identity_suggestions_organization_id"), "identity_suggestions", ["organization_id"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_conversation_id"), "identity_suggestions", ["conversation_id"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_source_channel"), "identity_suggestions", ["source_channel"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_suggested_email"), "identity_suggestions", ["suggested_email"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_suggested_phone"), "identity_suggestions", ["suggested_phone"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_extracted_from_message_id"), "identity_suggestions", ["extracted_from_message_id"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_resolved_customer_id"), "identity_suggestions", ["resolved_customer_id"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_status"), "identity_suggestions", ["status"], unique=False)
    op.create_index(op.f("ix_identity_suggestions_reviewed_by_user_id"), "identity_suggestions", ["reviewed_by_user_id"], unique=False)

    # 5) messages additions for external idempotency/audit
    op.add_column("messages", sa.Column("external_message_id", sa.String(length=255), nullable=True))
    op.add_column("messages", sa.Column("raw_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.create_index(op.f("ix_messages_external_message_id"), "messages", ["external_message_id"], unique=False)
    op.create_unique_constraint(
        "uix_messages_conversation_external_message_id",
        "messages",
        ["conversation_id", "external_message_id"],
    )


def downgrade() -> None:
    # messages
    op.drop_constraint("uix_messages_conversation_external_message_id", "messages", type_="unique")
    op.drop_index(op.f("ix_messages_external_message_id"), table_name="messages")
    op.drop_column("messages", "raw_payload")
    op.drop_column("messages", "external_message_id")

    # tables
    op.drop_index(op.f("ix_identity_suggestions_reviewed_by_user_id"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_status"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_resolved_customer_id"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_extracted_from_message_id"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_suggested_phone"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_suggested_email"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_source_channel"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_conversation_id"), table_name="identity_suggestions")
    op.drop_index(op.f("ix_identity_suggestions_organization_id"), table_name="identity_suggestions")
    op.drop_table("identity_suggestions")

    op.drop_index(op.f("ix_external_user_identities_customer_id"), table_name="external_user_identities")
    op.drop_index(op.f("ix_external_user_identities_channel_external_id"), table_name="external_user_identities")
    op.drop_index(op.f("ix_external_user_identities_external_user_id"), table_name="external_user_identities")
    op.drop_index(op.f("ix_external_user_identities_channel"), table_name="external_user_identities")
    op.drop_index(op.f("ix_external_user_identities_organization_id"), table_name="external_user_identities")
    op.drop_table("external_user_identities")

    op.drop_index(op.f("ix_channel_connections_status"), table_name="channel_connections")
    op.drop_index(op.f("ix_channel_connections_channel_external_id"), table_name="channel_connections")
    op.drop_index(op.f("ix_channel_connections_channel"), table_name="channel_connections")
    op.drop_index(op.f("ix_channel_connections_organization_id"), table_name="channel_connections")
    op.drop_table("channel_connections")

    # enums
    op.execute("DROP TYPE IF EXISTS identitysuggestionstatus")
    op.execute("DROP TYPE IF EXISTS channelconnectionstatus")
    op.execute("DROP TYPE IF EXISTS channeltype")

