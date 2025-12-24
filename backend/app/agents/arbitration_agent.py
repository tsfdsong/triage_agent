# -*- coding: utf-8 -*-
"""
仲裁Agent
处理边界情况和Agent冲突
"""

from typing import Dict, Any, List, Optional
from langchain_core.prompts import ChatPromptTemplate
from loguru import logger
import json

from ..config import get_llm_client
from .state import TriageState


# 仲裁Prompt
ARBITRATION_PROMPT = """你是一个高级医疗分诊仲裁专家，需要处理分诊系统中的复杂情况。

## 当前情况
- 患者主诉：{chief_complaint}
- 患者信息：{patient_info}
- 分诊置信度较低或存在冲突

## 各Agent分析结果
{agent_results}

## 知识检索结果
{knowledge_results}

## 患者历史
{patient_history}

## 需要仲裁的原因
{arbitration_reason}

请综合分析并给出最终决策。输出JSON格式：

{{
    "decision": "final_recommendation/escalate_to_P1/request_more_info",
    "final_department": {{
        "code": "科室编码",
        "name": "科室名称",
        "confidence": 0.75
    }},
    "reasoning": "仲裁理由",
    "conflict_resolution": "冲突解决说明",
    "risk_assessment": {{
        "level": "low/medium/high/critical",
        "warning_signs": ["预警信号"],
        "guidance": "就医指导"
    }},
    "additional_questions": ["如果需要更多信息，列出问题"]
}}
"""


class ArbitrationAgent:
    """
    仲裁Agent - 处理复杂情况和Agent冲突
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        self.arbitration_prompt = ChatPromptTemplate.from_template(ARBITRATION_PROMPT)
    
    async def arbitrate(self, state: TriageState) -> TriageState:
        """仲裁节点 - 处理复杂情况并给出最终决策"""
        logger.info(f"[{state['session_id']}] 开始仲裁处理")
        
        arbitration_reason = self._analyze_arbitration_reason(state)
        
        try:
            messages = self.arbitration_prompt.format_messages(
                chief_complaint=state.get("chief_complaint", ""),
                patient_info=json.dumps(state.get("patient_info", {}), ensure_ascii=False),
                agent_results=self._format_agent_results(state),
                knowledge_results=self._format_knowledge_results(state.get("knowledge_results", [])),
                patient_history=self._format_patient_history(state.get("patient_history", [])),
                arbitration_reason=arbitration_reason,
            )
            
            response = await self.llm.ainvoke(messages)
            
            content = response.content
            if "```json" in content:
                content = content.split("```json")[1].split("```")[0]
            elif "```" in content:
                content = content.split("```")[1].split("```")[0]
            
            result = json.loads(content)
            
            decision = result.get("decision", "final_recommendation")
            final_dept = result.get("final_department", {})
            risk = result.get("risk_assessment", {})
            
            if decision == "escalate_to_P1":
                logger.warning(f"[{state['session_id']}] 仲裁决定升级为P1")
                return {
                    **state,
                    "status": "emergency",
                    "priority": "P1",
                    "is_critical": True,
                    "critical_reason": result.get("reasoning", "仲裁判定为危重情况"),
                    "arbitration_result": result,
                    "messages": [{
                        "role": "system",
                        "content": f"⚠️ 经仲裁判定为紧急情况：{result.get('reasoning', '')}",
                        "message_type": "emergency_alert",
                    }],
                }
            
            elif decision == "request_more_info":
                questions = result.get("additional_questions", [])
                return {
                    **state,
                    "status": "questioning",
                    "arbitration_result": result,
                    "current_question": questions[0] if questions else "请提供更多症状信息",
                    "messages": [{
                        "role": "assistant",
                        "content": questions[0] if questions else "为了更准确地判断，请提供更多信息",
                        "message_type": "question",
                    }],
                }
            
            else:
                logger.info(f"[{state['session_id']}] 仲裁给出最终推荐: {final_dept.get('name', '')}")
                
                recommendations = [{
                    "department_code": final_dept.get("code", ""),
                    "department_name": final_dept.get("name", ""),
                    "confidence": final_dept.get("confidence", 0.7),
                    "reasoning": result.get("reasoning", ""),
                    "matched_symptoms": [],
                }]
                
                for rec in state.get("recommendations", []):
                    if rec.get("department_code") != final_dept.get("code"):
                        recommendations.append(rec)
                
                return {
                    **state,
                    "status": "waiting_confirm",
                    "priority": "P2",
                    "arbitration_result": result,
                    "recommendations": recommendations[:3],
                    "primary_recommendation": {
                        "department_code": final_dept.get("code", ""),
                        "department_name": final_dept.get("name", ""),
                        "confidence": final_dept.get("confidence", 0.7),
                        "reasoning": result.get("reasoning", ""),
                    },
                    "risk_assessment": risk,
                    "requires_confirmation": True,
                    "confirmation_items": ["我已理解以上信息"],
                    "llm_call_count": state.get("llm_call_count", 0) + 1,
                    "messages": [{
                        "role": "assistant",
                        "content": self._format_arbitration_message(result),
                        "message_type": "arbitration_result",
                    }],
                }
            
        except Exception as e:
            logger.error(f"[{state['session_id']}] 仲裁失败: {e}")
            return {
                **state,
                "status": "waiting_confirm",
                "requires_confirmation": True,
                "messages": [{
                    "role": "system",
                    "content": "分析过程遇到问题，请根据现有信息选择科室或咨询客服",
                    "message_type": "error",
                }],
            }
    
    def should_arbitrate(self, state: TriageState) -> bool:
        """判断是否需要仲裁"""
        recommendations = state.get("recommendations", [])
        
        if not recommendations:
            return True
        
        if all(r.get("confidence", 0) < 0.5 for r in recommendations):
            return True
        
        if len(recommendations) >= 2:
            confidences = [r.get("confidence", 0) for r in recommendations]
            if max(confidences) - min(confidences) > 0.4 and max(confidences) < 0.8:
                return True
        
        complexity = state.get("complexity_score", 0)
        max_confidence = max([r.get("confidence", 0) for r in recommendations], default=0)
        if complexity > 0.6 and max_confidence < 0.7:
            return True
        
        return False
    
    def _analyze_arbitration_reason(self, state: TriageState) -> str:
        """分析仲裁原因"""
        reasons = []
        recommendations = state.get("recommendations", [])
        
        if not recommendations:
            reasons.append("无法给出明确的科室推荐")
        
        if all(r.get("confidence", 0) < 0.5 for r in recommendations):
            reasons.append("所有候选科室置信度都较低(<50%)")
        
        if state.get("complexity_score", 0) > 0.6:
            reasons.append(f"症状复杂度较高({state.get('complexity_reasoning', '')})")
        
        return "; ".join(reasons) if reasons else "需要进一步分析确认"
    
    def _format_agent_results(self, state: TriageState) -> str:
        """格式化各Agent结果"""
        lines = [f"复杂度评分: {state.get('complexity_score', 0):.2f}"]
        for i, rec in enumerate(state.get("recommendations", []), 1):
            lines.append(f"{i}. {rec.get('department_name', '')} (置信度: {rec.get('confidence', 0):.2f})")
        return "\n".join(lines)
    
    def _format_knowledge_results(self, results: List[Dict[str, Any]]) -> str:
        """格式化知识检索结果"""
        if not results:
            return "无"
        return "\n".join([f"- {r.get('keyword', '')}: {', '.join(r.get('departments', []))}" for r in results])
    
    def _format_patient_history(self, history: List[Dict[str, Any]]) -> str:
        """格式化患者历史"""
        if not history:
            return "无"
        return "\n".join([f"- {h.get('visit_date', '')}: {h.get('diagnosis', '')}" for h in history[:3]])
    
    def _format_arbitration_message(self, result: Dict[str, Any]) -> str:
        """格式化仲裁结果消息"""
        final_dept = result.get("final_department", {})
        lines = [
            "🔍 经过综合分析",
            f"**推荐科室**: {final_dept.get('name', '未确定')}",
            f"**分析说明**: {result.get('reasoning', '')}",
            "\n⚠️ 以上建议仅供参考"
        ]
        return "\n".join(lines)


# 创建仲裁Agent实例
arbitration_agent = ArbitrationAgent()
