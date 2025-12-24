# -*- coding: utf-8 -*-
"""
知识检索Agent
负责从医学知识库和患者病历中检索相关信息
"""

from typing import Dict, Any, List, Optional
from loguru import logger
import json

from ..config import get_llm_client, settings
from .state import TriageState


# 模拟的医学知识库数据
MOCK_KNOWLEDGE_BASE = {
    "发热": {
        "possible_departments": ["呼吸内科", "感染科", "儿科"],
        "common_causes": ["上呼吸道感染", "肺炎", "病毒感染"],
        "warning_signs": ["高热不退", "意识改变", "抽搐"],
    },
    "头痛": {
        "possible_departments": ["神经内科", "眼科", "耳鼻喉科"],
        "common_causes": ["紧张性头痛", "偏头痛", "血压异常"],
        "warning_signs": ["剧烈头痛", "伴呕吐", "视力障碍"],
    },
    "头晕": {
        "possible_departments": ["神经内科", "耳鼻喉科", "心内科"],
        "common_causes": ["前庭功能障碍", "脑供血不足", "贫血"],
        "warning_signs": ["晕厥", "肢体麻木", "言语障碍"],
    },
    "腹痛": {
        "possible_departments": ["消化内科", "普外科", "妇科"],
        "common_causes": ["胃肠炎", "胆囊炎", "阑尾炎"],
        "warning_signs": ["剧烈腹痛", "腹部硬", "便血"],
    },
    "咳嗽": {
        "possible_departments": ["呼吸内科", "感染科"],
        "common_causes": ["感冒", "支气管炎", "肺炎"],
        "warning_signs": ["咯血", "呼吸困难", "高热"],
    },
    "胸痛": {
        "possible_departments": ["心内科", "呼吸内科", "骨科"],
        "common_causes": ["心绞痛", "肋间神经痛", "胃食管反流"],
        "warning_signs": ["压榨性疼痛", "放射到左臂", "伴出汗"],
    },
    "皮疹": {
        "possible_departments": ["皮肤科", "风湿免疫科"],
        "common_causes": ["过敏", "湿疹", "荨麻疹"],
        "warning_signs": ["全身皮疹", "发热", "呼吸困难"],
    },
}


class KnowledgeAgent:
    """
    知识检索Agent
    
    功能：
    1. 医学知识库检索
    2. 患者病历检索
    3. 结果整合和排序
    """
    
    def __init__(self):
        self.llm = get_llm_client()
        # 实际项目中应该初始化向量数据库连接
        # self.vector_store = FAISSVectorStore(...)
    
    async def search_knowledge(self, state: TriageState) -> TriageState:
        """
        知识检索节点
        并行检索医学知识库和患者病历
        """
        logger.info(f"[{state['session_id']}] 开始知识检索")
        
        chief_complaint = state.get("chief_complaint", "")
        structured_symptoms = state.get("structured_symptoms", [])
        patient_id = state.get("patient_id", "")
        
        # 并行执行两个检索任务
        knowledge_results = await self._search_medical_knowledge(chief_complaint, structured_symptoms)
        patient_history = await self._search_patient_history(patient_id, chief_complaint)
        
        logger.info(f"[{state['session_id']}] 知识检索完成: 知识库结果 {len(knowledge_results)} 条, 病历 {len(patient_history)} 条")
        
        return {
            **state,
            "status": "diagnosis",
            "knowledge_results": knowledge_results,
            "patient_history": patient_history,
        }
    
    async def _search_medical_knowledge(
        self,
        chief_complaint: str,
        structured_symptoms: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        搜索医学知识库
        
        实际项目中应该使用FAISS向量检索
        这里使用模拟数据演示
        """
        results = []
        
        # 从主诉和症状中提取关键词
        keywords = self._extract_keywords(chief_complaint, structured_symptoms)
        
        for keyword in keywords:
            if keyword in MOCK_KNOWLEDGE_BASE:
                knowledge = MOCK_KNOWLEDGE_BASE[keyword]
                results.append({
                    "keyword": keyword,
                    "departments": knowledge["possible_departments"],
                    "causes": knowledge["common_causes"],
                    "warnings": knowledge["warning_signs"],
                    "relevance_score": 0.85,  # 模拟相关度分数
                })
        
        # 按相关度排序
        results.sort(key=lambda x: x["relevance_score"], reverse=True)
        
        return results[:5]  # 返回Top5结果
    
    async def _search_patient_history(
        self,
        patient_id: str,
        chief_complaint: str
    ) -> List[Dict[str, Any]]:
        """
        搜索患者历史病历
        
        实际项目中应该查询数据库
        这里返回模拟数据
        """
        # 模拟患者病历
        if not patient_id:
            return []
        
        # 模拟数据
        mock_history = [
            {
                "visit_date": "2024-12-01",
                "department": "呼吸内科",
                "diagnosis": "急性上呼吸道感染",
                "chief_complaint": "发热咳嗽3天",
                "relevance_score": 0.6,
            },
            {
                "visit_date": "2024-06-15",
                "department": "消化内科",
                "diagnosis": "急性胃肠炎",
                "chief_complaint": "腹痛腹泻2天",
                "relevance_score": 0.3,
            }
        ]
        
        # 实际应该根据主诉计算相关度并过滤
        return mock_history
    
    def _extract_keywords(
        self,
        chief_complaint: str,
        structured_symptoms: List[Dict[str, Any]]
    ) -> List[str]:
        """提取关键词"""
        keywords = []
        
        # 从症状列表提取
        for symptom in structured_symptoms:
            if "name" in symptom:
                keywords.append(symptom["name"])
        
        # 从主诉中匹配已知关键词
        known_keywords = list(MOCK_KNOWLEDGE_BASE.keys())
        for kw in known_keywords:
            if kw in chief_complaint and kw not in keywords:
                keywords.append(kw)
        
        return keywords
    
    async def get_department_info(self, department_code: str) -> Dict[str, Any]:
        """
        获取科室详细信息
        """
        # 模拟科室信息
        departments = {
            "respiratory": {
                "code": "respiratory",
                "name": "呼吸内科",
                "description": "诊治呼吸系统疾病",
                "common_diseases": ["感冒", "肺炎", "支气管炎", "哮喘"],
                "location": "门诊楼3层",
                "has_emergency": True,
            },
            "neurology": {
                "code": "neurology",
                "name": "神经内科",
                "description": "诊治神经系统疾病",
                "common_diseases": ["头痛", "头晕", "脑血管病", "癫痫"],
                "location": "门诊楼4层",
                "has_emergency": True,
            },
            "gastroenterology": {
                "code": "gastroenterology",
                "name": "消化内科",
                "description": "诊治消化系统疾病",
                "common_diseases": ["胃炎", "肠炎", "肝病", "胆囊炎"],
                "location": "门诊楼2层",
                "has_emergency": True,
            },
            "cardiology": {
                "code": "cardiology",
                "name": "心内科",
                "description": "诊治心血管系统疾病",
                "common_diseases": ["高血压", "冠心病", "心律失常"],
                "location": "门诊楼5层",
                "has_emergency": True,
            },
            "dermatology": {
                "code": "dermatology",
                "name": "皮肤科",
                "description": "诊治皮肤疾病",
                "common_diseases": ["湿疹", "皮炎", "荨麻疹", "皮肤过敏"],
                "location": "门诊楼1层",
                "has_emergency": False,
            },
            "ent": {
                "code": "ent",
                "name": "耳鼻喉科",
                "description": "诊治耳鼻喉疾病",
                "common_diseases": ["鼻炎", "咽炎", "中耳炎", "眩晕"],
                "location": "门诊楼2层",
                "has_emergency": True,
            },
            "orthopedics": {
                "code": "orthopedics",
                "name": "骨科",
                "description": "诊治骨骼肌肉系统疾病",
                "common_diseases": ["骨折", "关节炎", "腰椎间盘突出"],
                "location": "门诊楼3层",
                "has_emergency": True,
            },
            "ophthalmology": {
                "code": "ophthalmology",
                "name": "眼科",
                "description": "诊治眼部疾病",
                "common_diseases": ["结膜炎", "白内障", "青光眼", "近视"],
                "location": "门诊楼1层",
                "has_emergency": True,
            },
            "emergency": {
                "code": "emergency",
                "name": "急诊科",
                "description": "处理急重症患者",
                "common_diseases": ["各类急症"],
                "location": "急诊楼1层",
                "has_emergency": True,
            },
        }
        
        return departments.get(department_code, {
            "code": department_code,
            "name": department_code,
            "description": "",
            "common_diseases": [],
            "location": "",
            "has_emergency": False,
        })


# 创建知识检索Agent实例
knowledge_agent = KnowledgeAgent()
