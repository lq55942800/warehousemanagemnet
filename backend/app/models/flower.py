from sqlalchemy import Column, Integer, String, Float, Text, Date, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class FlowerVariety(Base):
    """花卉品种模型"""
    __tablename__ = "flower_varieties"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    category = Column(String(20), nullable=False)
    color = Column(String(50))
    specifications = Column(Text)
    unit = Column(String(20), nullable=False)
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    batches = relationship("FlowerBatch", back_populates="variety")


class FlowerBatch(Base):
    """花卉批次模型"""
    __tablename__ = "flower_batches"

    id = Column(Integer, primary_key=True, autoincrement=True)
    variety_id = Column(Integer, ForeignKey("flower_varieties.id"), nullable=False)
    batch_no = Column(String(50), unique=True, nullable=False)
    supplier = Column(String(100))
    production_date = Column(Date)
    quantity = Column(Integer, default=0)
    unit_price = Column(Float)
    status = Column(String(20), default="活跃")
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    variety = relationship("FlowerVariety", back_populates="batches")
