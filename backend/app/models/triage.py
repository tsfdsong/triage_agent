# -*- coding: utf-8 -*-
"""
分诊数据模型
"""

from datetime import datetime
from typing import Optional, List
from enum import Enum
from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, ForeignKey, Boolean, Float, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class TriagePriority(str, Enum):
    """分诊优先级枚举"""
    P1 = "P1"  # 危重症 - 立即人工介入
    P2 = "P2"  # 疑难症状 - AI多选+患者确认
    P3 = "P3"  # 标准症状 - 完全自动化
    P4 = "P4"  # 简单症状 - 完全自动化


class TriageStatus(str, Enum):
    """分诊状态枚举"""
    PENDING = "pending"          # 等待处理
    QUESTIONING = "questioning"  # 问诊中
    ANALYZING = "analyzing"      # AI分析中
    WAITING_CONFIRM = "waiting_confirm"  # 等待患者确认
    CONFIRMED = "confirmed"      # 已确认
    EMERGENCY = "emergency"      # 紧急处理
    COMPLETED = "completed"      # 已完成
    CANCELLED = "cancelled"      # 已取消


class TriageSession(Base):
    """分诊会话表"""
    
    __tablename__ = "triage_sessions"
    
    id = Column(String(64), primary_key=True, comment="会话ID")
    patient_id = Column(String(64), ForeignKey("patients.id"), nullable=False, comment="患者ID")
    
    # 分诊状态
    status = Column(SQLEnum(TriageStatus), default=TriageStatus.PENDING, comment="分诊状态")
    priority = Column(SQLEnum(TriagePriority), nullable=True, comment="分诊优先级")
    
    # 主诉信息
    chief_complaint = Column(Text, nullable=True, comment="主诉")
    symptoms = Column(JSON, nullable=True, comment="结构化症状")
    # 格式: [{"name": "发热", "duration": "3天", "severity": "中等"}, ...]
    
    # 生命体征
    vital_signs = Column(JSON, nullable=True, comment="生命体征")
    
    # AI分析结果
    complexity_score = Column(Float, nullable=True, comment="复杂度评分(0-1)")
    ai_reasoning = Column(Text, nullable=True, comment="AI推理过程")
    
    # 时间记录
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    completed_at = Column(DateTime, nullable=True, comment="完成时间")
    
    # 响应时间统计
    first_response_ms = Column(Integer, nullable=True, comment="首次响应耗时(ms)")
    total_duration_ms = Column(Integer, nullable=True, comment="总耗时(ms)")
    
    # 设备信息
    device_fingerprint = Column(String(256), nullable=True, comment="设备指纹")
    ip_address = Column(String(50), nullable=True, comment="IP地址")
    user_agent = Column(String(512), nullable=True, comment="User-Agent")
    
    # 关联
    patient = relationship("Patient", back_populates="triage_sessions")
    results = relationship("TriageResult", back_populates="session")
    messages = relationship("TriageMessage", back_populates="session")
    
    def __repr__(self):
        return f"<TriageSession(id={self.id}, status={self.status})>"


class TriageResult(Base):
    """分诊结果表"""
    
    __tablename__ = "triage_results"
    
    id = Column(String(64), primary_key=True, comment="结果ID")
    session_id = Column(String(64), ForeignKey("triage_sessions.id"), nullable=False, comment="会话ID")
    
    # 分诊结果
    priority = Column(SQLEnum(TriagePriority), nullable=False, comment="分诊优先级")
    is_critical = Column(Boolean, default=False, comment="是否危重")
    
    # 推荐科室列表
    recommendations = Column(JSON, nullable=True, comment="推荐科室列表")
    # 格式: [{"department": "神经内科", "confidence": 0.68, "reasoning": "..."}, ...]
    
    # 患者选择
    selected_department = Column(String(100), nullable=True, comment="患者选择的科室")
    selected_doctor = Column(String(100), nullable=True, comment="患者选择的医生")
    
    # 确认信息
    patient_confirmed = Column(Boolean, default=False, comment="患者是否确认")
    confirm_checkboxes = Column(JSON, nullable=True, comment="确认勾选项")
    confirmed_at = Column(DateTime, nullable=True, comment="确认时间")
    
    # 风险提示
    risk_assessment = Column(JSON, nullable=True, comment="风险评估")
    warning_signs = Column(JSON, nullable=True, comment="预警信号")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 关联
    session = relationship("TriageSession", back_populates="results")
    
    def __repr__(self):
        return f"<TriageResult(id={self.id}, priority={self.priority})>"


class DepartmentRecommendation(Base):
    """科室推荐详情表"""
    
    __tablename__ = "department_recommendations"
    
    id = Column(String(64), primary_key=True, comment="推荐ID")
    result_id = Column(String(64), ForeignKey("triage_results.id"), nullable=False, comment="结果ID")
    
    # 科室信息
    department_code = Column(String(50), nullable=False, comment="科室编码")
    department_name = Column(String(100), nullable=False, comment="科室名称")
    
    # 推荐信息
    confidence = Column(Float, nullable=False, comment="置信度(0-1)")
    rank = Column(Integer, nullable=False, comment="推荐排名")
    reasoning = Column(Text, nullable=True, comment="推荐理由")
    
    # 匹配的症状
    matched_symptoms = Column(JSON, nullable=True, comment="匹配的症状")
    
    # 知识库引用
    knowledge_refs = Column(JSON, nullable=True, comment="知识库引用")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    def __repr__(self):
        return f"<DepartmentRecommendation(department={self.department_name}, confidence={self.confidence})>"


class TriageMessage(Base):
    """分诊对话消息表"""
    
    __tablename__ = "triage_messages"
    
    id = Column(String(64), primary_key=True, comment="消息ID")
    session_id = Column(String(64), ForeignKey("triage_sessions.id"), nullable=False, comment="会话ID")
    
    # 消息内容
    role = Column(String(20), nullable=False, comment="角色(user/assistant/system)")
    content = Column(Text, nullable=False, comment="消息内容")
    
    # 消息类型
    message_type = Column(String(50), default="text", comment="消息类型")
    # 类型: text, question, recommendation, confirmation, emergency_alert
    
    # 附加数据
    metadata = Column(JSON, nullable=True, comment="元数据")
    
    # 时间
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 关联
    session = relationship("TriageSession", back_populates="messages")
    
    def __repr__(self):
        return f"<TriageMessage(id={self.id}, role={self.role})>"


# 科室信息表
class Department(Base):
    """科室信息表"""
    
    __tablename__ = "departments"
    
    id = Column(String(50), primary_key=True, comment="科室ID")
    code = Column(String(50), unique=True, nullable=False, comment="科室编码")
    name = Column(String(100), nullable=False, comment="科室名称")
    
    # 分类
    category = Column(String(50), nullable=True, comment="科室分类(内科/外科/专科等)")
    parent_id = Column(String(50), nullable=True, comment="父级科室ID")
    
    # 描述
    description = Column(Text, nullable=True, comment="科室描述")
    common_symptoms = Column(JSON, nullable=True, comment="常见症状")
    
    # 关联科室(用于降级推荐)
    related_departments = Column(JSON, nullable=True, comment="关联科室")
    
    # 状态
    is_active = Column(Boolean, default=True, comment="是否启用")
    has_emergency = Column(Boolean, default=False, comment="是否有急诊")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    def __repr__(self):
        return f"<Department(code={self.code}, name={self.name})>"
