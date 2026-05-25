"""add_performance_indexes

Revision ID: e163993c154e
Revises: 25e7aac1e351
Create Date: 2026-05-24 19:38:38.744618

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e163993c154e'
down_revision: Union[str, Sequence[str], None] = '25e7aac1e351'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index('ix_inventories_location_id', 'inventories', ['location_id'])
    op.create_index('ix_inventories_batch_id', 'inventories', ['batch_id'])
    
    op.create_index('ix_stock_movements_movement_type', 'stock_movements', ['movement_type'])
    op.create_index('ix_stock_movements_batch_id', 'stock_movements', ['batch_id'])
    op.create_index('ix_stock_movements_operator_id', 'stock_movements', ['operator_id'])
    op.create_index('ix_stock_movements_order_no', 'stock_movements', ['order_no'])
    op.create_index('ix_stock_movements_created_at', 'stock_movements', ['created_at'])
    
    op.create_index('ix_inbound_orders_inbound_type', 'inbound_orders', ['inbound_type'])
    op.create_index('ix_inbound_orders_operator_id', 'inbound_orders', ['operator_id'])
    op.create_index('ix_inbound_orders_status', 'inbound_orders', ['status'])
    op.create_index('ix_inbound_orders_created_at', 'inbound_orders', ['created_at'])
    
    op.create_index('ix_inbound_items_order_id', 'inbound_items', ['order_id'])
    op.create_index('ix_inbound_items_batch_id', 'inbound_items', ['batch_id'])
    op.create_index('ix_inbound_items_location_id', 'inbound_items', ['location_id'])
    
    op.create_index('ix_outbound_orders_outbound_type', 'outbound_orders', ['outbound_type'])
    op.create_index('ix_outbound_orders_operator_id', 'outbound_orders', ['operator_id'])
    op.create_index('ix_outbound_orders_status', 'outbound_orders', ['status'])
    op.create_index('ix_outbound_orders_created_at', 'outbound_orders', ['created_at'])
    
    op.create_index('ix_outbound_items_order_id', 'outbound_items', ['order_id'])
    op.create_index('ix_outbound_items_batch_id', 'outbound_items', ['batch_id'])
    op.create_index('ix_outbound_items_location_id', 'outbound_items', ['location_id'])


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_inventories_location_id', 'inventories')
    op.drop_index('ix_inventories_batch_id', 'inventories')
    
    op.drop_index('ix_stock_movements_movement_type', 'stock_movements')
    op.drop_index('ix_stock_movements_batch_id', 'stock_movements')
    op.drop_index('ix_stock_movements_operator_id', 'stock_movements')
    op.drop_index('ix_stock_movements_order_no', 'stock_movements')
    op.drop_index('ix_stock_movements_created_at', 'stock_movements')
    
    op.drop_index('ix_inbound_orders_inbound_type', 'inbound_orders')
    op.drop_index('ix_inbound_orders_operator_id', 'inbound_orders')
    op.drop_index('ix_inbound_orders_status', 'inbound_orders')
    op.drop_index('ix_inbound_orders_created_at', 'inbound_orders')
    
    op.drop_index('ix_inbound_items_order_id', 'inbound_items')
    op.drop_index('ix_inbound_items_batch_id', 'inbound_items')
    op.drop_index('ix_inbound_items_location_id', 'inbound_items')
    
    op.drop_index('ix_outbound_orders_outbound_type', 'outbound_orders')
    op.drop_index('ix_outbound_orders_operator_id', 'outbound_orders')
    op.drop_index('ix_outbound_orders_status', 'outbound_orders')
    op.drop_index('ix_outbound_orders_created_at', 'outbound_orders')
    
    op.drop_index('ix_outbound_items_order_id', 'outbound_items')
    op.drop_index('ix_outbound_items_batch_id', 'outbound_items')
    op.drop_index('ix_outbound_items_location_id', 'outbound_items')
