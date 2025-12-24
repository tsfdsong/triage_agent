# -*- coding: utf-8 -*-
"""
审计日志和证据链模型
用于法律合规和责任追溯
"""

from datetime import datetime
from typing import Optional
from enum import Enum
from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, ForeignKey, Boolean
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class AuditAction(str, Enum):
    """审计动作枚举"""
    SESSION_START = "session_start"        # 开始分诊
    SYMPTOM_INPUT = "symptom_input"        # 症状输入
    PRIORITY_ASSIGN = "priority_assign"    # 优先级分配
    AI_ANALYSIS = "ai_analysis"            # AI分析
    RECOMMENDATION = "recommendation"       # 给出推荐
    PATIENT_SELECT = "patient_select"      # 患者选择
    PATIENT_CONFIRM = "patient_confirm"    # 患者确认
    EMERGENCY_TRIGGER = "emergency_trigger" # 触发急救
    REGISTRATION = "registration"          # 挂号
    SESSION_COMPLETE = "session_complete"  # 完成分诊


class AuditLog(Base):
    """审计日志表"""
    
    __tablename__ = "audit_logs"
    
    id = Column(String(64), primary_key=True, comment="日志ID")
    session_id = Column(String(64), ForeignKey("triage_sessions.id"), nullable=False, comment="会话ID")
    patient_id = Column(String(64), nullable=True, comment="患者ID")
    
    # 动作信息
    action = Column(String(50), nullable=False, comment="动作类型")
    action_detail = Column(Text, nullable=True, comment="动作详情")
    
    # 数据快照
    before_state = Column(JSON, nullable=True, comment="动作前状态")
    after_state = Column(JSON, nullable=True, comment="动作后状态")
    
    # 关联数据
    related_data = Column(JSON, nullable=True, comment="关联数据")
    
    # 时间和性能
    timestamp = Column(DateTime, default=datetime.utcnow, comment="时间戳")
    duration_ms = Column(Integer, nullable=True, comment="耗时(ms)")
    
    # 来源信息
    source = Column(String(50), nullable=True, comment="来源(user/system/ai)")
    ip_address = Column(String(50), nullable=True, comment="IP地址")
    device_fingerprint = Column(String(256), nullable=True, comment="设备指纹")
    
    # 是否需要长期保存
    is_critical = Column(Boolean, default=False, comment="是否关键记录")
    retention_days = Column(Integer, default=180, comment="保留天数")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, action={self.action})>"


class EvidenceRecord(Base):
    """证据记录表 - 用于法律举证"""
    
    __tablename__ = "evidence_records"
    
    id = Column(String(64), primary_key=True, comment="证据ID")
    session_id = Column(String(64), ForeignKey("triage_sessions.id"), nullable=False, comment="会话ID")
    
    # 证据类型
    evidence_type = Column(String(50), nullable=False, comment="证据类型")
    # 类型: ai_recommendation, patient_confirmation, screenshot, consent
    
    # 证据内容
    content = Column(JSON, nullable=False, comment="证据内容")
    content_hash = Column(String(128), nullable=False, comment="内容哈希(SHA256)")
    
    # AI推荐证据格式:
    # {
    #     "recommendations": [...],
    #     "reasoning": "...",
    #     "confidence_scores": {...}
    # }
    
    # 患者确认证据格式:
    # {
    #     "checkboxes": [true, true, true],
    #     "selected_department": "神经内科",
    #     "click_timestamp": "2025-01-15T10:24:15.234Z",
    #     "consent_version": "v1.3"
    # }
    
    # 界面截图证据
    screenshot_hash = Column(String(128), nullable=True, comment="界面截图哈希")
    screenshot_url = Column(String(512), nullable=True, comment="截图存储URL")
    
    # 签名验证
    signature = Column(String(256), nullable=True, comment="数字签名")
    signed_by = Column(String(100), nullable=True, comment="签名者")
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 法律合规字段
    consent_version = Column(String(20), nullable=True, comment="同意书版本")
    legal_disclaimer_shown = Column(Boolean, default=False, comment="是否展示法律声明")
    
    # 设备和网络信息
    device_info = Column(JSON, nullable=True, comment="设备信息")
    # 格式: {"fingerprint": "...", "user_agent": "...", "ip": "...", "geo": "..."}
    
    def __repr__(self):
        return f"<EvidenceRecord(id={self.id}, type={self.evidence_type})>"


class ConsentRecord(Base):
    """知情同意记录表"""
    
    __tablename__ = "consent_records"
    
    id = Column(String(64), primary_key=True, comment="记录ID")
    session_id = Column(String(64), ForeignKey("triage_sessions.id"), nullable=False, comment="会话ID")
    patient_id = Column(String(64), nullable=False, comment="患者ID")
    
    # 同意类型
    consent_type = Column(String(50), nullable=False, comment="同意类型")
    # 类型: triage_consent(分诊同意), emergency_consent(急救同意), data_consent(数据同意)
    
    # 同意内容
    consent_version = Column(String(20), nullable=False, comment="同意书版本")
    consent_text = Column(Text, nullable=False, comment="同意书内容")
    consent_checkboxes = Column(JSON, nullable=True, comment="勾选项内容")
    # 格式: [{"text": "我已阅读并理解", "checked": true}, ...]
    
    # 确认信息
    is_confirmed = Column(Boolean, default=False, comment="是否确认")
    confirmed_at = Column(DateTime, nullable=True, comment="确认时间")
    
    # 验证信息
    verification_method = Column(String(50), nullable=True, comment="验证方式")
    verification_data = Column(JSON, nullable=True, comment="验证数据")
    # 验证方式: sms_code, face_recognition, id_card
    
    # 设备信息
    device_fingerprint = Column(String(256), nullable=True, comment="设备指纹")
    ip_address = Column(String(50), nullable=True, comment="IP地址")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    expires_at = Column(DateTime, nullable=True, comment="过期时间")
    
    def __repr__(self):
        return f"<ConsentRecord(id={self.id}, type={self.consent_type})>"


class EmergencyNotification(Base):
    """紧急通知记录表"""
    
    __tablename__ = "emergency_notifications"
    
    id = Column(String(64), primary_key=True, comment="通知ID")
    session_id = Column(String(64), ForeignKey("triage_sessions.id"), nullable=False, comment="会话ID")
    patient_id = Column(String(64), nullable=False, comment="患者ID")
    
    # 紧急原因
    trigger_reason = Column(Text, nullable=False, comment="触发原因")
    trigger_rules = Column(JSON, nullable=True, comment="触发的规则")
    
    # 通知信息
    notification_type = Column(String(50), nullable=False, comment="通知类型")
    # 类型: nurse_station, emergency_team, sms, app_push, voice_broadcast
    
    recipients = Column(JSON, nullable=True, comment="接收者列表")
    notification_content = Column(Text, nullable=True, comment="通知内容")
    
    # 发送状态
    sent_at = Column(DateTime, nullable=True, comment="发送时间")
    delivered_at = Column(DateTime, nullable=True, comment="送达时间")
    acknowledged_at = Column(DateTime, nullable=True, comment="确认时间")
    acknowledged_by = Column(String(100), nullable=True, comment="确认人")
    
    # 响应时间统计
    response_time_ms = Column(Integer, nullable=True, comment="响应时间(ms)")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    def __repr__(self):
        return f"<EmergencyNotification(id={self.id}, type={self.notification_type})>"
