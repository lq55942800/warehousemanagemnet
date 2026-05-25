from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class InboundOrder(Base):
    """入库单模型"""
    __tablename__ = "inbound_orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_no = Column(String(20), unique=True, nullable=False)
    inbound_type = Column(String(20), nullable=False, index=True)
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    total_quantity = Column(Integer, default=0)
    total_price = Column(Float, default=0)
    supplier = Column(String(100))
    status = Column(String(20), default="草稿", index=True)
    reject_reason = Column(Text)
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now(), index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    items = relationship("InboundItem", back_populates="order", cascade="all, delete-orphan")


class InboundItem(Base):
    """入库单明细模型"""
    __tablename__ = "inbound_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("inbound_orders.id"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("flower_batches.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float)
    staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    handler_name = Column(String(50), nullable=False)
    remark = Column(Text)

    order = relationship("InboundOrder", back_populates="items")


class OutboundOrder(Base):
    """出库单模型"""
    __tablename__ = "outbound_orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_no = Column(String(20), unique=True, nullable=False)
    outbound_type = Column(String(20), nullable=False, index=True)
    operator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    total_quantity = Column(Integer, default=0)
    total_price = Column(Float, default=0)
    customer = Column(String(100))
    status = Column(String(20), default="草稿", index=True)
    reject_reason = Column(Text)
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now(), index=True)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    items = relationship("OutboundItem", back_populates="order", cascade="all, delete-orphan")


class OutboundItem(Base):
    """出库单明细模型"""
    __tablename__ = "outbound_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("outbound_orders.id"), nullable=False, index=True)
    batch_id = Column(Integer, ForeignKey("flower_batches.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float)
    staff_id = Column(Integer, ForeignKey("staffs.id"), nullable=True)
    handler_name = Column(String(50), nullable=False)
    remark = Column(Text)

    order = relationship("OutboundOrder", back_populates="items")
