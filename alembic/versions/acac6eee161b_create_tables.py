"""create tables

Revision ID: acac6eee161b
Revises: 
Create Date: 2021-09-08 15:13:19.907620

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import TIMESTAMP, CHAR, DATE, BIGINT, REAL

# revision identifiers, used by Alembic.
revision = 'acac6eee161b'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        'banks',
        sa.Column('id', sa.Integer, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('uuid', CHAR(36), nullable=False, unique=True),
        sa.Column('slug', sa.String(100), nullable=False, unique=True),
        sa.Column('nit', sa.String(20)),
        sa.Column('name', sa.String(191), nullable=False),
        sa.Column('account_number', sa.String(64),
                  nullable=False, unique=True),
        sa.Column('available_transfer', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('available_deposit', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('available_debit', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP),
        sa.Column('created_by', sa.Integer()),
        sa.Column('updated_by', sa.Integer()),
        sa.Column('deleted_by', sa.Integer())
    )
    op.create_table(
        'payment_types',
        sa.Column('id', sa.Integer, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('uuid', CHAR(36), nullable=False, unique=True),
        sa.Column('name', sa.String(191), nullable=False),
        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP),
        sa.Column('created_by', sa.Integer()),
        sa.Column('updated_by', sa.Integer()),
        sa.Column('deleted_by', sa.Integer())
    )

    op.create_table(
        'payment_methods',
        sa.Column('id', sa.Integer, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('uuid', CHAR(36), nullable=False, unique=True),
        sa.Column('name', sa.String(100), nullable=False),

        sa.Column('banks_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(('banks_id',), ['banks.id'],),

        sa.Column('payment_type_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(('payment_type_id',), [
                                'payment_types.id'],),

        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP),
        sa.Column('created_by', sa.Integer()),
        sa.Column('updated_by', sa.Integer()),
        sa.Column('deleted_by', sa.Integer())
    )

    op.create_table(
        'payments',
        sa.Column('id', BIGINT, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('uuid', CHAR(36), nullable=False, unique=True),
        sa.Column('payment_request_id', sa.Integer()),
        sa.Column('application_id', CHAR(36)),
        sa.Column('date_at', DATE, nullable=False),
        sa.Column('original_amount', REAL,
                  nullable=False, server_default="0.00"),
        sa.Column('applied_amount', REAL,
                  nullable=False, server_default="0.00"),
        sa.Column('capital', REAL, nullable=False, server_default="0.00"),
        sa.Column('total_charges', REAL,
                  nullable=False, server_default="0.00"),
        sa.Column('was_debited', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('meta_charges', sa.String(191)),
        sa.Column('meta_calculate', sa.String(191)),
        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP),
        sa.Column('created_by', sa.Integer()),
        sa.Column('updated_by', sa.Integer()),
        sa.Column('deleted_by', sa.Integer())
    )

    op.create_table(
        'payment_requests',
        sa.Column('id', sa.Integer, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('uuid', CHAR(36), nullable=False, unique=True),
        sa.Column('credit_line_id', CHAR(36)),
        sa.Column('sign', sa.String(100), nullable=False,
                  comment="firma del pago"),
        sa.Column('date_to_calculate', DATE, nullable=False),
        sa.Column('freezed_on', DATE),
        sa.Column('amount', REAL, nullable=False),
        sa.Column('reference', sa.String(100)),
        sa.Column('amount_applied', REAL),
        sa.Column('application_id', sa.String(100)),
        sa.Column('contact_id', sa.String(100), nullable=False),

        sa.Column('payment_id', sa.Integer()),

        sa.Column('payment_method_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(('payment_method_id',), [
                                'payment_methods.id'],),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('is_debit', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('meta_request', sa.String(191), nullable=False),
        sa.Column('meta_calculator', sa.String(191), nullable=False),
        sa.Column('application_amount', sa.String(191)),
        sa.Column('is_calculated', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('procesed_at', TIMESTAMP),
        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP),
        sa.Column('from_white_brand', sa.Boolean())

    )

    op.create_table(
        'payment_returns',
        sa.Column('id', sa.Integer, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('amount', REAL, nullable=False),
        sa.Column('description', sa.String(191), nullable=False),
        sa.Column('payment_request_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(('payment_request_id',), [
                                'payment_requests.id'],),
        sa.Column('incoming_bank_id', sa.Integer(),
                  nullable=False),
        sa.Column('outbound_bank_id', sa.Integer()),
        sa.Column('refundable', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('refunded_at', DATE),
        sa.Column('refunded_by', BIGINT),
        sa.Column('created_by', BIGINT),
        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP)

    )

    op.create_table(
        'credit_lines',
        sa.Column('id', sa.Integer, primary_key=True,
                  nullable=False, autoincrement=True),
        sa.Column('uuid', CHAR(36), nullable=False, unique=True),
        sa.Column('uid', sa.String(12), nullable=False,
                  unique=True),  # TODO validate
        sa.Column('contact_id', sa.String(100), nullable=False),
        sa.Column('product_id', sa.String(100), nullable=False),
        sa.Column('is_active', sa.Boolean(),
                  nullable=False, server_default="1"),
        sa.Column('is_blocked', sa.Boolean(),
                  nullable=False, server_default="0"),
        sa.Column('payment_day', sa.Integer(),
                  nullable=False, server_default="1"),
        sa.Column('valid_till', DATE),
        sa.Column('base', REAL, nullable=False),
        sa.Column('amount_allowed', REAL, nullable=False),
        sa.Column('amount_enabled', REAL, nullable=False),
        sa.Column('balance', REAL, nullable=False, server_default="0"),
        sa.Column('max_quotas_allowed', sa.Integer(), server_default="1"),
        sa.Column('created_at', TIMESTAMP),
        sa.Column('updated_at', TIMESTAMP),
        sa.Column('deleted_at', TIMESTAMP),
        sa.Column('created_by', sa.Integer()),
        sa.Column('updated_by', sa.Integer()),
        sa.Column('deleted_by', sa.Integer())
    )


def downgrade():
    op.drop_table('payments')
    op.drop_table('payment_returns')
    op.drop_table('payment_requests')
    op.drop_table('payment_methods')
    op.drop_table('payment_types')
    op.drop_table('banks')
    op.drop_table('credit_lines')
