"""network monitoring tables

Revision ID: fe5aa1db5494
Revises: 787549faec94
Create Date: 2026-11-29 10:17:48.021946

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "fe5aa1db5494"
down_revision: Union[str, Sequence[str], None] = "787549faec94"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "capture_sessions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("interface", sa.String(120), nullable=False),
        sa.Column("mode", sa.String(20), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("stopped_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_by", sa.String(120), nullable=True),
        sa.Column("packet_count", sa.Integer(), nullable=False),
        sa.Column("byte_count", sa.Integer(), nullable=False),
        sa.Column("duration_seconds", sa.Float(), nullable=False),
    )
    op.create_table(
        "packet_records",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("capture_session_id", sa.Integer(), nullable=True),
        sa.Column("source", sa.String(20), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("protocol", sa.String(20), nullable=False),
        sa.Column("src_ip", sa.String(64), nullable=False),
        sa.Column("dst_ip", sa.String(64), nullable=False),
        sa.Column("src_port", sa.Integer(), nullable=False),
        sa.Column("dst_port", sa.Integer(), nullable=False),
        sa.Column("length", sa.Integer(), nullable=False),
        sa.Column("flags", sa.String(32), nullable=True),
        sa.Column("info", sa.Text(), nullable=True),
    )
    op.create_index("ix_packet_records_capture_session_id", "packet_records", ["capture_session_id"])
    op.create_index("ix_packet_records_timestamp", "packet_records", ["timestamp"])
    op.create_table(
        "traffic_stats",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("bucket_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("protocol", sa.String(20), nullable=False),
        sa.Column("direction", sa.String(10), nullable=False),
        sa.Column("packet_count", sa.Integer(), nullable=False),
        sa.Column("byte_count", sa.Integer(), nullable=False),
        sa.Column("unique_dst_ports", sa.Integer(), nullable=False),
        sa.Column("meta", sa.JSON(), nullable=True),
    )
    op.create_index("ix_traffic_stats_bucket_start", "traffic_stats", ["bucket_start"])
    op.create_table(
        "dataset_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("dataset_name", sa.String(200), nullable=False),
        sa.Column("file_path", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("row_count", sa.Integer(), nullable=False),
        sa.Column("imported_packets", sa.Integer(), nullable=False),
        sa.Column("skipped_rows", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_by", sa.String(120), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("stats", sa.JSON(), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("dataset_runs")
    op.drop_table("traffic_stats")
    op.drop_table("packet_records")
    op.drop_table("capture_sessions")
