# -*- coding: utf-8 -*-
"""
WebSocket路由
用于实时推送分诊状态和紧急通知
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from typing import Dict, Set
import json
import asyncio
from loguru import logger

router = APIRouter()


class ConnectionManager:
    """WebSocket连接管理器"""
    
    def __init__(self):
        # 按会话ID管理连接
        self.session_connections: Dict[str, Set[WebSocket]] = {}
        # 护士工作站连接
        self.nurse_connections: Set[WebSocket] = set()
        # 急救组连接
        self.emergency_connections: Set[WebSocket] = set()
    
    async def connect_session(self, websocket: WebSocket, session_id: str):
        """连接到指定会话"""
        await websocket.accept()
        if session_id not in self.session_connections:
            self.session_connections[session_id] = set()
        self.session_connections[session_id].add(websocket)
        logger.info(f"WebSocket连接: session_id={session_id}")
    
    async def connect_nurse(self, websocket: WebSocket):
        """护士工作站连接"""
        await websocket.accept()
        self.nurse_connections.add(websocket)
        logger.info("护士工作站WebSocket连接")
    
    async def connect_emergency(self, websocket: WebSocket):
        """急救组连接"""
        await websocket.accept()
        self.emergency_connections.add(websocket)
        logger.info("急救组WebSocket连接")
    
    def disconnect_session(self, websocket: WebSocket, session_id: str):
        """断开会话连接"""
        if session_id in self.session_connections:
            self.session_connections[session_id].discard(websocket)
            if not self.session_connections[session_id]:
                del self.session_connections[session_id]
        logger.info(f"WebSocket断开: session_id={session_id}")
    
    def disconnect_nurse(self, websocket: WebSocket):
        """断开护士工作站连接"""
        self.nurse_connections.discard(websocket)
        logger.info("护士工作站WebSocket断开")
    
    def disconnect_emergency(self, websocket: WebSocket):
        """断开急救组连接"""
        self.emergency_connections.discard(websocket)
        logger.info("急救组WebSocket断开")
    
    async def send_to_session(self, session_id: str, message: dict):
        """向指定会话发送消息"""
        if session_id in self.session_connections:
            for connection in self.session_connections[session_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"发送消息失败: {e}")
    
    async def send_to_nurses(self, message: dict):
        """向所有护士工作站发送消息"""
        for connection in self.nurse_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"发送护士通知失败: {e}")
    
    async def send_emergency_alert(self, message: dict):
        """发送紧急警报"""
        # 同时通知护士站和急救组
        for connection in self.nurse_connections | self.emergency_connections:
            try:
                await connection.send_json({
                    **message,
                    "alert_type": "EMERGENCY",
                    "priority": "P1",
                })
            except Exception as e:
                logger.error(f"发送紧急警报失败: {e}")
    
    async def broadcast_status_update(self, session_id: str, status: str, data: dict = None):
        """广播状态更新"""
        message = {
            "type": "status_update",
            "session_id": session_id,
            "status": status,
            "data": data or {},
        }
        await self.send_to_session(session_id, message)


# 全局连接管理器
manager = ConnectionManager()


@router.websocket("/session/{session_id}")
async def websocket_session(websocket: WebSocket, session_id: str):
    """
    患者分诊会话WebSocket
    
    用于实时推送:
    - 分诊状态更新
    - AI分析进度
    - 问诊问题
    - 最终结果
    """
    await manager.connect_session(websocket, session_id)
    
    try:
        while True:
            # 接收客户端消息
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # 处理不同类型的消息
            msg_type = message.get("type", "")
            
            if msg_type == "ping":
                # 心跳响应
                await websocket.send_json({"type": "pong"})
            
            elif msg_type == "answer":
                # 患者回答问题
                answer = message.get("content", "")
                # 处理回答并返回下一步
                await manager.send_to_session(session_id, {
                    "type": "received",
                    "message": "已收到您的回答",
                })
            
            elif msg_type == "confirm":
                # 患者确认
                await manager.send_to_session(session_id, {
                    "type": "confirmation_received",
                    "message": "确认已收到",
                })
            
    except WebSocketDisconnect:
        manager.disconnect_session(websocket, session_id)
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")
        manager.disconnect_session(websocket, session_id)


@router.websocket("/nurse")
async def websocket_nurse(websocket: WebSocket):
    """
    护士工作站WebSocket
    
    用于接收:
    - 危重症患者警报
    - 分诊完成通知
    - 异常情况警告
    """
    await manager.connect_nurse(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type", "")
            
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
            
            elif msg_type == "acknowledge":
                # 护士确认收到警报
                alert_id = message.get("alert_id")
                logger.info(f"护士确认警报: {alert_id}")
                await websocket.send_json({
                    "type": "ack_received",
                    "alert_id": alert_id,
                })
            
    except WebSocketDisconnect:
        manager.disconnect_nurse(websocket)
    except Exception as e:
        logger.error(f"护士WebSocket错误: {e}")
        manager.disconnect_nurse(websocket)


@router.websocket("/emergency")
async def websocket_emergency(websocket: WebSocket):
    """
    急救组WebSocket
    
    用于接收P1危重症警报
    """
    await manager.connect_emergency(websocket)
    
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            msg_type = message.get("type", "")
            
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
            
            elif msg_type == "responding":
                # 急救组响应
                alert_id = message.get("alert_id")
                responder = message.get("responder")
                logger.warning(f"急救组响应: {alert_id}, 响应人: {responder}")
                
                # 广播给护士站
                await manager.send_to_nurses({
                    "type": "emergency_response",
                    "alert_id": alert_id,
                    "responder": responder,
                    "status": "responding",
                })
            
    except WebSocketDisconnect:
        manager.disconnect_emergency(websocket)
    except Exception as e:
        logger.error(f"急救WebSocket错误: {e}")
        manager.disconnect_emergency(websocket)


# 辅助函数：发送紧急警报
async def send_p1_alert(
    session_id: str,
    patient_id: str,
    patient_name: str,
    symptoms: str,
    location: str = None,
):
    """
    发送P1危重症警报
    
    Args:
        session_id: 会话ID
        patient_id: 患者ID  
        patient_name: 患者姓名
        symptoms: 症状描述
        location: 患者位置
    """
    alert_message = {
        "type": "P1_EMERGENCY",
        "session_id": session_id,
        "patient_id": patient_id,
        "patient_name": patient_name,
        "symptoms": symptoms,
        "location": location or "未知",
        "action_required": "请立即处理",
        "navigation": {
            "department": "急诊科",
            "floor": "1层",
            "room": "急诊大厅",
        },
    }
    
    await manager.send_emergency_alert(alert_message)
    
    # 同时通知患者
    await manager.send_to_session(session_id, {
        "type": "emergency_redirect",
        "message": "检测到紧急情况，请立即前往急诊科",
        "navigation": alert_message["navigation"],
    })
    
    logger.warning(f"P1警报已发送: session={session_id}, patient={patient_id}")


# 辅助函数：发送状态更新
async def send_status_update(session_id: str, status: str, message: str = None, data: dict = None):
    """
    发送状态更新
    """
    await manager.broadcast_status_update(session_id, status, {
        "message": message,
        **(data or {}),
    })
