from sqlalchemy import Column, Integer, String, Float, Text, DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class Base_(Base):
    """基地模型"""
    __tablename__ = "bases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    address = Column(String(200))
    manager_id = Column(Integer, nullable=True)
    status = Column(String(20), default="启用")
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    greenhouses = relationship("Greenhouse", back_populates="base")


class Greenhouse(Base):
    """温室模型"""
    __tablename__ = "greenhouses"

    id = Column(Integer, primary_key=True, autoincrement=True)
    base_id = Column(Integer, ForeignKey("bases.id"), nullable=False)
    name = Column(String(100), unique=True, nullable=False)
    address = Column(String(200))
    manager_id = Column(Integer, nullable=True)
    status = Column(String(20), default="启用")
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    base = relationship("Base_", back_populates="greenhouses")
    zones = relationship("Zone", back_populates="greenhouse")


class Zone(Base):
    """区域模型"""
    __tablename__ = "zones"

    id = Column(Integer, primary_key=True, autoincrement=True)
    greenhouse_id = Column(Integer, ForeignKey("greenhouses.id"), nullable=False)
    name = Column(String(100), nullable=False)
    zone_type = Column(String(20), nullable=False)
    area_size = Column(Float)
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    greenhouse = relationship("Greenhouse", back_populates="zones")
    locations = relationship("Location", back_populates="zone")

    __table_args__ = (UniqueConstraint('greenhouse_id', 'name', name='uq_zone_gh_name'),)


class Location(Base):
    """库位模型"""
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    zone_id = Column(Integer, ForeignKey("zones.id"), nullable=False)
    code = Column(String(50), unique=True, nullable=False)
    name = Column(String(100), nullable=False)
    capacity = Column(Integer, default=0)
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    zone = relationship("Zone", back_populates="locations")
