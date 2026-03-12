"""add_discovery_engine_models

Revision ID: 78f73d70f934
Revises: f1b34fb8e4bf
Create Date: 2026-03-12 01:39:55.225874

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '78f73d70f934'
down_revision: Union[str, Sequence[str], None] = 'f1b34fb8e4bf'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add Phase 2 discovery engine tables and hackathon metadata columns."""
    # --- New tables ---

    op.create_table(
        'prizes',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('hackathon_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=512), nullable=False),
        sa.Column('amount_text', sa.String(length=256), nullable=True),
        sa.Column('amount_numeric', sa.Float(), nullable=True),
        sa.Column('sponsor_name', sa.String(length=256), nullable=True),
        sa.Column('category', sa.String(length=64), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ['hackathon_id'], ['hackathons.id'],
            name=op.f('fk_prizes_hackathon_id_hackathons'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_prizes')),
    )
    op.create_index(op.f('ix_prizes_hackathon_id'), 'prizes', ['hackathon_id'])

    op.create_table(
        'sponsors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=256), nullable=False),
        sa.Column('logo_url', sa.String(length=1024), nullable=True),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_sponsors')),
        sa.UniqueConstraint('name', name=op.f('uq_sponsors_name')),
    )

    op.create_table(
        'hackathon_sponsors',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('hackathon_id', sa.Integer(), nullable=False),
        sa.Column('sponsor_id', sa.Integer(), nullable=False),
        sa.Column('tier', sa.String(length=64), nullable=True),
        sa.Column('required_tech', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.ForeignKeyConstraint(
            ['hackathon_id'], ['hackathons.id'],
            name=op.f('fk_hackathon_sponsors_hackathon_id_hackathons'),
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(
            ['sponsor_id'], ['sponsors.id'],
            name=op.f('fk_hackathon_sponsors_sponsor_id_sponsors'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_hackathon_sponsors')),
        sa.UniqueConstraint('hackathon_id', 'sponsor_id', name='uq_hackathon_sponsor'),
    )
    op.create_index(op.f('ix_hackathon_sponsors_hackathon_id'), 'hackathon_sponsors', ['hackathon_id'])
    op.create_index(op.f('ix_hackathon_sponsors_sponsor_id'), 'hackathon_sponsors', ['sponsor_id'])

    op.create_table(
        'timeline_events',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('hackathon_id', sa.Integer(), nullable=False),
        sa.Column('event_type', sa.String(length=64), nullable=False),
        sa.Column('event_date', sa.DateTime(timezone=True), nullable=False),
        sa.Column('raw_text', sa.String(length=256), nullable=True),
        sa.ForeignKeyConstraint(
            ['hackathon_id'], ['hackathons.id'],
            name=op.f('fk_timeline_events_hackathon_id_hackathons'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_timeline_events')),
    )
    op.create_index(op.f('ix_timeline_events_hackathon_id'), 'timeline_events', ['hackathon_id'])

    op.create_table(
        'judging_criteria',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('hackathon_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=256), nullable=False),
        sa.Column('weight', sa.Float(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ['hackathon_id'], ['hackathons.id'],
            name=op.f('fk_judging_criteria_hackathon_id_hackathons'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_judging_criteria')),
    )
    op.create_index(op.f('ix_judging_criteria_hackathon_id'), 'judging_criteria', ['hackathon_id'])

    op.create_table(
        'scrape_runs',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('total_listed', sa.Integer(), nullable=False),
        sa.Column('total_scraped', sa.Integer(), nullable=False),
        sa.Column('total_new', sa.Integer(), nullable=False),
        sa.Column('total_updated', sa.Integer(), nullable=False),
        sa.Column('total_errors', sa.Integer(), nullable=False),
        sa.Column('total_validation_flags', sa.Integer(), nullable=False),
        sa.Column('canary_passed', sa.Boolean(), nullable=True),
        sa.Column('error_details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('trigger', sa.String(length=32), nullable=False),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_scrape_runs')),
    )

    # --- Extend hackathons table with metadata columns ---

    op.add_column('hackathons', sa.Column('description_html', sa.Text(), nullable=True))
    op.add_column('hackathons', sa.Column('rules_html', sa.Text(), nullable=True))
    op.add_column('hackathons', sa.Column('thumbnail_url', sa.String(length=1024), nullable=True))
    op.add_column('hackathons', sa.Column('prize_amount_display', sa.String(length=256), nullable=True))
    op.add_column('hackathons', sa.Column('registrations_count', sa.Integer(), nullable=True))
    op.add_column('hackathons', sa.Column('submission_count', sa.Integer(), nullable=True))
    op.add_column('hackathons', sa.Column('themes', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('hackathons', sa.Column('organization_name', sa.String(length=256), nullable=True))
    op.add_column('hackathons', sa.Column('submission_period_dates', sa.String(length=256), nullable=True))
    op.add_column('hackathons', sa.Column('data_quality', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('hackathons', sa.Column('changelog', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('hackathons', sa.Column('snapshot_path', sa.String(length=1024), nullable=True))
    op.add_column('hackathons', sa.Column('last_scraped_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    """Remove Phase 2 discovery engine tables and hackathon metadata columns."""
    # --- Remove hackathon metadata columns ---
    op.drop_column('hackathons', 'last_scraped_at')
    op.drop_column('hackathons', 'snapshot_path')
    op.drop_column('hackathons', 'changelog')
    op.drop_column('hackathons', 'data_quality')
    op.drop_column('hackathons', 'submission_period_dates')
    op.drop_column('hackathons', 'organization_name')
    op.drop_column('hackathons', 'themes')
    op.drop_column('hackathons', 'submission_count')
    op.drop_column('hackathons', 'registrations_count')
    op.drop_column('hackathons', 'prize_amount_display')
    op.drop_column('hackathons', 'thumbnail_url')
    op.drop_column('hackathons', 'rules_html')
    op.drop_column('hackathons', 'description_html')

    # --- Drop new tables ---
    op.drop_table('scrape_runs')
    op.drop_index(op.f('ix_judging_criteria_hackathon_id'), table_name='judging_criteria')
    op.drop_table('judging_criteria')
    op.drop_index(op.f('ix_timeline_events_hackathon_id'), table_name='timeline_events')
    op.drop_table('timeline_events')
    op.drop_index(op.f('ix_hackathon_sponsors_sponsor_id'), table_name='hackathon_sponsors')
    op.drop_index(op.f('ix_hackathon_sponsors_hackathon_id'), table_name='hackathon_sponsors')
    op.drop_table('hackathon_sponsors')
    op.drop_table('sponsors')
    op.drop_index(op.f('ix_prizes_hackathon_id'), table_name='prizes')
    op.drop_table('prizes')
