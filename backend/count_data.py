import sys
sys.path.insert(0, ".")

from sqlalchemy import select, func
from app.core.database import SessionLocal
from app.models.warehouse import Base_ as BaseModel, Greenhouse, Zone, Location
from app.models.flower import FlowerVariety, FlowerBatch
from app.models.order import InboundOrder, OutboundOrder
from app.models.system import Staff

db = SessionLocal()

try:
    print("=" * 60)
    print("数据库数据统计")
    print("=" * 60)
    
    base_count = db.scalar(select(func.count()).select_from(BaseModel.__table__))
    print(f"基地: {base_count} 条")
    
    greenhouse_count = db.scalar(select(func.count()).select_from(Greenhouse.__table__))
    print(f"温室: {greenhouse_count} 条")
    
    zone_count = db.scalar(select(func.count()).select_from(Zone.__table__))
    print(f"区域: {zone_count} 条")
    
    location_count = db.scalar(select(func.count()).select_from(Location.__table__))
    print(f"库位: {location_count} 条")
    
    variety_count = db.scalar(select(func.count()).select_from(FlowerVariety.__table__))
    print(f"花卉品种: {variety_count} 条")
    
    batch_count = db.scalar(select(func.count()).select_from(FlowerBatch.__table__))
    print(f"花卉批次: {batch_count} 条")
    
    staff_count = db.scalar(select(func.count()).select_from(Staff.__table__))
    print(f"员工: {staff_count} 条")
    
    inbound_count = db.scalar(select(func.count()).select_from(InboundOrder.__table__))
    print(f"入库单: {inbound_count} 条")
    
    outbound_count = db.scalar(select(func.count()).select_from(OutboundOrder.__table__))
    print(f"出库单: {outbound_count} 条")
    
    print("=" * 60)
finally:
    db.close()
