# -*- coding: utf-8 -*-
"""
LangGraph 主流程图
定义分诊系统的完整工作流
"""

from typing import Dict, Any, Literal
from langgraph.graph import StateGraph, END
from loguru import logger
import time

from .state import TriageState, create_initial_state
from .triage_agent import triage_agent
from .knowledge_agent import knowledge_agent
from .diagnosis_agent import diagnosis_agent
from .arbitration_agent import arbitration_agent


def create_triage_graph() -> StateGraph:
    """
    创建分诊流程图
    
    流程说明:
    1. 危重症检查 (规则引擎, <100ms)
       - 命中 -> 紧急处理
       - 未命中 -> 标准症状匹配
    
    2. 标准症状匹配 (规则引擎, <50ms)
       - 高置信度命中 -> 等待确认
       - 未命中 -> AI分析流程
    
    3. AI分析流程:
       - 症状结构化 -> 复杂度评估 -> 问诊(可选) -> 知识检索 -> 鉴别诊断
    
    4. 仲裁 (仅边界情况)
       - 置信度过低
       - 多Agent冲突
    
    5. 等待确认
       - P2: 患者选择科室
       - P3/P4: 患者三重确认
    """
    
    # 创建状态图
    graph = StateGraph(TriageState)
    
    # ========== 添加节点 ==========
    
    # 危重症检查节点
    async def critical_check_node(state: TriageState) -> TriageState:
        """危重症检查"""
        return await triage_agent.check_critical(state)
    
    # 标准症状匹配节点
    async def standard_match_node(state: TriageState) -> TriageState:
        """标准症状匹配"""
        return await triage_agent.match_standard_symptoms(state)
    
    # 症状提取节点
    async def symptom_extraction_node(state: TriageState) -> TriageState:
        """症状结构化提取"""
        return await triage_agent.extract_symptoms(state)
    
    # 复杂度评估节点
    async def complexity_evaluation_node(state: TriageState) -> TriageState:
        """复杂度评估"""
        return await triage_agent.evaluate_complexity(state)
    
    # 问诊节点
    async def questioning_node(state: TriageState) -> TriageState:
        """生成问诊问题"""
        return await triage_agent.generate_question(state)
    
    # 知识检索节点
    async def knowledge_search_node(state: TriageState) -> TriageState:
        """知识检索"""
        return await knowledge_agent.search_knowledge(state)
    
    # 鉴别诊断节点
    async def diagnosis_node(state: TriageState) -> TriageState:
        """鉴别诊断"""
        return await diagnosis_agent.diagnose(state)
    
    # 仲裁节点
    async def arbitration_node(state: TriageState) -> TriageState:
        """仲裁处理"""
        return await arbitration_agent.arbitrate(state)
    
    # 紧急处理节点
    async def emergency_node(state: TriageState) -> TriageState:
        """紧急处理"""
        logger.warning(f"[{state['session_id']}] 触发紧急处理流程")
        
        # 计算响应时间
        response_time = int((time.time() - state.get("start_time", time.time())) * 1000)
        
        return {
            **state,
            "status": "emergency",
            "response_time_ms": response_time,
            # 紧急通知已在check_critical中添加到messages
        }
    
    # 完成节点
    async def complete_node(state: TriageState) -> TriageState:
        """完成处理"""
        response_time = int((time.time() - state.get("start_time", time.time())) * 1000)
        
        logger.info(f"[{state['session_id']}] 分诊完成, 耗时 {response_time}ms, 优先级 {state.get('priority', 'N/A')}")
        
        return {
            **state,
            "status": "completed" if state.get("patient_confirmed") else "waiting_confirm",
            "response_time_ms": response_time,
        }
    
    # 添加所有节点
    graph.add_node("critical_check", critical_check_node)
    graph.add_node("standard_match", standard_match_node)
    graph.add_node("symptom_extraction", symptom_extraction_node)
    graph.add_node("complexity_evaluation", complexity_evaluation_node)
    graph.add_node("questioning", questioning_node)
    graph.add_node("knowledge_search", knowledge_search_node)
    graph.add_node("diagnosis", diagnosis_node)
    graph.add_node("arbitration", arbitration_node)
    graph.add_node("emergency", emergency_node)
    graph.add_node("complete", complete_node)
    
    # ========== 定义路由函数 ==========
    
    def route_after_critical(state: TriageState) -> Literal["emergency", "standard_match"]:
        """危重症检查后的路由"""
        if state.get("is_critical"):
            return "emergency"
        return "standard_match"
    
    def route_after_standard(state: TriageState) -> Literal["complete", "symptom_extraction"]:
        """标准症状匹配后的路由"""
        if state.get("standard_matched") and state.get("primary_recommendation"):
            return "complete"
        return "symptom_extraction"
    
    def route_after_complexity(state: TriageState) -> Literal["questioning", "knowledge_search"]:
        """复杂度评估后的路由"""
        # 简单症状直接进入知识检索
        if state.get("complexity_score", 0) < 0.3:
            return "knowledge_search"
        # 复杂症状可能需要问诊
        if state.get("question_count", 0) < 2:
            return "questioning"
        return "knowledge_search"
    
    def route_after_questioning(state: TriageState) -> Literal["knowledge_search", "questioning"]:
        """问诊后的路由"""
        status = state.get("status", "")
        if status == "knowledge_search":
            return "knowledge_search"
        # 继续问诊或进入下一步
        if state.get("question_count", 0) >= 3:
            return "knowledge_search"
        return "questioning"
    
    def route_after_diagnosis(state: TriageState) -> Literal["arbitration", "complete"]:
        """诊断后的路由"""
        # 检查是否需要仲裁
        if arbitration_agent.should_arbitrate(state):
            return "arbitration"
        return "complete"
    
    def route_after_arbitration(state: TriageState) -> Literal["emergency", "questioning", "complete"]:
        """仲裁后的路由"""
        status = state.get("status", "")
        if status == "emergency":
            return "emergency"
        if status == "questioning":
            return "questioning"
        return "complete"
    
    # ========== 添加边 ==========
    
    # 设置入口点
    graph.set_entry_point("critical_check")
    
    # 危重症检查后的路由
    graph.add_conditional_edges(
        "critical_check",
        route_after_critical,
        {
            "emergency": "emergency",
            "standard_match": "standard_match",
        }
    )
    
    # 标准症状匹配后的路由
    graph.add_conditional_edges(
        "standard_match",
        route_after_standard,
        {
            "complete": "complete",
            "symptom_extraction": "symptom_extraction",
        }
    )
    
    # 症状提取 -> 复杂度评估
    graph.add_edge("symptom_extraction", "complexity_evaluation")
    
    # 复杂度评估后的路由
    graph.add_conditional_edges(
        "complexity_evaluation",
        route_after_complexity,
        {
            "questioning": "questioning",
            "knowledge_search": "knowledge_search",
        }
    )
    
    # 问诊后的路由
    graph.add_conditional_edges(
        "questioning",
        route_after_questioning,
        {
            "knowledge_search": "knowledge_search",
            "questioning": "questioning",
        }
    )
    
    # 知识检索 -> 诊断
    graph.add_edge("knowledge_search", "diagnosis")
    
    # 诊断后的路由
    graph.add_conditional_edges(
        "diagnosis",
        route_after_diagnosis,
        {
            "arbitration": "arbitration",
            "complete": "complete",
        }
    )
    
    # 仲裁后的路由
    graph.add_conditional_edges(
        "arbitration",
        route_after_arbitration,
        {
            "emergency": "emergency",
            "questioning": "questioning",
            "complete": "complete",
        }
    )
    
    # 紧急处理 -> 结束
    graph.add_edge("emergency", END)
    
    # 完成 -> 结束
    graph.add_edge("complete", END)
    
    return graph


# 编译图
def get_compiled_graph():
    """获取编译后的图"""
    graph = create_triage_graph()
    return graph.compile()


# 全局编译图实例
compiled_graph = None


def get_triage_graph():
    """获取分诊图实例(单例)"""
    global compiled_graph
    if compiled_graph is None:
        compiled_graph = get_compiled_graph()
    return compiled_graph


async def run_triage(
    session_id: str,
    patient_id: str,
    chief_complaint: str,
    vital_signs: Dict[str, Any] = None,
    patient_info: Dict[str, Any] = None,
    device_info: Dict[str, Any] = None,
) -> TriageState:
    """
    运行分诊流程
    
    Args:
        session_id: 会话ID
        patient_id: 患者ID
        chief_complaint: 主诉
        vital_signs: 生命体征
        patient_info: 患者信息
        device_info: 设备信息
        
    Returns:
        TriageState: 最终状态
    """
    logger.info(f"[{session_id}] 开始分诊流程: {chief_complaint[:50]}...")
    
    # 创建初始状态
    initial_state = create_initial_state(
        session_id=session_id,
        patient_id=patient_id,
        chief_complaint=chief_complaint,
        vital_signs=vital_signs,
        patient_info=patient_info,
        device_info=device_info,
    )
    
    # 获取编译后的图
    graph = get_triage_graph()
    
    # 运行图
    final_state = await graph.ainvoke(initial_state)
    
    logger.info(f"[{session_id}] 分诊完成: priority={final_state.get('priority')}, status={final_state.get('status')}")
    
    return final_state
