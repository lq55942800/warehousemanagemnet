from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func

from app.core.database import Base


class OperationLog(Base):
    """操作日志模型"""
    __tablename__ = "operation_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(50), nullable=False)  # login, create, update, delete, audit, void
    module = Column(String(50), nullable=False)  # auth, warehouse, flower, inbound, outbound, etc.
    detail = Column(Text)  # JSON 格式详情
    ip_address = Column(String(50))
    created_at = Column(DateTime, default=func.now())


class Staff(Base):
    """员工模型"""
    __tablename__ = "staffs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    phone = Column(String(20))
    department = Column(String(50))
    status = Column(String(20), default="在职")  # 在职/离职
    remark = Column(Text)
    created_at = Column(DateTime, default=func.now())
