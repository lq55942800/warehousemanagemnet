from sqlalchemy import Column, Integer, Float, Boolean, String, Text, DateTime, ForeignKey, func

from app.core.database import Base


class Inventory(Base):
    """库存模型"""
    __tablename__ = "inventories"

    id = Column(Integer, primary_key=True, autoincrement=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("flower_batches.id"), nullable=False, index=True)
    quantity = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())


class StockMovement(Base):
    """库存流水模型"""
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, autoincrement=True)
    movement_type = Column(String(20), nullable=False, index=True)
    item_id = Column(Integer)
    batch_id = Column(Integer, ForeignKey("flower_batches.id"), index=True)
    from_location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    to_location_id = Column(Integer, ForeignKey("locations.id"), nullable=True)
    quantity = Column(Integer, nullable=False)
    staff_id = Column(Integer, nullable=True)
    handler_name = Column(String(50))
    operator_id = Column(Integer, ForeignKey("users.id"), index=True)
    order_no = Column(String(20), index=True)
    is_reversal = Column(Boolean, default=False)
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now(), index=True)
