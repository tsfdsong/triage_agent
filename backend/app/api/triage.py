# -*- coding: utf-8 -*-
"""
分诊API路由
提供分诊相关的RESTful接口
"""

from fastapi import APIRouter, HTTPException, Request, BackgroundTasks
from typing import Optional
import uuid
from datetime import datetime
from loguru import logger

from ..schemas import (
    TriageStartRequest,
    TriageMessageRequest,
    DepartmentSelectRequest,
    TriageConfirmRequest,
    TriageResultResponse,
    TriageMessageResponse,
    EmergencyAlertResponse,
    DepartmentRecommendation,
    RiskAssessment,
)
from ..agents import run_triage, TriageState
from ..utils import EvidenceBuilder

router = APIRouter()


# 存储会话状态(实际项目中应使用Redis)
session_store: dict = {}


@router.post("/start", response_model=TriageResultResponse, summary="开始分诊")
async def start_triage(
    request: TriageStartRequest,
    background_tasks: BackgroundTasks,
    http_request: Request,
):
    """
    开始分诊流程
    
    根据患者主诉和生命体征进行智能分诊:
    - P1危重: 立即返回紧急警报
    - P2疑难: 返回多个候选科室供选择
    - P3/P4标准: 返回单一推荐等待确认
    """
    # 生成会话ID
    session_id = str(uuid.uuid4())
    
    # 获取设备信息
    device_info = None
    if request.device_info:
        device_info = request.device_info.model_dump()
    else:
        device_info = {
            "ip_address": http_request.client.host if http_request.client else None,
            "user_agent": http_request.headers.get("user-agent"),
        }
    
    # 生命体征转换
    vital_signs = None
    if request.vital_signs:
        vital_signs = request.vital_signs.model_dump(exclude_none=True)
    
    logger.info(f"开始分诊: session_id={session_id}, patient_id={request.patient_id}")
    
    try:
        # 运行分诊流程
        final_state = await run_triage(
            session_id=session_id,
            patient_id=request.patient_id,
            chief_complaint=request.chief_complaint,
            vital_signs=vital_signs,
            patient_info=None,  # 可以从数据库获取
            device_info=device_info,
        )
        
        # 存储会话状态
        session_store[session_id] = final_state
        
        # 构建响应
        response = _build_triage_response(session_id, final_state)
        
        # 如果是紧急情况，后台发送通知
        if final_state.get("is_critical"):
            background_tasks.add_task(
                _send_emergency_notification,
                session_id,
                request.patient_id,
                final_state.get("critical_reason", ""),
            )
        
        return response
        
    except Exception as e:
        logger.error(f"分诊失败: {e}")
        raise HTTPException(status_code=500, detail=f"分诊处理失败: {str(e)}")


@router.post("/message", response_model=TriageMessageResponse, summary="发送消息")
async def send_message(request: TriageMessageRequest):
    """
    在分诊过程中发送消息(回答问诊问题)
    """
    session_id = request.session_id
    
    # 获取会话状态
    if session_id not in session_store:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    state = session_store[session_id]
    
    # 检查状态是否允许发送消息
    if state.get("status") not in ["questioning", "waiting_confirm"]:
        raise HTTPException(status_code=400, detail="当前状态不允许发送消息")
    
    # 处理消息(简化实现，实际应该重新运行部分流程)
    from ..agents import triage_agent
    
    try:
        updated_state = await triage_agent.process_answer(state, request.message)
        session_store[session_id] = updated_state
        
        # 获取最新的助手消息
        messages = updated_state.get("messages", [])
        last_message = messages[-1] if messages else {}
        
        return TriageMessageResponse(
            session_id=session_id,
            message_id=str(uuid.uuid4()),
            role="assistant",
            content=last_message.get("content", "好的，我已记录您的信息。"),
            message_type=last_message.get("message_type", "text"),
            options=last_message.get("metadata", {}).get("options"),
            metadata=last_message.get("metadata"),
        )
        
    except Exception as e:
        logger.error(f"处理消息失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/select-department", response_model=TriageResultResponse, summary="选择科室")
async def select_department(request: DepartmentSelectRequest):
    """
    P2级分诊时，患者选择科室
    """
    session_id = request.session_id
    
    if session_id not in session_store:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    state = session_store[session_id]
    
    # 验证选择的科室在推荐列表中
    recommendations = state.get("recommendations", [])
    valid_departments = [r.get("department_code") for r in recommendations]
    
    if request.department_code not in valid_departments:
        raise HTTPException(status_code=400, detail="选择的科室不在推荐列表中")
    
    # 更新状态
    selected_rec = next(
        (r for r in recommendations if r.get("department_code") == request.department_code),
        None
    )
    
    state["selected_department"] = request.department_code
    state["selected_doctor"] = request.doctor_id
    state["primary_recommendation"] = selected_rec
    state["status"] = "waiting_confirm"
    
    session_store[session_id] = state
    
    return _build_triage_response(session_id, state)


@router.post("/confirm", response_model=TriageResultResponse, summary="确认分诊")
async def confirm_triage(request: TriageConfirmRequest, http_request: Request):
    """
    患者确认分诊结果
    
    需要完成三重确认:
    1. 我已阅读并理解以上建议
    2. 我了解此建议仅供参考，不构成医疗诊断
    3. 我确认以上信息无误
    """
    session_id = request.session_id
    
    if session_id not in session_store:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    state = session_store[session_id]
    
    # 验证确认项
    confirmation_items = state.get("confirmation_items", [])
    if len(request.checkboxes) < len(confirmation_items):
        raise HTTPException(status_code=400, detail="确认项不完整")
    
    if not all(request.checkboxes):
        raise HTTPException(status_code=400, detail="请勾选所有确认项")
    
    # 获取设备信息
    device_info = {}
    if request.device_info:
        device_info = request.device_info.model_dump()
    else:
        device_info = {
            "ip_address": http_request.client.host if http_request.client else None,
            "user_agent": http_request.headers.get("user-agent"),
        }
    
    # 创建证据记录
    evidence_builder = EvidenceBuilder(session_id)
    evidence_builder.add_patient_confirmation(
        checkboxes=request.checkboxes,
        selected_department=request.selected_department,
        device_info=device_info,
    )
    
    # 更新状态
    state["patient_confirmed"] = True
    state["selected_department"] = request.selected_department
    state["selected_doctor"] = request.selected_doctor
    state["status"] = "confirmed"
    state["evidence_chain"] = evidence_builder.get_evidence_chain()
    
    session_store[session_id] = state
    
    logger.info(f"分诊确认完成: session_id={session_id}, department={request.selected_department}")
    
    return _build_triage_response(session_id, state)


@router.get("/{session_id}", response_model=TriageResultResponse, summary="获取分诊结果")
async def get_triage_result(session_id: str):
    """
    获取指定会话的分诊结果
    """
    if session_id not in session_store:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    state = session_store[session_id]
    return _build_triage_response(session_id, state)


@router.get("/{session_id}/messages", summary="获取对话历史")
async def get_messages(session_id: str):
    """
    获取分诊会话的对话历史
    """
    if session_id not in session_store:
        raise HTTPException(status_code=404, detail="会话不存在")
    
    state = session_store[session_id]
    messages = state.get("messages", [])
    
    return {
        "session_id": session_id,
        "messages": messages,
        "total": len(messages),
    }


def _build_triage_response(session_id: str, state: TriageState) -> TriageResultResponse:
    """构建分诊响应"""
    # 转换推荐列表
    recommendations = []
    for i, rec in enumerate(state.get("recommendations", [])):
        recommendations.append(DepartmentRecommendation(
            department_code=rec.get("department_code", ""),
            department_name=rec.get("department_name", ""),
            confidence=rec.get("confidence", 0),
            reasoning=rec.get("reasoning", ""),
            matched_symptoms=rec.get("matched_symptoms", []),
            rank=i + 1,
        ))
    
    # 首选推荐
    primary = state.get("primary_recommendation")
    primary_recommendation = None
    if primary:
        primary_recommendation = DepartmentRecommendation(
            department_code=primary.get("department_code", ""),
            department_name=primary.get("department_name", ""),
            confidence=primary.get("confidence", 0),
            reasoning=primary.get("reasoning", ""),
            matched_symptoms=primary.get("matched_symptoms", []),
            rank=1,
        )
    
    # 风险评估
    risk = state.get("risk_assessment")
    risk_assessment = None
    if risk:
        risk_assessment = RiskAssessment(
            level=risk.get("level", "low"),
            warning_signs=risk.get("warning_signs", []),
            guidance=risk.get("guidance", ""),
        )
    
    return TriageResultResponse(
        session_id=session_id,
        priority=state.get("priority", "P3"),
        status=state.get("status", "pending"),
        is_critical=state.get("is_critical", False),
        recommendations=recommendations,
        primary_recommendation=primary_recommendation,
        ai_reasoning=state.get("ai_reasoning"),
        complexity_score=state.get("complexity_score"),
        risk_assessment=risk_assessment,
        requires_confirmation=state.get("requires_confirmation", False),
        confirmation_items=state.get("confirmation_items", []),
        response_time_ms=state.get("response_time_ms"),
    )


async def _send_emergency_notification(
    session_id: str,
    patient_id: str,
    reason: str,
):
    """发送紧急通知(后台任务)"""
    logger.warning(f"[紧急通知] session={session_id}, patient={patient_id}, reason={reason}")
    # 实际项目中应该:
    # 1. 推送到护士工作站
    # 2. 发送短信/APP通知
    # 3. 触发语音播报
