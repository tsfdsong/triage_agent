# -*- coding: utf-8 -*-
"""
Pydantic Schema 定义
用于API请求和响应的数据验证
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from pydantic import BaseModel, Field


# ==================== 枚举类型 ====================

class TriagePriority(str, Enum):
    """分诊优先级"""
    P1 = "P1"  # 危重症
    P2 = "P2"  # 疑难症状
    P3 = "P3"  # 标准症状
    P4 = "P4"  # 简单症状


class TriageStatus(str, Enum):
    """分诊状态"""
    PENDING = "pending"
    QUESTIONING = "questioning"
    ANALYZING = "analyzing"
    WAITING_CONFIRM = "waiting_confirm"
    CONFIRMED = "confirmed"
    EMERGENCY = "emergency"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


# ==================== 基础模型 ====================

class VitalSignsInput(BaseModel):
    """生命体征输入"""
    blood_pressure_sys: Optional[int] = Field(None, description="收缩压", ge=50, le=250)
    blood_pressure_dia: Optional[int] = Field(None, description="舒张压", ge=30, le=150)
    heart_rate: Optional[int] = Field(None, description="心率", ge=30, le=200)
    temperature: Optional[float] = Field(None, description="体温", ge=35.0, le=42.0)
    spo2: Optional[int] = Field(None, description="血氧饱和度", ge=50, le=100)
    respiratory_rate: Optional[int] = Field(None, description="呼吸频率", ge=8, le=40)


class SymptomInput(BaseModel):
    """症状输入"""
    name: str = Field(..., description="症状名称")
    duration: Optional[str] = Field(None, description="持续时间")
    severity: Optional[str] = Field(None, description="严重程度: 轻度/中度/重度")
    description: Optional[str] = Field(None, description="详细描述")


class DeviceInfo(BaseModel):
    """设备信息"""
    fingerprint: Optional[str] = Field(None, description="设备指纹")
    user_agent: Optional[str] = Field(None, description="User-Agent")
    ip_address: Optional[str] = Field(None, description="IP地址")


# ==================== 请求模型 ====================

class TriageStartRequest(BaseModel):
    """开始分诊请求"""
    patient_id: str = Field(..., description="患者ID")
    chief_complaint: str = Field(..., description="主诉", min_length=2, max_length=500)
    vital_signs: Optional[VitalSignsInput] = Field(None, description="生命体征")
    device_info: Optional[DeviceInfo] = Field(None, description="设备信息")


class TriageMessageRequest(BaseModel):
    """分诊消息请求"""
    session_id: str = Field(..., description="会话ID")
    message: str = Field(..., description="消息内容", min_length=1, max_length=1000)


class DepartmentSelectRequest(BaseModel):
    """科室选择请求"""
    session_id: str = Field(..., description="会话ID")
    department_code: str = Field(..., description="科室编码")
    doctor_id: Optional[str] = Field(None, description="医生ID")


class TriageConfirmRequest(BaseModel):
    """分诊确认请求"""
    session_id: str = Field(..., description="会话ID")
    checkboxes: List[bool] = Field(..., description="确认勾选项", min_length=3, max_length=5)
    selected_department: str = Field(..., description="选择的科室")
    selected_doctor: Optional[str] = Field(None, description="选择的医生")
    device_info: Optional[DeviceInfo] = Field(None, description="设备信息")


class RegistrationRequest(BaseModel):
    """挂号请求"""
    session_id: str = Field(..., description="分诊会话ID")
    patient_id: str = Field(..., description="患者ID")
    department_code: str = Field(..., description="科室编码")
    doctor_id: Optional[str] = Field(None, description="医生ID")
    visit_date: Optional[datetime] = Field(None, description="就诊日期")
    time_slot: Optional[str] = Field(None, description="时间段")


# ==================== 响应模型 ====================

class DepartmentRecommendation(BaseModel):
    """科室推荐"""
    department_code: str = Field(..., description="科室编码")
    department_name: str = Field(..., description="科室名称")
    confidence: float = Field(..., description="置信度", ge=0, le=1)
    reasoning: str = Field(..., description="推荐理由")
    matched_symptoms: List[str] = Field(default=[], description="匹配的症状")
    rank: int = Field(..., description="推荐排名")


class RiskAssessment(BaseModel):
    """风险评估"""
    level: str = Field(..., description="风险等级: low/medium/high/critical")
    warning_signs: List[str] = Field(default=[], description="预警信号")
    guidance: str = Field(..., description="指导建议")


class TriageResultResponse(BaseModel):
    """分诊结果响应"""
    session_id: str = Field(..., description="会话ID")
    priority: TriagePriority = Field(..., description="分诊优先级")
    status: TriageStatus = Field(..., description="分诊状态")
    is_critical: bool = Field(False, description="是否危重")
    
    # 推荐结果
    recommendations: List[DepartmentRecommendation] = Field(default=[], description="科室推荐列表")
    primary_recommendation: Optional[DepartmentRecommendation] = Field(None, description="首选推荐")
    
    # AI分析
    ai_reasoning: Optional[str] = Field(None, description="AI推理说明")
    complexity_score: Optional[float] = Field(None, description="复杂度评分")
    
    # 风险评估
    risk_assessment: Optional[RiskAssessment] = Field(None, description="风险评估")
    
    # 需要患者操作
    requires_confirmation: bool = Field(False, description="是否需要患者确认")
    confirmation_items: List[str] = Field(default=[], description="确认项内容")
    
    # 时间信息
    response_time_ms: Optional[int] = Field(None, description="响应时间(ms)")
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class TriageMessageResponse(BaseModel):
    """分诊消息响应"""
    session_id: str = Field(..., description="会话ID")
    message_id: str = Field(..., description="消息ID")
    role: str = Field(..., description="角色: assistant")
    content: str = Field(..., description="消息内容")
    message_type: str = Field("text", description="消息类型")
    
    # 如果是问题类型
    options: Optional[List[str]] = Field(None, description="选项列表")
    
    # 附加数据
    metadata: Optional[Dict[str, Any]] = Field(None, description="元数据")
    
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class EmergencyAlertResponse(BaseModel):
    """紧急警报响应"""
    session_id: str = Field(..., description="会话ID")
    alert_type: str = Field("P1_CRITICAL", description="警报类型")
    message: str = Field(..., description="警报消息")
    action_required: str = Field(..., description="需要的行动")
    
    # 触发原因
    trigger_reasons: List[str] = Field(default=[], description="触发原因")
    
    # 导航信息
    emergency_location: Optional[str] = Field(None, description="急诊位置")
    navigation_url: Optional[str] = Field(None, description="导航链接")
    
    # 通知状态
    nurse_notified: bool = Field(False, description="是否已通知护士")
    emergency_team_notified: bool = Field(False, description="是否已通知急救组")
    
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class RegistrationResultResponse(BaseModel):
    """挂号结果响应"""
    success: bool = Field(..., description="是否成功")
    order_id: Optional[str] = Field(None, description="订单ID")
    
    # 挂号信息
    department_name: Optional[str] = Field(None, description="科室名称")
    doctor_name: Optional[str] = Field(None, description="医生姓名")
    visit_date: Optional[datetime] = Field(None, description="就诊日期")
    time_slot: Optional[str] = Field(None, description="时间段")
    queue_number: Optional[int] = Field(None, description="排队号")
    
    # 费用
    fee: Optional[float] = Field(None, description="挂号费")
    payment_status: Optional[str] = Field(None, description="支付状态")
    
    # 失败信息
    error_code: Optional[str] = Field(None, description="错误代码")
    error_message: Optional[str] = Field(None, description="错误信息")
    
    # 降级选项
    alternatives: Optional[List[Dict[str, Any]]] = Field(None, description="备选方案")
    
    created_at: datetime = Field(default_factory=datetime.utcnow, description="创建时间")


class HealthCheckResponse(BaseModel):
    """健康检查响应"""
    status: str = Field(..., description="服务状态")
    version: str = Field(..., description="版本号")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="时间戳")
    components: Dict[str, str] = Field(default={}, description="组件状态")
