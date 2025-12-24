# -*- coding: utf-8 -*-
"""
规则引擎核心
实现危重症快速筛查和标准症状匹配
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import re
from loguru import logger


class RuleResult(str, Enum):
    """规则匹配结果"""
    CRITICAL = "critical"      # 危重症
    STANDARD = "standard"      # 标准症状
    COMPLEX = "complex"        # 复杂症状
    NO_MATCH = "no_match"      # 未匹配


@dataclass
class CriticalRule:
    """危重症规则定义"""
    rule_id: str
    name: str
    keywords_any: List[str]        # 任一关键词匹配
    keywords_and: List[str]        # 必须同时包含
    keywords_exclude: List[str]    # 排除关键词
    vital_signs: Dict[str, Any]    # 生命体征条件
    action: str                    # 执行动作
    priority: str                  # 优先级
    description: str               # 描述


@dataclass
class StandardSymptomRule:
    """标准症状规则定义"""
    pattern_id: str
    name: str
    symptoms: List[str]            # 症状列表
    constraints: Dict[str, Any]    # 约束条件
    exclude_symptoms: List[str]    # 排除症状
    department: str                # 推荐科室
    confidence: float              # 置信度


@dataclass
class RuleMatchResult:
    """规则匹配结果"""
    matched: bool
    result_type: RuleResult
    rule_id: Optional[str]
    rule_name: Optional[str]
    department: Optional[str]
    confidence: float
    action: Optional[str]
    reasoning: str
    matched_keywords: List[str]
    vital_sign_alerts: List[Dict[str, Any]]


class RuleEngine:
    """规则引擎"""
    
    def __init__(self):
        self.critical_rules: List[CriticalRule] = []
        self.standard_rules: List[StandardSymptomRule] = []
        self._load_rules()
    
    def _load_rules(self):
        """加载规则库"""
        self._load_critical_rules()
        self._load_standard_rules()
        logger.info(f"规则引擎初始化完成: 危重症规则 {len(self.critical_rules)} 条, 标准症状规则 {len(self.standard_rules)} 条")
    
    def _load_critical_rules(self):
        """加载危重症规则"""
        self.critical_rules = [
            CriticalRule(
                rule_id="CR_001", name="疑似心梗",
                keywords_any=["胸痛", "胸闷", "心绞痛"],
                keywords_and=["呼吸困难"],
                keywords_exclude=[],
                vital_signs={"blood_pressure_sys": {"max": 100}},
                action="直达急诊科", priority="P1",
                description="疑似急性心肌梗死"
            ),
            CriticalRule(
                rule_id="CR_002", name="严重心律失常",
                keywords_any=["心悸", "心跳加速", "心跳不规律"],
                keywords_and=["晕厥", "意识模糊"],
                keywords_exclude=[],
                vital_signs={"heart_rate": {"min": 120}},
                action="直达急诊科", priority="P1",
                description="严重心律失常"
            ),
            CriticalRule(
                rule_id="CR_003", name="疑似脑卒中",
                keywords_any=["口角歪斜", "肢体麻木", "言语不清", "偏瘫"],
                keywords_and=[],
                keywords_exclude=[],
                vital_signs={},
                action="直达急诊科", priority="P1",
                description="疑似脑卒中"
            ),
            CriticalRule(
                rule_id="CR_004", name="疑似脑膜炎",
                keywords_any=["剧烈头痛"],
                keywords_and=["呕吐", "颈部僵硬"],
                keywords_exclude=[],
                vital_signs={"temperature": {"min": 39.0}},
                action="直达急诊科", priority="P1",
                description="疑似脑膜炎"
            ),
            CriticalRule(
                rule_id="CR_005", name="严重呼吸困难",
                keywords_any=["呼吸困难", "喘不上气", "窒息感"],
                keywords_and=["发绀", "口唇青紫"],
                keywords_exclude=[],
                vital_signs={"spo2": {"max": 90}},
                action="直达急诊科", priority="P1",
                description="严重呼吸困难"
            ),
            CriticalRule(
                rule_id="CR_006", name="大出血",
                keywords_any=["大量出血", "喷射性出血", "止不住血", "吐血", "咯血"],
                keywords_and=[],
                keywords_exclude=["月经", "痔疮"],
                vital_signs={},
                action="直达急诊科", priority="P1",
                description="大出血"
            ),
            CriticalRule(
                rule_id="CR_007", name="严重外伤",
                keywords_any=["严重外伤", "车祸", "高处坠落", "骨折"],
                keywords_and=["意识不清"],
                keywords_exclude=[],
                vital_signs={},
                action="直达急诊科", priority="P1",
                description="严重外伤"
            ),
            CriticalRule(
                rule_id="CR_008", name="意识障碍",
                keywords_any=["昏迷", "意识丧失", "晕倒", "抽搐", "癫痫发作"],
                keywords_and=[],
                keywords_exclude=["曾经", "以前"],
                vital_signs={},
                action="直达急诊科", priority="P1",
                description="意识障碍"
            ),
            CriticalRule(
                rule_id="CR_009", name="严重过敏",
                keywords_any=["过敏", "皮疹"],
                keywords_and=["呼吸困难", "喉头水肿"],
                keywords_exclude=[],
                vital_signs={},
                action="直达急诊科", priority="P1",
                description="严重过敏反应"
            ),
            CriticalRule(
                rule_id="CR_010", name="急腹症",
                keywords_any=["剧烈腹痛", "腹痛难忍"],
                keywords_and=["腹部硬"],
                keywords_exclude=[],
                vital_signs={},
                action="直达急诊科", priority="P1",
                description="急腹症"
            ),
        ]
    
    def _load_standard_rules(self):
        """加载标准症状规则"""
        self.standard_rules = [
            StandardSymptomRule(
                pattern_id="STD_001", name="上呼吸道感染",
                symptoms=["发热", "咳嗽"],
                constraints={"temperature": [37.5, 39.5], "duration_days": [1, 7]},
                exclude_symptoms=["呼吸困难", "胸痛"],
                department="呼吸内科", confidence=0.95
            ),
            StandardSymptomRule(
                pattern_id="STD_002", name="急性咽炎",
                symptoms=["咽痛", "吞咽困难"],
                constraints={"duration_days": [1, 5]},
                exclude_symptoms=["呼吸困难"],
                department="耳鼻喉科", confidence=0.90
            ),
            StandardSymptomRule(
                pattern_id="STD_003", name="支气管炎",
                symptoms=["咳嗽", "咳痰"],
                constraints={"duration_days": [3, 14]},
                exclude_symptoms=["咯血"],
                department="呼吸内科", confidence=0.88
            ),
            StandardSymptomRule(
                pattern_id="STD_004", name="急性胃肠炎",
                symptoms=["腹痛", "腹泻"],
                constraints={"duration_days": [1, 3]},
                exclude_symptoms=["便血", "黑便"],
                department="消化内科", confidence=0.92
            ),
            StandardSymptomRule(
                pattern_id="STD_005", name="胃炎",
                symptoms=["胃痛", "恶心"],
                constraints={},
                exclude_symptoms=["呕血"],
                department="消化内科", confidence=0.88
            ),
            StandardSymptomRule(
                pattern_id="STD_006", name="便秘",
                symptoms=["便秘", "排便困难"],
                constraints={"duration_days": [3, 30]},
                exclude_symptoms=["便血"],
                department="消化内科", confidence=0.90
            ),
            StandardSymptomRule(
                pattern_id="STD_007", name="腰肌劳损",
                symptoms=["腰痛", "腰酸"],
                constraints={},
                exclude_symptoms=["下肢麻木", "大小便失禁"],
                department="骨科", confidence=0.85
            ),
            StandardSymptomRule(
                pattern_id="STD_008", name="颈椎病",
                symptoms=["颈部疼痛", "颈椎不适"],
                constraints={},
                exclude_symptoms=["上肢麻木", "头晕"],
                department="骨科", confidence=0.85
            ),
            StandardSymptomRule(
                pattern_id="STD_009", name="皮肤过敏",
                symptoms=["皮疹", "瘙痒"],
                constraints={},
                exclude_symptoms=["呼吸困难", "水肿"],
                department="皮肤科", confidence=0.90
            ),
            StandardSymptomRule(
                pattern_id="STD_010", name="湿疹",
                symptoms=["皮肤红肿", "瘙痒", "水疱"],
                constraints={},
                exclude_symptoms=[],
                department="皮肤科", confidence=0.88
            ),
            StandardSymptomRule(
                pattern_id="STD_011", name="结膜炎",
                symptoms=["眼睛红", "眼痒", "分泌物多"],
                constraints={},
                exclude_symptoms=["视力下降"],
                department="眼科", confidence=0.92
            ),
            StandardSymptomRule(
                pattern_id="STD_012", name="鼻炎",
                symptoms=["鼻塞", "流涕", "打喷嚏"],
                constraints={},
                exclude_symptoms=["头痛剧烈"],
                department="耳鼻喉科", confidence=0.90
            ),
            StandardSymptomRule(
                pattern_id="STD_013", name="牙痛",
                symptoms=["牙痛", "牙龈肿"],
                constraints={},
                exclude_symptoms=["发热"],
                department="口腔科", confidence=0.95
            ),
            StandardSymptomRule(
                pattern_id="STD_014", name="尿路感染",
                symptoms=["尿频", "尿急", "尿痛"],
                constraints={},
                exclude_symptoms=["血尿"],
                department="泌尿外科", confidence=0.90
            ),
            StandardSymptomRule(
                pattern_id="STD_015", name="月经不调",
                symptoms=["月经不规律", "经期异常"],
                constraints={},
                exclude_symptoms=["大出血", "剧烈腹痛"],
                department="妇科", confidence=0.88
            ),
            StandardSymptomRule(
                pattern_id="STD_016", name="糖尿病复诊",
                symptoms=["血糖高", "口渴", "多尿"],
                constraints={},
                exclude_symptoms=["意识障碍"],
                department="内分泌科", confidence=0.90
            ),
            StandardSymptomRule(
                pattern_id="STD_017", name="紧张性头痛",
                symptoms=["头痛", "头胀"],
                constraints={"duration_days": [1, 7]},
                exclude_symptoms=["呕吐", "视力模糊", "高热"],
                department="神经内科", confidence=0.85
            ),
            StandardSymptomRule(
                pattern_id="STD_018", name="高血压复诊",
                symptoms=["头晕", "血压高"],
                constraints={},
                exclude_symptoms=["胸痛", "呼吸困难"],
                department="心内科", confidence=0.88
            ),
            StandardSymptomRule(
                pattern_id="STD_019", name="小儿发热",
                symptoms=["发热", "咳嗽"],
                constraints={"age": [0, 14], "temperature": [37.5, 39.0]},
                exclude_symptoms=["抽搐", "呼吸困难"],
                department="儿科", confidence=0.92
            ),
            StandardSymptomRule(
                pattern_id="STD_020", name="老年体检",
                symptoms=["体检", "健康检查"],
                constraints={"age": [60, 120]},
                exclude_symptoms=[],
                department="老年病科", confidence=0.95
            ),
        ]
    
    def check_critical(
        self,
        symptoms_text: str,
        vital_signs: Optional[Dict[str, Any]] = None
    ) -> RuleMatchResult:
        """检查是否匹配危重症规则"""
        vital_signs = vital_signs or {}
        
        for rule in self.critical_rules:
            matched_keywords = []
            vital_alerts = []
            
            # 检查排除关键词
            if any(kw in symptoms_text for kw in rule.keywords_exclude):
                continue
            
            # 检查任一关键词
            any_match = False
            for kw in rule.keywords_any:
                if kw in symptoms_text:
                    any_match = True
                    matched_keywords.append(kw)
            
            if not any_match and rule.keywords_any:
                continue
            
            # 检查必须同时包含的关键词
            and_match = True
            for kw in rule.keywords_and:
                if kw in symptoms_text:
                    matched_keywords.append(kw)
                else:
                    and_match = False
                    break
            
            if not and_match and rule.keywords_and:
                continue
            
            # 检查生命体征
            for sign, condition in rule.vital_signs.items():
                if sign in vital_signs:
                    value = vital_signs[sign]
                    if "min" in condition and value >= condition["min"]:
                        vital_alerts.append({
                            "sign": sign, "value": value,
                            "message": f"{sign}异常: {value}"
                        })
                    if "max" in condition and value <= condition["max"]:
                        vital_alerts.append({
                            "sign": sign, "value": value,
                            "message": f"{sign}异常: {value}"
                        })
            
            if matched_keywords or vital_alerts:
                logger.warning(f"危重症规则命中: {rule.rule_id} - {rule.name}")
                return RuleMatchResult(
                    matched=True, result_type=RuleResult.CRITICAL,
                    rule_id=rule.rule_id, rule_name=rule.name,
                    department="急诊科", confidence=1.0, action=rule.action,
                    reasoning=f"命中危重症规则[{rule.name}]: {rule.description}",
                    matched_keywords=matched_keywords, vital_sign_alerts=vital_alerts
                )
        
        # 单独检查生命体征
        vital_alerts = self._check_vital_signs_only(vital_signs)
        if vital_alerts:
            return RuleMatchResult(
                matched=True, result_type=RuleResult.CRITICAL,
                rule_id="VS_CRITICAL", rule_name="生命体征异常",
                department="急诊科", confidence=1.0, action="直达急诊科",
                reasoning=f"生命体征严重异常: {', '.join([a['message'] for a in vital_alerts])}",
                matched_keywords=[], vital_sign_alerts=vital_alerts
            )
        
        return RuleMatchResult(
            matched=False, result_type=RuleResult.NO_MATCH,
            rule_id=None, rule_name=None, department=None,
            confidence=0.0, action=None, reasoning="未匹配危重症规则",
            matched_keywords=[], vital_sign_alerts=[]
        )
    
    def _check_vital_signs_only(self, vital_signs: Dict[str, Any]) -> List[Dict[str, Any]]:
        """单独检查生命体征"""
        alerts = []
        if "blood_pressure_sys" in vital_signs:
            v = vital_signs["blood_pressure_sys"]
            if v < 90:
                alerts.append({"sign": "收缩压", "value": v, "message": f"收缩压过低: {v}mmHg"})
            elif v > 180:
                alerts.append({"sign": "收缩压", "value": v, "message": f"收缩压过高: {v}mmHg"})
        if "heart_rate" in vital_signs:
            v = vital_signs["heart_rate"]
            if v > 120:
                alerts.append({"sign": "心率", "value": v, "message": f"心率过快: {v}次/分"})
            elif v < 50:
                alerts.append({"sign": "心率", "value": v, "message": f"心率过慢: {v}次/分"})
        if "temperature" in vital_signs:
            v = vital_signs["temperature"]
            if v > 40.0:
                alerts.append({"sign": "体温", "value": v, "message": f"高热: {v}℃"})
        if "spo2" in vital_signs:
            v = vital_signs["spo2"]
            if v < 90:
                alerts.append({"sign": "血氧", "value": v, "message": f"血氧过低: {v}%"})
        return alerts
    
    def match_standard_symptoms(
        self, symptoms_text: str,
        structured_symptoms: Optional[List[Dict[str, Any]]] = None,
        patient_info: Optional[Dict[str, Any]] = None
    ) -> RuleMatchResult:
        """匹配标准症状规则"""
        patient_info = patient_info or {}
        
        for rule in self.standard_rules:
            matched_symptoms = []
            
            if any(s in symptoms_text for s in rule.exclude_symptoms):
                continue
            
            for symptom in rule.symptoms:
                if symptom in symptoms_text:
                    matched_symptoms.append(symptom)
            
            if len(matched_symptoms) < len(rule.symptoms) / 2:
                continue
            
            if not self._check_constraints(rule.constraints, patient_info):
                continue
            
            match_ratio = len(matched_symptoms) / len(rule.symptoms)
            confidence = rule.confidence * match_ratio
            
            if confidence >= 0.7:
                logger.info(f"标准症状匹配: {rule.pattern_id} - {rule.name}")
                return RuleMatchResult(
                    matched=True, result_type=RuleResult.STANDARD,
                    rule_id=rule.pattern_id, rule_name=rule.name,
                    department=rule.department, confidence=confidence,
                    action=None,
                    reasoning=f"匹配标准症状[{rule.name}], 匹配症状: {', '.join(matched_symptoms)}",
                    matched_keywords=matched_symptoms, vital_sign_alerts=[]
                )
        
        return RuleMatchResult(
            matched=False, result_type=RuleResult.NO_MATCH,
            rule_id=None, rule_name=None, department=None,
            confidence=0.0, action=None, reasoning="未匹配标准症状规则",
            matched_keywords=[], vital_sign_alerts=[]
        )
    
    def _check_constraints(self, constraints: Dict[str, Any], patient_info: Dict[str, Any]) -> bool:
        """检查约束条件"""
        for key, value in constraints.items():
            if key == "age" and "age" in patient_info:
                age = patient_info["age"]
                if isinstance(value, list) and len(value) == 2:
                    if not (value[0] <= age <= value[1]):
                        return False
            elif key == "temperature" and "temperature" in patient_info:
                temp = patient_info["temperature"]
                if isinstance(value, list) and len(value) == 2:
                    if not (value[0] <= temp <= value[1]):
                        return False
        return True
    
    def evaluate_complexity(
        self, symptoms_text: str,
        structured_symptoms: Optional[List[Dict[str, Any]]] = None
    ) -> Tuple[float, str]:
        """评估症状复杂度"""
        score = 0.0
        reasons = []
        structured_symptoms = structured_symptoms or []
        
        symptom_count = len(structured_symptoms) if structured_symptoms else len(symptoms_text.split("，"))
        if symptom_count >= 5:
            score += 0.3
            reasons.append(f"症状较多({symptom_count}个)")
        elif symptom_count >= 3:
            score += 0.15
            reasons.append(f"症状中等({symptom_count}个)")
        
        vague_words = ["可能", "好像", "有时", "偶尔", "不太确定", "说不清"]
        vague_count = sum(1 for w in vague_words if w in symptoms_text)
        if vague_count >= 2:
            score += 0.2
            reasons.append("描述较模糊")
        elif vague_count >= 1:
            score += 0.1
            reasons.append("存在不确定描述")
        
        systems = {
            "呼吸系统": ["咳嗽", "呼吸", "胸闷", "喘"],
            "消化系统": ["腹痛", "腹泻", "恶心", "呕吐", "胃"],
            "神经系统": ["头痛", "头晕", "麻木", "抽搐"],
            "心血管": ["胸痛", "心悸", "心跳"],
            "泌尿系统": ["尿频", "尿急", "尿痛"],
            "骨骼肌肉": ["关节痛", "腰痛", "肌肉痛"],
        }
        
        involved_systems = []
        for system, keywords in systems.items():
            if any(kw in symptoms_text for kw in keywords):
                involved_systems.append(system)
        
        if len(involved_systems) >= 3:
            score += 0.3
            reasons.append(f"涉及多系统({', '.join(involved_systems)})")
        elif len(involved_systems) >= 2:
            score += 0.15
            reasons.append(f"涉及{len(involved_systems)}个系统")
        
        score = min(1.0, max(0.0, score))
        reasoning = "; ".join(reasons) if reasons else "症状相对明确"
        
        return score, reasoning


# 全局规则引擎实例
rule_engine = RuleEngine()
