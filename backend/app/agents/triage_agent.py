# -*- coding: utf-8 -*-
"""
分诊Agent
负责症状分析、结构化提取和复杂度评估
"""

from typing import Dict, Any, List, Optional
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from loguru import logger
import json

from ..config import get_llm_client
from ..rules import rule_engine
from .state import TriageState


# 症状结构化提取Prompt
SYMPTOM_EXTRACTION_PROMPT = """你是一个专业的医疗分诊助手，请从患者的主诉中提取结构化的症状信息。

患者主诉：{chief_complaint}

请以JSON格式输出以下信息：
{{
    "symptoms": [
        {{
            "name": "症状名称",
            "duration": "持续时间(如: 3天、1周)",
            "severity": "严重程度(轻度/中度/重度)",
            "description": "详细描述"
        }}
    ],
    "main_symptom": "主要症状名称",
    "accompanying_symptoms": ["伴随症状1", "伴随症状2"],
    "triggers": ["诱发因素"],
    "relief_factors": ["缓解因素"],
    "summary": "症状总结(一句话)"
}}

注意：
1. 只提取患者明确描述的症状
2. 如果某项信息未提及，可以留空或设为null
3. 严格按照JSON格式输出
"""

# 问诊问题生成Prompt
QUESTIONING_PROMPT = """你是一个专业的医疗分诊助手，正在对患者进行问诊。

已知信息：
- 主诉：{chief_complaint}
- 已提取症状：{structured_symptoms}
- 已问诊次数：{question_count}

请生成下一个问诊问题，帮助进一步明确患者症状。

要求：
1. 问题要简洁明了，患者容易理解
2. 优先询问对分诊有关键影响的信息
3. 不要重复已经获取的信息
4. 最多问诊3轮

请以JSON格式输出：
{{
    "question": "问诊问题",
    "purpose": "问题目的",
    "options": ["选项1", "选项2"],  // 可选，提供选项帮助患者回答
    "is_final": true/false  // 是否为最后一个问题
}}
"""


class TriageAgent:
    """
    分诊Agent
    
    功能：
    1. 危重症快速筛查（规则引擎）
    2. 标准症状匹配（规则引擎）
    3. 症状结构化提取（LLM）
    4. 复杂度评估（规则+LLM）
    5. 问诊问题生成（LLM）
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        self.symptom_prompt = ChatPromptTemplate.from_template(SYMPTOM_EXTRACTION_PROMPT)
        self.questioning_prompt = ChatPromptTemplate.from_template(QUESTIONING_PROMPT)
        self.json_parser = JsonOutputParser()
    
    async def check_critical(self, state: TriageState) -> TriageState:
        """
        危重症检查节点
        使用规则引擎进行毫秒级检查
        """
        logger.info(f"[{state['session_id']}] 开始危重症检查")
        
        # 获取输入
        chief_complaint = state.get("chief_complaint", "")
        vital_signs = state.get("vital_signs", {})
        
        # 调用规则引擎
        result = rule_engine.check_critical(chief_complaint, vital_signs)
        
        if result.matched:
            logger.warning(f"[{state['session_id']}] 检测到危重症: {result.rule_name}")
            return {
                **state,
                "status": "emergency",
                "priority": "P1",
                "is_critical": True,
                "critical_rule_id": result.rule_id,
                "critical_reason": result.reasoning,
                "recommendations": [{
                    "department_code": "emergency",
                    "department_name": "急诊科",
                    "confidence": 1.0,
                    "reasoning": result.reasoning,
                    "matched_symptoms": result.matched_keywords,
                }],
                "messages": [{
                    "role": "system",
                    "content": f"⚠️ 检测到危重症状：{result.reasoning}",
                    "message_type": "emergency_alert",
                }],
            }
        
        logger.info(f"[{state['session_id']}] 未检测到危重症，继续标准流程")
        return {
            **state,
            "status": "standard_match",
            "is_critical": False,
        }
    
    async def match_standard_symptoms(self, state: TriageState) -> TriageState:
        """
        标准症状匹配节点
        使用规则引擎快速匹配Top100高频症状
        """
        logger.info(f"[{state['session_id']}] 开始标准症状匹配")
        
        chief_complaint = state.get("chief_complaint", "")
        patient_info = state.get("patient_info", {})
        
        # 调用规则引擎
        result = rule_engine.match_standard_symptoms(
            chief_complaint, 
            state.get("structured_symptoms"),
            patient_info
        )
        
        if result.matched and result.confidence >= 0.85:
            logger.info(f"[{state['session_id']}] 匹配标准症状: {result.rule_name}, 置信度: {result.confidence:.2f}")
            return {
                **state,
                "status": "waiting_confirm",
                "priority": "P3",
                "standard_matched": True,
                "standard_rule_id": result.rule_id,
                "cache_hit": True,
                "recommendations": [{
                    "department_code": result.department.lower().replace("科", ""),
                    "department_name": result.department,
                    "confidence": result.confidence,
                    "reasoning": result.reasoning,
                    "matched_symptoms": result.matched_keywords,
                }],
                "primary_recommendation": {
                    "department_code": result.department.lower().replace("科", ""),
                    "department_name": result.department,
                    "confidence": result.confidence,
                    "reasoning": result.reasoning,
                },
                "requires_confirmation": True,
                "confirmation_items": [
                    "我已阅读并理解以上建议",
                    "我了解此建议仅供参考，不构成医疗诊断",
                    "我确认以上信息无误",
                ],
            }
        
        logger.info(f"[{state['session_id']}] 未匹配标准症状，进入AI分析流程")
        return {
            **state,
            "status": "questioning",
            "standard_matched": False,
        }
    
    async def extract_symptoms(self, state: TriageState) -> TriageState:
        """
        症状结构化提取节点
        使用LLM提取结构化症状信息
        """
        logger.info(f"[{state['session_id']}] 开始症状结构化提取")
        
        chief_complaint = state.get("chief_complaint", "")
        
        try:
            # 构建prompt
            messages = self.symptom_prompt.format_messages(chief_complaint=chief_complaint)
            
            # 调用LLM
            response = await self.llm.ainvoke(messages)
            
            # 解析结果
            content = response.content
            # 尝试提取JSON
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            result = json.loads(content)
            
            logger.info(f"[{state['session_id']}] 症状提取完成: {len(result.get('symptoms', []))} 个症状")
            
            return {
                **state,
                "structured_symptoms": result.get("symptoms", []),
                "llm_call_count": state.get("llm_call_count", 0) + 1,
            }
            
        except Exception as e:
            logger.error(f"[{state['session_id']}] 症状提取失败: {e}")
            return {
                **state,
                "structured_symptoms": [],
                "error": str(e),
            }
    
    async def evaluate_complexity(self, state: TriageState) -> TriageState:
        """
        复杂度评估节点
        结合规则和LLM评估症状复杂度
        """
        logger.info(f"[{state['session_id']}] 开始复杂度评估")
        
        chief_complaint = state.get("chief_complaint", "")
        structured_symptoms = state.get("structured_symptoms", [])
        
        # 使用规则引擎评估
        score, reasoning = rule_engine.evaluate_complexity(chief_complaint, structured_symptoms)
        
        # 确定优先级
        if score < 0.3:
            priority = "P4"  # 简单症状
        elif score < 0.5:
            priority = "P3"  # 标准症状
        elif score < 0.7:
            priority = "P2"  # 疑难症状
        else:
            priority = "P2"  # 高复杂度也是P2，交给患者选择
        
        logger.info(f"[{state['session_id']}] 复杂度评估完成: score={score:.2f}, priority={priority}")
        
        return {
            **state,
            "complexity_score": score,
            "complexity_reasoning": reasoning,
            "priority": priority,
        }
    
    async def generate_question(self, state: TriageState) -> TriageState:
        """
        生成问诊问题节点
        """
        logger.info(f"[{state['session_id']}] 生成问诊问题")
        
        question_count = state.get("question_count", 0)
        
        # 最多问诊3轮
        if question_count >= 3:
            logger.info(f"[{state['session_id']}] 问诊已达上限，进入诊断流程")
            return {
                **state,
                "status": "knowledge_search",
                "current_question": None,
            }
        
        try:
            # 构建prompt
            messages = self.questioning_prompt.format_messages(
                chief_complaint=state.get("chief_complaint", ""),
                structured_symptoms=json.dumps(state.get("structured_symptoms", []), ensure_ascii=False),
                question_count=question_count,
            )
            
            # 调用LLM
            response = await self.llm.ainvoke(messages)
            
            # 解析结果
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            result = json.loads(content)
            
            question = result.get("question", "")
            is_final = result.get("is_final", False)
            
            logger.info(f"[{state['session_id']}] 生成问题: {question}")
            
            return {
                **state,
                "status": "questioning" if not is_final else "knowledge_search",
                "current_question": question,
                "question_count": question_count + 1,
                "llm_call_count": state.get("llm_call_count", 0) + 1,
                "messages": [{
                    "role": "assistant",
                    "content": question,
                    "message_type": "question",
                    "metadata": {
                        "options": result.get("options"),
                        "purpose": result.get("purpose"),
                    }
                }],
            }
            
        except Exception as e:
            logger.error(f"[{state['session_id']}] 生成问题失败: {e}")
            return {
                **state,
                "status": "knowledge_search",
                "current_question": None,
                "error": str(e),
            }
    
    async def process_answer(self, state: TriageState, answer: str) -> TriageState:
        """
        处理患者回答
        
        Args:
            state: 当前状态
            answer: 患者回答
            
        Returns:
            更新后的状态
        """
        logger.info(f"[{state['session_id']}] 处理患者回答")
        
        # 将回答添加到症状描述中
        updated_complaint = state.get("chief_complaint", "") + f"。{answer}"
        
        # 重新提取症状
        new_state = {
            **state,
            "chief_complaint": updated_complaint,
            "messages": [{
                "role": "user",
                "content": answer,
                "message_type": "answer",
            }],
        }
        
        # 检查是否需要继续问诊
        if state.get("question_count", 0) < 3:
            new_state["status"] = "questioning"
        else:
            new_state["status"] = "knowledge_search"
        
        return new_state


# 创建分诊Agent实例
triage_agent = TriageAgent()
