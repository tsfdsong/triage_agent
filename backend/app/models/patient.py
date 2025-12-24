# -*- coding: utf-8 -*-
"""
患者数据模型
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, ForeignKey, Boolean, Float
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class Patient(Base):
    """患者基本信息表"""
    
    __tablename__ = "patients"
    
    id = Column(String(64), primary_key=True, comment="患者ID")
    name = Column(String(100), nullable=False, comment="姓名")
    id_card = Column(String(18), unique=True, nullable=True, comment="身份证号")
    phone = Column(String(20), nullable=True, comment="手机号")
    gender = Column(String(10), nullable=True, comment="性别")
    birth_date = Column(DateTime, nullable=True, comment="出生日期")
    age = Column(Integer, nullable=True, comment="年龄")
    
    # 基础健康信息
    blood_type = Column(String(10), nullable=True, comment="血型")
    allergies = Column(JSON, nullable=True, comment="过敏史")
    chronic_diseases = Column(JSON, nullable=True, comment="慢性病史")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, comment="更新时间")
    
    # 关联
    histories = relationship("PatientHistory", back_populates="patient")
    triage_sessions = relationship("TriageSession", back_populates="patient")
    
    def __repr__(self):
        return f"<Patient(id={self.id}, name={self.name})>"


class PatientHistory(Base):
    """患者病历历史表"""
    
    __tablename__ = "patient_histories"
    
    id = Column(String(64), primary_key=True, comment="病历ID")
    patient_id = Column(String(64), ForeignKey("patients.id"), nullable=False, comment="患者ID")
    
    # 就诊信息
    visit_date = Column(DateTime, nullable=False, comment="就诊日期")
    department = Column(String(100), nullable=False, comment="就诊科室")
    doctor_name = Column(String(100), nullable=True, comment="接诊医生")
    
    # 诊断信息
    chief_complaint = Column(Text, nullable=True, comment="主诉")
    diagnosis = Column(Text, nullable=True, comment="诊断")
    diagnosis_code = Column(String(50), nullable=True, comment="诊断编码(ICD-10)")
    
    # 生命体征
    vital_signs = Column(JSON, nullable=True, comment="生命体征")
    # 格式: {"blood_pressure": "120/80", "heart_rate": 72, "temperature": 36.5, "spo2": 98}
    
    # 治疗方案
    treatment = Column(Text, nullable=True, comment="治疗方案")
    prescriptions = Column(JSON, nullable=True, comment="处方")
    
    # 元数据
    created_at = Column(DateTime, default=datetime.utcnow, comment="创建时间")
    
    # 关联
    patient = relationship("Patient", back_populates="histories")
    
    def __repr__(self):
        return f"<PatientHistory(id={self.id}, patient_id={self.patient_id})>"


class VitalSigns(Base):
    """生命体征记录表"""
    
    __tablename__ = "vital_signs"
    
    id = Column(String(64), primary_key=True, comment="记录ID")
    patient_id = Column(String(64), ForeignKey("patients.id"), nullable=False, comment="患者ID")
    session_id = Column(String(64), nullable=True, comment="分诊会话ID")
    
    # 生命体征数据
    blood_pressure_sys = Column(Integer, nullable=True, comment="收缩压")
    blood_pressure_dia = Column(Integer, nullable=True, comment="舒张压")
    heart_rate = Column(Integer, nullable=True, comment="心率")
    temperature = Column(Float, nullable=True, comment="体温")
    spo2 = Column(Integer, nullable=True, comment="血氧饱和度")
    respiratory_rate = Column(Integer, nullable=True, comment="呼吸频率")
    
    # 是否异常
    is_abnormal = Column(Boolean, default=False, comment="是否异常")
    abnormal_items = Column(JSON, nullable=True, comment="异常项目")
    
    # 元数据
    recorded_at = Column(DateTime, default=datetime.utcnow, comment="记录时间")
    source = Column(String(50), nullable=True, comment="数据来源(设备/手动)")
    
    def __repr__(self):
        return f"<VitalSigns(id={self.id}, patient_id={self.patient_id})>"
    
    def check_critical(self) -> dict:
        """
        检查是否有危重指标
        
        Returns:
            {"is_critical": bool, "items": [...]}
        """
        critical_items = []
        
        # 血压检查
        if self.blood_pressure_sys is not None:
            if self.blood_pressure_sys < 90 or self.blood_pressure_sys > 180:
                critical_items.append({
                    "item": "blood_pressure_sys",
                    "value": self.blood_pressure_sys,
                    "message": f"收缩压异常: {self.blood_pressure_sys}mmHg"
                })
        
        # 心率检查
        if self.heart_rate is not None:
            if self.heart_rate > 120 or self.heart_rate < 50:
                critical_items.append({
                    "item": "heart_rate",
                    "value": self.heart_rate,
                    "message": f"心率异常: {self.heart_rate}次/分"
                })
        
        # 体温检查
        if self.temperature is not None:
            if self.temperature > 40.0:
                critical_items.append({
                    "item": "temperature",
                    "value": self.temperature,
                    "message": f"高热: {self.temperature}℃"
                })
        
        # 血氧检查
        if self.spo2 is not None:
            if self.spo2 < 90:
                critical_items.append({
                    "item": "spo2",
                    "value": self.spo2,
                    "message": f"血氧过低: {self.spo2}%"
                })
        
        return {
            "is_critical": len(critical_items) > 0,
            "items": critical_items
        }
