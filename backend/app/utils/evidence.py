# -*- coding: utf-8 -*-
"""
证据链工具
用于生成和管理法律合规所需的证据记录
"""

import hashlib
import json
from datetime import datetime
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field, asdict
import uuid


@dataclass
class EvidenceRecord:
    """证据记录"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    session_id: str = ""
    evidence_type: str = ""  # ai_recommendation, patient_confirmation, consent
    content: Dict[str, Any] = field(default_factory=dict)
    content_hash: str = ""
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    # 设备信息
    device_fingerprint: Optional[str] = None
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    # 验证信息
    consent_version: str = "v1.0"
    legal_disclaimer_shown: bool = True
    
    def __post_init__(self):
        if not self.content_hash and self.content:
            self.content_hash = self._compute_hash(self.content)
    
    @staticmethod
    def _compute_hash(content: Dict[str, Any]) -> str:
        """计算内容的SHA256哈希"""
        content_str = json.dumps(content, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(content_str.encode()).hexdigest()
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)


class EvidenceBuilder:
    """
    证据构建器
    用于在分诊过程中收集和构建完整的证据链
    """
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.records: List[EvidenceRecord] = []
        self.timeline: List[Dict[str, Any]] = []
    
    def add_ai_recommendation(
        self,
        recommendations: List[Dict[str, Any]],
        reasoning: str,
        confidence_scores: Dict[str, float],
    ) -> EvidenceRecord:
        """
        添加AI推荐证据
        """
        content = {
            "recommendations": recommendations,
            "reasoning": reasoning,
            "confidence_scores": confidence_scores,
            "model_version": "v1.0",  # 应该从配置获取
            "timestamp": datetime.utcnow().isoformat(),
        }
        
        record = EvidenceRecord(
            session_id=self.session_id,
            evidence_type="ai_recommendation",
            content=content,
        )
        
        self.records.append(record)
        self._add_timeline_event("ai_recommendation", "AI给出分诊建议")
        
        return record
    
    def add_patient_confirmation(
        self,
        checkboxes: List[bool],
        selected_department: str,
        device_info: Dict[str, Any] = None,
    ) -> EvidenceRecord:
        """
        添加患者确认证据
        """
        device_info = device_info or {}
        
        content = {
            "checkboxes": checkboxes,
            "all_checked": all(checkboxes),
            "selected_department": selected_department,
            "click_timestamp": datetime.utcnow().isoformat(),
            "confirmation_items": [
                "我已阅读并理解以上建议",
                "我了解此建议仅供参考，不构成医疗诊断",
                "我确认以上信息无误",
            ],
        }
        
        record = EvidenceRecord(
            session_id=self.session_id,
            evidence_type="patient_confirmation",
            content=content,
            device_fingerprint=device_info.get("fingerprint"),
            ip_address=device_info.get("ip_address"),
            user_agent=device_info.get("user_agent"),
        )
        
        self.records.append(record)
        self._add_timeline_event("patient_confirmation", f"患者确认选择: {selected_department}")
        
        return record
    
    def add_consent_record(
        self,
        consent_type: str,
        consent_text: str,
        is_confirmed: bool,
        device_info: Dict[str, Any] = None,
    ) -> EvidenceRecord:
        """
        添加知情同意记录
        """
        device_info = device_info or {}
        
        content = {
            "consent_type": consent_type,
            "consent_text": consent_text,
            "is_confirmed": is_confirmed,
            "confirmed_at": datetime.utcnow().isoformat() if is_confirmed else None,
        }
        
        record = EvidenceRecord(
            session_id=self.session_id,
            evidence_type="consent",
            content=content,
            device_fingerprint=device_info.get("fingerprint"),
            ip_address=device_info.get("ip_address"),
        )
        
        self.records.append(record)
        self._add_timeline_event("consent", f"知情同意: {consent_type}")
        
        return record
    
    def add_emergency_trigger(
        self,
        trigger_reason: str,
        trigger_rules: List[str],
        vital_signs: Dict[str, Any] = None,
    ) -> EvidenceRecord:
        """
        添加紧急触发记录
        """
        content = {
            "trigger_reason": trigger_reason,
            "trigger_rules": trigger_rules,
            "vital_signs": vital_signs,
            "triggered_at": datetime.utcnow().isoformat(),
        }
        
        record = EvidenceRecord(
            session_id=self.session_id,
            evidence_type="emergency_trigger",
            content=content,
        )
        
        self.records.append(record)
        self._add_timeline_event("emergency", f"触发紧急处理: {trigger_reason}")
        
        return record
    
    def _add_timeline_event(self, event_type: str, description: str):
        """添加时间线事件"""
        self.timeline.append({
            "type": event_type,
            "description": description,
            "timestamp": datetime.utcnow().isoformat(),
        })
    
    def get_evidence_chain(self) -> Dict[str, Any]:
        """
        获取完整的证据链
        """
        # 计算整个证据链的哈希
        all_hashes = [r.content_hash for r in self.records]
        chain_hash = hashlib.sha256(
            "".join(all_hashes).encode()
        ).hexdigest()
        
        return {
            "session_id": self.session_id,
            "chain_hash": chain_hash,
            "record_count": len(self.records),
            "records": [r.to_dict() for r in self.records],
            "timeline": self.timeline,
            "generated_at": datetime.utcnow().isoformat(),
            "version": "1.0",
        }
    
    def verify_chain(self) -> bool:
        """
        验证证据链完整性
        """
        for record in self.records:
            expected_hash = EvidenceRecord._compute_hash(record.content)
            if record.content_hash != expected_hash:
                return False
        return True


def create_evidence_record(
    session_id: str,
    evidence_type: str,
    content: Dict[str, Any],
    device_info: Dict[str, Any] = None,
) -> EvidenceRecord:
    """
    创建单个证据记录
    """
    device_info = device_info or {}
    
    return EvidenceRecord(
        session_id=session_id,
        evidence_type=evidence_type,
        content=content,
        device_fingerprint=device_info.get("fingerprint"),
        ip_address=device_info.get("ip_address"),
        user_agent=device_info.get("user_agent"),
    )
