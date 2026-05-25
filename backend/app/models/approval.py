from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text, func
from sqlalchemy.orm import relationship

from app.core.database import Base


class ApprovalChain(Base):
    __tablename__ = "approval_chains"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    order_type = Column(String(20), nullable=False, index=True)
    is_active = Column(Boolean, default=False)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    steps = relationship("ApprovalChainStep", back_populates="chain", cascade="all, delete-orphan", order_by="ApprovalChainStep.step_no")


class ApprovalChainStep(Base):
    __tablename__ = "approval_chain_steps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    chain_id = Column(Integer, ForeignKey("approval_chains.id"), nullable=False, index=True)
    step_no = Column(Integer, nullable=False)
    step_name = Column(String(50), nullable=False)
    approver_type = Column(String(20), nullable=False)
    approver_id = Column(Integer, nullable=False)
    created_at = Column(DateTime, default=func.now())

    chain = relationship("ApprovalChain", back_populates="steps")


class ApprovalInstance(Base):
    __tablename__ = "approval_instances"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_type = Column(String(20), nullable=False, index=True)
    order_id = Column(Integer, nullable=False, index=True)
    chain_id = Column(Integer, ForeignKey("approval_chains.id"), nullable=False)
    current_step = Column(Integer, default=0)
    total_steps = Column(Integer, nullable=False)
    status = Column(String(20), default="审批中", index=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    instance_steps = relationship("ApprovalInstanceStep", back_populates="instance", cascade="all, delete-orphan", order_by="ApprovalInstanceStep.step_no")


class ApprovalInstanceStep(Base):
    __tablename__ = "approval_instance_steps"

    id = Column(Integer, primary_key=True, autoincrement=True)
    instance_id = Column(Integer, ForeignKey("approval_instances.id"), nullable=False, index=True)
    step_no = Column(Integer, nullable=False)
    step_name = Column(String(50), nullable=False)
    approver_type = Column(String(20), nullable=False)
    approver_id = Column(Integer, nullable=False)
    status = Column(String(20), default="待审批")
    approver_user_id = Column(Integer, nullable=True)
    approved_at = Column(DateTime, nullable=True)

    instance = relationship("ApprovalInstance", back_populates="instance_steps")
