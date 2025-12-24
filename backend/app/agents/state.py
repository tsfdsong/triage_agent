# -*- coding: utf-8 -*-
"""
LangGraph 状态定义
定义分诊流程中的状态结构
"""

from typing import Optional, List, Dict, Any, TypedDict, Annotated
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
import operator


class TriagePriority(str, Enum):
    """分诊优先级"""
    P1 = "P1"  # 危重症 - 立即人工介入
    P2 = "P2"  # 疑难症状 - AI多选+患者确认
    P3 = "P3"  # 标准症状 - 完全自动化
    P4 = "P4"  # 简单症状 - 完全自动化


class TriageStatus(str, Enum):
    """分诊状态"""
    INIT = "init"                    # 初始化
    CRITICAL_CHECK = "critical_check"  # 危重症检查
    STANDARD_MATCH = "standard_match"  # 标准症状匹配
    QUESTIONING = "questioning"       # 问诊中
    KNOWLEDGE_SEARCH = "knowledge_search"  # 知识检索
    DIAGNOSIS = "diagnosis"           # 鉴别诊断
    ARBITRATION = "arbitration"       # 仲裁
    WAITING_CONFIRM = "waiting_confirm"  # 等待确认
    EMERGENCY = "emergency"           # 紧急处理
    COMPLETED = "completed"           # 完成
    ERROR = "error"                   # 错误


@dataclass
class Symptom:
    """症状结构"""
    name: str                           # 症状名称
    duration: Optional[str] = None      # 持续时间
    severity: Optional[str] = None      # 严重程度
    description: Optional[str] = None   # 详细描述


@dataclass
class VitalSigns:
    """生命体征"""
    blood_pressure_sys: Optional[int] = None   # 收缩压
    blood_pressure_dia: Optional[int] = None   # 舒张压
    heart_rate: Optional[int] = None           # 心率
    temperature: Optional[float] = None        # 体温
    spo2: Optional[int] = None                 # 血氧饱和度
    respiratory_rate: Optional[int] = None     # 呼吸频率


@dataclass
class DepartmentRecommendation:
    """科室推荐"""
    department_code: str                       # 科室编码
    department_name: str                       # 科室名称
    confidence: float                          # 置信度 (0-1)
    reasoning: str                             # 推荐理由
    matched_symptoms: List[str] = field(default_factory=list)  # 匹配的症状
    knowledge_refs: List[str] = field(default_factory=list)    # 知识库引用


@dataclass
class RiskAssessment:
    """风险评估"""
    level: str                                 # 风险等级: low/medium/high/critical
    warning_signs: List[str] = field(default_factory=list)  # 预警信号
    guidance: str = ""                         # 指导建议


@dataclass
class Message:
    """对话消息"""
    role: str                                  # user/assistant/system
    content: str                               # 消息内容
    message_type: str = "text"                 # 消息类型
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: Dict[str, Any] = field(default_factory=dict)


class TriageState(TypedDict, total=False):
    """
    分诊流程状态
    这是LangGraph流转过程中的核心状态
    """
    
    # ========== 会话信息 ==========
    session_id: str                            # 会话ID
    patient_id: str                            # 患者ID
    
    # ========== 输入信息 ==========
    chief_complaint: str                       # 主诉原文
    vital_signs: Optional[Dict[str, Any]]      # 生命体征
    patient_info: Optional[Dict[str, Any]]     # 患者基本信息(年龄、性别等)
    device_info: Optional[Dict[str, Any]]      # 设备信息
    
    # ========== 处理状态 ==========
    status: str                                # 当前状态
    priority: Optional[str]                    # 分诊优先级
    
    # ========== 规则匹配结果 ==========
    is_critical: bool                          # 是否危重
    critical_rule_id: Optional[str]            # 命中的危重规则ID
    critical_reason: Optional[str]             # 危重原因
    
    standard_matched: bool                     # 是否匹配标准症状
    standard_rule_id: Optional[str]            # 命中的标准规则ID
    
    # ========== AI分析结果 ==========
    structured_symptoms: List[Dict[str, Any]]  # 结构化症状
    complexity_score: float                    # 复杂度评分 (0-1)
    complexity_reasoning: str                  # 复杂度评估说明
    
    # ========== 知识检索结果 ==========
    knowledge_results: List[Dict[str, Any]]    # 知识库检索结果
    patient_history: List[Dict[str, Any]]      # 患者历史病历
    
    # ========== 诊断结果 ==========
    recommendations: List[Dict[str, Any]]      # 科室推荐列表
    primary_recommendation: Optional[Dict[str, Any]]  # 首选推荐
    ai_reasoning: str                          # AI推理说明
    
    # ========== 仲裁结果 ==========
    arbitration_needed: bool                   # 是否需要仲裁
    arbitration_result: Optional[Dict[str, Any]]  # 仲裁结果
    conflict_analysis: Optional[Dict[str, Any]]   # 冲突分析
    
    # ========== 风险评估 ==========
    risk_assessment: Optional[Dict[str, Any]]  # 风险评估结果
    warning_signs: List[str]                   # 预警信号
    
    # ========== 对话历史 ==========
    messages: Annotated[List[Dict[str, Any]], operator.add]  # 对话消息(累加)
    current_question: Optional[str]            # 当前问题
    question_count: int                        # 问诊次数
    
    # ========== 确认信息 ==========
    requires_confirmation: bool                # 是否需要患者确认
    confirmation_items: List[str]              # 确认项
    patient_confirmed: bool                    # 患者是否已确认
    selected_department: Optional[str]         # 患者选择的科室
    selected_doctor: Optional[str]             # 患者选择的医生
    
    # ========== 性能指标 ==========
    start_time: float                          # 开始时间戳
    response_time_ms: int                      # 响应时间(毫秒)
    llm_call_count: int                        # LLM调用次数
    cache_hit: bool                            # 是否命中缓存
    
    # ========== 错误信息 ==========
    error: Optional[str]                       # 错误信息
    error_code: Optional[str]                  # 错误代码


def create_initial_state(
    session_id: str,
    patient_id: str,
    chief_complaint: str,
    vital_signs: Optional[Dict[str, Any]] = None,
    patient_info: Optional[Dict[str, Any]] = None,
    device_info: Optional[Dict[str, Any]] = None,
) -> TriageState:
    """
    创建初始状态
    
    Args:
        session_id: 会话ID
        patient_id: 患者ID
        chief_complaint: 主诉
        vital_signs: 生命体征
        patient_info: 患者信息
        device_info: 设备信息
        
    Returns:
        TriageState: 初始化的状态
    """
    import time
    
    return TriageState(
        # 会话信息
        session_id=session_id,
        patient_id=patient_id,
        
        # 输入信息
        chief_complaint=chief_complaint,
        vital_signs=vital_signs,
        patient_info=patient_info,
        device_info=device_info,
        
        # 处理状态
        status=TriageStatus.INIT.value,
        priority=None,
        
        # 规则匹配
        is_critical=False,
        critical_rule_id=None,
        critical_reason=None,
        standard_matched=False,
        standard_rule_id=None,
        
        # AI分析
        structured_symptoms=[],
        complexity_score=0.0,
        complexity_reasoning="",
        
        # 知识检索
        knowledge_results=[],
        patient_history=[],
        
        # 诊断结果
        recommendations=[],
        primary_recommendation=None,
        ai_reasoning="",
        
        # 仲裁
        arbitration_needed=False,
        arbitration_result=None,
        conflict_analysis=None,
        
        # 风险评估
        risk_assessment=None,
        warning_signs=[],
        
        # 对话
        messages=[{
            "role": "user",
            "content": chief_complaint,
            "message_type": "chief_complaint",
            "timestamp": datetime.utcnow().isoformat()
        }],
        current_question=None,
        question_count=0,
        
        # 确认
        requires_confirmation=False,
        confirmation_items=[],
        patient_confirmed=False,
        selected_department=None,
        selected_doctor=None,
        
        # 性能
        start_time=time.time(),
        response_time_ms=0,
        llm_call_count=0,
        cache_hit=False,
        
        # 错误
        error=None,
        error_code=None,
    )
