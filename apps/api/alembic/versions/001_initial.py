"""Initial migration

Revision ID: 001_initial
Revises: 
Create Date: 2026-01-19

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Users table
    op.create_table(
        'users',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('email', sa.String(255), unique=True, nullable=False, index=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=True),
        sa.Column('unit_preference', sa.String(10), default='US'),
        sa.Column('theme_preference', sa.String(10), default='system'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Reports table
    op.create_table(
        'reports',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('filename', sa.String(255), nullable=False),
        sa.Column('original_filename', sa.String(255), nullable=False),
        sa.Column('file_size', sa.Integer, nullable=True),
        sa.Column('mime_type', sa.String(100), nullable=True),
        sa.Column('source_type', sa.String(20), nullable=False),  # json, csv, pdf, image
        sa.Column('status', sa.String(20), default='pending'),  # pending, processing, extracted, approved, failed
        sa.Column('extraction_error', sa.Text, nullable=True),
        sa.Column('collected_date', sa.Date, nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('processed_at', sa.DateTime(timezone=True), nullable=True),
    )

    # Lab Results table
    op.create_table(
        'lab_results',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('user_id', sa.String(36), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('report_id', sa.String(36), sa.ForeignKey('reports.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('marker_id', sa.String(100), nullable=False, index=True),
        sa.Column('marker_display', sa.String(255), nullable=False),
        sa.Column('value', sa.Float, nullable=False),
        sa.Column('value_text', sa.String(100), nullable=True),  # For non-numeric values
        sa.Column('units', sa.String(50), nullable=True),
        sa.Column('ref_low', sa.Float, nullable=True),
        sa.Column('ref_high', sa.Float, nullable=True),
        sa.Column('collected_date', sa.Date, nullable=False),
        sa.Column('notes', sa.Text, nullable=True),
        sa.Column('is_approved', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    # Create index for efficient queries
    op.create_index('ix_lab_results_user_marker_date', 'lab_results', ['user_id', 'marker_id', 'collected_date'])

    # Marker Dictionary table
    op.create_table(
        'marker_dictionary',
        sa.Column('marker_id', sa.String(100), primary_key=True),
        sa.Column('display_name', sa.String(255), nullable=False),
        sa.Column('category', sa.String(100), nullable=True),
        sa.Column('synonyms', postgresql.ARRAY(sa.String), default=[]),
        sa.Column('typical_units', sa.String(50), nullable=True),
        sa.Column('us_units', sa.String(50), nullable=True),
        sa.Column('si_units', sa.String(50), nullable=True),
        sa.Column('description_stub', sa.Text, nullable=True),
        sa.Column('ref_low_typical', sa.Float, nullable=True),
        sa.Column('ref_high_typical', sa.Float, nullable=True),
    )


def downgrade() -> None:
    op.drop_index('ix_lab_results_user_marker_date', 'lab_results')
    op.drop_table('lab_results')
    op.drop_table('reports')
    op.drop_table('users')
    op.drop_table('marker_dictionary')
