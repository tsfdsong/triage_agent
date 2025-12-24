# -*- coding: utf-8 -*-
"""
鉴别诊断Agent
负责综合分析并给出科室推荐
"""

from typing import Dict, Any, List, Optional
from langchain_core.prompts import ChatPromptTemplate
from loguru import logger
import json

from ..config import get_llm_client, settings
from .state import TriageState


# 鉴别诊断Prompt
DIAGNOSIS_PROMPT = """你是一个专业的医疗分诊助手，请根据患者的症状信息和知识检索结果，给出科室推荐。

## 患者信息
- 主诉：{chief_complaint}
- 结构化症状：{structured_symptoms}
- 患者基本信息：{patient_info}

## 知识库检索结果
{knowledge_results}

## 患者历史病历
{patient_history}

## 要求
请综合以上信息，给出科室推荐。输出JSON格式：

{{
    "recommendations": [
        {{
            "department_code": "科室编码(小写英文)",
            "department_name": "科室名称",
            "confidence": 0.85,
            "reasoning": "推荐理由(简洁明了)",
            "matched_symptoms": ["匹配的症状"]
        }}
    ],
    "primary_recommendation": {{
        "department_code": "首选科室编码",
        "department_name": "首选科室名称",
        "confidence": 0.85,
        "reasoning": "首选理由"
    }},
    "differential_analysis": "鉴别诊断分析(简要说明为何推荐这些科室)",
    "risk_assessment": {{
        "level": "low/medium/high",
        "warning_signs": ["需要警惕的症状"],
        "guidance": "就医指导"
    }}
}}

注意：
1. 推荐科室数量1-3个
2. 置信度范围0-1，越高表示越确定
3. 考虑患者历史病历的参考价值
4. 给出实用的就医指导

科室编码对照：
- respiratory: 呼吸内科
- neurology: 神经内科  
- gastroenterology: 消化内科
- cardiology: 心内科
- dermatology: 皮肤科
- ent: 耳鼻喉科
- orthopedics: 骨科
- ophthalmology: 眼科
- urology: 泌尿外科
- gynecology: 妇科
- pediatrics: 儿科
- emergency: 急诊科
"""


class DiagnosisAgent:
    """
    鉴别诊断Agent
    
    功能：
    1. 综合分析症状和知识检索结果
    2. 给出多个候选科室及置信度
    3. 提供风险评估和就医指导
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        self.diagnosis_prompt = ChatPromptTemplate.from_template(DIAGNOSIS_PROMPT)
    
    async def diagnose(self, state: TriageState) -> TriageState:
        """
        鉴别诊断节点
        综合分析并给出科室推荐
        """
        logger.info(f"[{state['session_id']}] 开始鉴别诊断")
        
        try:
            # 构建prompt
            messages = self.diagnosis_prompt.format_messages(
                chief_complaint=state.get("chief_complaint", ""),
                structured_symptoms=json.dumps(state.get("structured_symptoms", []), ensure_ascii=False),
                patient_info=json.dumps(state.get("patient_info", {}), ensure_ascii=False),
                knowledge_results=self._format_knowledge_results(state.get("knowledge_results", [])),
                patient_history=self._format_patient_history(state.get("patient_history", [])),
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
            
            recommendations = result.get("recommendations", [])
            primary = result.get("primary_recommendation", {})
            risk_assessment = result.get("risk_assessment", {})
            
            # 确定是否需要患者确认
            priority = state.get("priority", "P3")
            requires_confirmation = True
            
            # P2级需要患者从多个选项中选择
            if len(recommendations) > 1 or (primary.get("confidence", 1.0) < 0.85):
                priority = "P2"
                confirmation_items = [
                    "我已理解以上信息",
                ]
            else:
                # P3/P4级提供单一建议，但仍需确认
                confirmation_items = [
                    "我已阅读并理解以上建议",
                    "我了解此建议仅供参考，不构成医疗诊断",
                    "我确认以上信息无误",
                ]
            
            logger.info(f"[{state['session_id']}] 鉴别诊断完成: 推荐 {len(recommendations)} 个科室, 优先级 {priority}")
            
            return {
                **state,
                "status": "waiting_confirm",
                "priority": priority,
                "recommendations": recommendations,
                "primary_recommendation": primary,
                "ai_reasoning": result.get("differential_analysis", ""),
                "risk_assessment": risk_assessment,
                "warning_signs": risk_assessment.get("warning_signs", []),
                "requires_confirmation": requires_confirmation,
                "confirmation_items": confirmation_items,
                "llm_call_count": state.get("llm_call_count", 0) + 1,
                "messages": [{
                    "role": "assistant",
                    "content": self._format_recommendation_message(result),
                    "message_type": "recommendation",
                    "metadata": {
                        "recommendations": recommendations,
                        "risk_assessment": risk_assessment,
                    }
                }],
            }
            
        except Exception as e:
            logger.error(f"[{state['session_id']}] 鉴别诊断失败: {e}")
            return {
                **state,
                "status": "error",
                "error": str(e),
                "error_code": "DIAGNOSIS_FAILED",
            }
    
    def _format_knowledge_results(self, results: List[Dict[str, Any]]) -> str:
        """格式化知识检索结果"""
        if not results:
            return "无相关知识检索结果"
        
        lines = []
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. 关键词: {r.get('keyword', '')}")
            lines.append(f"   可能科室: {', '.join(r.get('departments', []))}")
            lines.append(f"   常见病因: {', '.join(r.get('causes', []))}")
            lines.append(f"   预警信号: {', '.join(r.get('warnings', []))}")
        
        return "\n".join(lines)
    
    def _format_patient_history(self, history: List[Dict[str, Any]]) -> str:
        """格式化患者历史"""
        if not history:
            return "无历史病历记录"
        
        lines = []
        for i, h in enumerate(history, 1):
            lines.append(f"{i}. {h.get('visit_date', '')} - {h.get('department', '')}")
            lines.append(f"   诊断: {h.get('diagnosis', '')}")
            lines.append(f"   主诉: {h.get('chief_complaint', '')}")
        
        return "\n".join(lines)
    
    def _format_recommendation_message(self, result: Dict[str, Any]) -> str:
        """格式化推荐消息"""
        recommendations = result.get("recommendations", [])
        primary = result.get("primary_recommendation", {})
        risk = result.get("risk_assessment", {})
        
        lines = ["🏥 智能分诊建议\n"]
        
        # 首选推荐
        if primary:
            confidence_stars = "⭐" * int(primary.get("confidence", 0) * 5)
            lines.append(f"**推荐科室**: {primary.get('department_name', '')} {confidence_stars}")
            lines.append(f"匹配度: {primary.get('confidence', 0) * 100:.0f}%")
            lines.append(f"理由: {primary.get('reasoning', '')}\n")
        
        # 其他选项
        if len(recommendations) > 1:
            lines.append("**其他可选科室**:")
            for rec in recommendations[1:]:
                lines.append(f"- {rec.get('department_name', '')} (匹配度 {rec.get('confidence', 0) * 100:.0f}%)")
            lines.append("")
        
        # 风险提示
        if risk.get("level") in ["medium", "high"]:
            lines.append("⚠️ **注意事项**:")
            lines.append(risk.get("guidance", ""))
            if risk.get("warning_signs"):
                lines.append(f"如出现以下症状请立即就医: {', '.join(risk.get('warning_signs', []))}")
        
        lines.append("\n⚠️ 以上建议仅供参考，不构成医疗诊断")
        
        return "\n".join(lines)
    
    async def check_conflicts(self, state: TriageState) -> bool:
        """
        检查是否存在冲突需要仲裁
        
        Returns:
            bool: 是否需要仲裁
        """
        recommendations = state.get("recommendations", [])
        
        # 情况1: 所有候选置信度都低于0.5
        if all(r.get("confidence", 0) < 0.5 for r in recommendations):
            return True
        
        # 情况2: 置信度差异过大(可能存在冲突)
        if len(recommendations) >= 2:
            confidences = [r.get("confidence", 0) for r in recommendations]
            if max(confidences) - min(confidences) > 0.4:
                return True
        
        return False


# 创建鉴别诊断Agent实例
diagnosis_agent = DiagnosisAgent()
