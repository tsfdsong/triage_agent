# -*- coding: utf-8 -*-
"""
挂号API路由
提供挂号相关的RESTful接口
"""

from fastapi import APIRouter, HTTPException
from typing import Optional, List
from datetime import datetime, timedelta
import uuid
from loguru import logger

from ..schemas import RegistrationRequest, RegistrationResultResponse

router = APIRouter()


# 模拟号源数据
MOCK_SCHEDULES = {
    "respiratory": {
        "name": "呼吸内科",
        "doctors": [
            {"id": "d001", "name": "李主任", "title": "主任医师", "fee": 30},
            {"id": "d002", "name": "王医生", "title": "副主任医师", "fee": 20},
        ],
        "time_slots": ["08:00-09:00", "09:00-10:00", "10:00-11:00", "14:00-15:00", "15:00-16:00"],
    },
    "neurology": {
        "name": "神经内科",
        "doctors": [
            {"id": "d003", "name": "张主任", "title": "主任医师", "fee": 35},
            {"id": "d004", "name": "刘医生", "title": "主治医师", "fee": 15},
        ],
        "time_slots": ["08:30-09:30", "09:30-10:30", "14:00-15:00"],
    },
    "cardiology": {
        "name": "心内科",
        "doctors": [
            {"id": "d005", "name": "陈主任", "title": "主任医师", "fee": 40},
        ],
        "time_slots": ["09:00-10:00", "10:00-11:00", "14:30-15:30"],
    },
    "gastroenterology": {
        "name": "消化内科",
        "doctors": [
            {"id": "d006", "name": "赵医生", "title": "副主任医师", "fee": 25},
            {"id": "d007", "name": "孙医生", "title": "主治医师", "fee": 15},
        ],
        "time_slots": ["08:00-09:00", "09:00-10:00", "14:00-15:00", "15:00-16:00"],
    },
    "dermatology": {
        "name": "皮肤科",
        "doctors": [
            {"id": "d008", "name": "周医生", "title": "主治医师", "fee": 15},
        ],
        "time_slots": ["09:00-10:00", "10:00-11:00", "14:00-15:00"],
    },
    "ent": {
        "name": "耳鼻喉科",
        "doctors": [
            {"id": "d009", "name": "吴医生", "title": "副主任医师", "fee": 20},
        ],
        "time_slots": ["08:30-09:30", "09:30-10:30", "14:30-15:30"],
    },
    "emergency": {
        "name": "急诊科",
        "doctors": [
            {"id": "d010", "name": "急诊值班", "title": "急诊医师", "fee": 10},
        ],
        "time_slots": ["全天24小时"],
    },
}

# 科室关联表(用于降级推荐)
RELATED_DEPARTMENTS = {
    "cardiology": ["respiratory", "emergency"],
    "neurology": ["ent", "emergency"],
    "respiratory": ["ent", "emergency"],
    "gastroenterology": ["emergency"],
}


@router.post("/create", response_model=RegistrationResultResponse, summary="创建挂号")
async def create_registration(request: RegistrationRequest):
    """
    创建挂号订单
    
    挂号流程:
    1. 验证分诊会话
    2. 检查号源
    3. 锁定号源
    4. 创建订单
    """
    logger.info(f"创建挂号: session={request.session_id}, dept={request.department_code}")
    
    # 验证科室
    if request.department_code not in MOCK_SCHEDULES:
        raise HTTPException(status_code=400, detail="无效的科室编码")
    
    dept_info = MOCK_SCHEDULES[request.department_code]
    
    # 查找医生
    doctor = None
    if request.doctor_id:
        doctor = next(
            (d for d in dept_info["doctors"] if d["id"] == request.doctor_id),
            None
        )
    else:
        # 默认选择第一个医生
        doctor = dept_info["doctors"][0] if dept_info["doctors"] else None
    
    if not doctor:
        raise HTTPException(status_code=400, detail="指定的医生不存在")
    
    # 选择时间段
    time_slots = dept_info.get("time_slots", [])
    selected_slot = request.time_slot if request.time_slot in time_slots else (time_slots[0] if time_slots else "待定")
    
    # 模拟检查号源(实际应查询数据库)
    available = _check_availability(request.department_code, doctor["id"], selected_slot)
    
    if not available:
        # 号源不足，尝试降级
        alternatives = await _get_alternatives(request.department_code, request.patient_id)
        
        return RegistrationResultResponse(
            success=False,
            error_code="NO_AVAILABLE_SLOT",
            error_message="该时段号源已满",
            alternatives=alternatives,
        )
    
    # 创建订单
    order_id = f"REG{datetime.now().strftime('%Y%m%d%H%M%S')}{uuid.uuid4().hex[:6].upper()}"
    visit_date = request.visit_date or datetime.now()
    queue_number = _generate_queue_number(request.department_code)
    
    logger.info(f"挂号成功: order_id={order_id}, queue={queue_number}")
    
    return RegistrationResultResponse(
        success=True,
        order_id=order_id,
        department_name=dept_info["name"],
        doctor_name=doctor["name"],
        visit_date=visit_date,
        time_slot=selected_slot,
        queue_number=queue_number,
        fee=doctor["fee"],
        payment_status="pending",
    )


@router.get("/departments", summary="获取科室列表")
async def get_departments():
    """
    获取所有可挂号的科室列表
    """
    departments = []
    for code, info in MOCK_SCHEDULES.items():
        departments.append({
            "code": code,
            "name": info["name"],
            "doctor_count": len(info["doctors"]),
            "has_available": True,  # 模拟数据
        })
    
    return {"departments": departments}


@router.get("/departments/{department_code}/doctors", summary="获取科室医生列表")
async def get_doctors(department_code: str):
    """
    获取指定科室的医生列表及排班信息
    """
    if department_code not in MOCK_SCHEDULES:
        raise HTTPException(status_code=404, detail="科室不存在")
    
    dept_info = MOCK_SCHEDULES[department_code]
    
    doctors = []
    for doctor in dept_info["doctors"]:
        doctors.append({
            **doctor,
            "available_slots": dept_info["time_slots"],
            "remaining_slots": 5,  # 模拟剩余号源
        })
    
    return {
        "department_code": department_code,
        "department_name": dept_info["name"],
        "doctors": doctors,
    }


@router.get("/orders/{order_id}", summary="获取挂号订单详情")
async def get_order(order_id: str):
    """
    获取挂号订单详情
    """
    # 模拟数据
    return {
        "order_id": order_id,
        "status": "confirmed",
        "department_name": "呼吸内科",
        "doctor_name": "李主任",
        "visit_date": datetime.now().isoformat(),
        "time_slot": "14:00-15:00",
        "queue_number": 15,
        "fee": 30,
        "payment_status": "paid",
    }


@router.post("/orders/{order_id}/cancel", summary="取消挂号")
async def cancel_order(order_id: str):
    """
    取消挂号订单
    """
    logger.info(f"取消挂号: order_id={order_id}")
    
    return {
        "success": True,
        "order_id": order_id,
        "refund_status": "processing",
        "message": "订单已取消，退款将在1-3个工作日内到账",
    }


def _check_availability(department_code: str, doctor_id: str, time_slot: str) -> bool:
    """检查号源是否可用"""
    # 模拟：80%概率有号
    import random
    return random.random() > 0.2


def _generate_queue_number(department_code: str) -> int:
    """生成排队号"""
    import random
    return random.randint(1, 50)


async def _get_alternatives(department_code: str, patient_id: str) -> List[dict]:
    """
    获取备选方案(三级降级)
    
    Level 1: 同科室其他医生
    Level 2: 相关科室
    Level 3: 改期/在线问诊
    """
    alternatives = []
    
    # Level 1: 同科室其他医生
    if department_code in MOCK_SCHEDULES:
        dept_info = MOCK_SCHEDULES[department_code]
        for doctor in dept_info["doctors"][1:]:  # 跳过第一个医生
            alternatives.append({
                "type": "same_department_other_doctor",
                "department_code": department_code,
                "department_name": dept_info["name"],
                "doctor_id": doctor["id"],
                "doctor_name": doctor["name"],
                "fee": doctor["fee"],
                "description": f"同科室 {doctor['name']}({doctor['title']}) 有号",
            })
    
    # Level 2: 相关科室
    related = RELATED_DEPARTMENTS.get(department_code, [])
    for rel_code in related[:2]:  # 最多2个相关科室
        if rel_code in MOCK_SCHEDULES:
            rel_info = MOCK_SCHEDULES[rel_code]
            alternatives.append({
                "type": "related_department",
                "department_code": rel_code,
                "department_name": rel_info["name"],
                "doctor_id": rel_info["doctors"][0]["id"] if rel_info["doctors"] else None,
                "doctor_name": rel_info["doctors"][0]["name"] if rel_info["doctors"] else None,
                "fee": rel_info["doctors"][0]["fee"] if rel_info["doctors"] else 0,
                "description": f"相关科室 {rel_info['name']} 可供选择",
            })
    
    # Level 3: 改期
    tomorrow = datetime.now() + timedelta(days=1)
    alternatives.append({
        "type": "reschedule",
        "date": tomorrow.strftime("%Y-%m-%d"),
        "description": f"明日({tomorrow.strftime('%m月%d日')})号源充足",
    })
    
    # Level 3: 在线问诊
    alternatives.append({
        "type": "online_consultation",
        "fee": 15,
        "description": "在线问诊(¥15)，无需排队",
    })
    
    return alternatives
