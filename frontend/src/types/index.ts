/**
 * 前端类型定义
 * 智能分诊决策系统
 */

// ==================== 枚举类型 ====================

/** 分诊优先级 */
export type TriagePriority = 'P1' | 'P2' | 'P3' | 'P4';

/** 分诊状态 */
export type TriageStatus = 
  | 'pending'
  | 'questioning'
  | 'analyzing'
  | 'waiting_confirm'
  | 'confirmed'
  | 'emergency'
  | 'completed'
  | 'cancelled';

/** 消息角色 */
export type MessageRole = 'user' | 'assistant' | 'system';

/** 消息类型 */
export type MessageType = 
  | 'text'
  | 'question'
  | 'recommendation'
  | 'confirmation'
  | 'emergency_alert';

// ==================== 基础类型 ====================

/** 生命体征 */
export interface VitalSigns {
  blood_pressure_sys?: number;  // 收缩压
  blood_pressure_dia?: number;  // 舒张压
  heart_rate?: number;          // 心率
  temperature?: number;         // 体温
  spo2?: number;                // 血氧饱和度
  respiratory_rate?: number;    // 呼吸频率
}

/** 设备信息 */
export interface DeviceInfo {
  fingerprint?: string;
  user_agent?: string;
  ip_address?: string;
}

/** 症状 */
export interface Symptom {
  name: string;
  duration?: string;
  severity?: '轻度' | '中度' | '重度';
  description?: string;
}

// ==================== 科室推荐 ====================

/** 科室推荐 */
export interface DepartmentRecommendation {
  department_code: string;
  department_name: string;
  confidence: number;
  reasoning: string;
  matched_symptoms: string[];
  rank: number;
}

/** 风险评估 */
export interface RiskAssessment {
  level: 'low' | 'medium' | 'high' | 'critical';
  warning_signs: string[];
  guidance: string;
}

// ==================== 请求类型 ====================

/** 开始分诊请求 */
export interface TriageStartRequest {
  patient_id: string;
  chief_complaint: string;
  vital_signs?: VitalSigns;
  device_info?: DeviceInfo;
}

/** 发送消息请求 */
export interface TriageMessageRequest {
  session_id: string;
  message: string;
}

/** 选择科室请求 */
export interface DepartmentSelectRequest {
  session_id: string;
  department_code: string;
  doctor_id?: string;
}

/** 确认分诊请求 */
export interface TriageConfirmRequest {
  session_id: string;
  checkboxes: boolean[];
  selected_department: string;
  selected_doctor?: string;
  device_info?: DeviceInfo;
}

// ==================== 响应类型 ====================

/** 分诊结果响应 */
export interface TriageResultResponse {
  session_id: string;
  priority: TriagePriority;
  status: TriageStatus;
  is_critical: boolean;
  recommendations: DepartmentRecommendation[];
  primary_recommendation?: DepartmentRecommendation;
  ai_reasoning?: string;
  complexity_score?: number;
  risk_assessment?: RiskAssessment;
  requires_confirmation: boolean;
  confirmation_items: string[];
  response_time_ms?: number;
  created_at: string;
}

/** 消息响应 */
export interface TriageMessageResponse {
  session_id: string;
  message_id: string;
  role: MessageRole;
  content: string;
  message_type: MessageType;
  options?: string[];
  metadata?: Record<string, unknown>;
  created_at: string;
}

/** 紧急警报响应 */
export interface EmergencyAlertResponse {
  session_id: string;
  alert_type: string;
  message: string;
  action_required: string;
  trigger_reasons: string[];
  emergency_location?: string;
  navigation_url?: string;
  nurse_notified: boolean;
  emergency_team_notified: boolean;
  created_at: string;
}

// ==================== 挂号相关 ====================

/** 挂号请求 */
export interface RegistrationRequest {
  session_id: string;
  patient_id: string;
  department_code: string;
  doctor_id?: string;
  visit_date?: string;
  time_slot?: string;
}

/** 挂号结果响应 */
export interface RegistrationResultResponse {
  success: boolean;
  order_id?: string;
  department_name?: string;
  doctor_name?: string;
  visit_date?: string;
  time_slot?: string;
  queue_number?: number;
  fee?: number;
  payment_status?: string;
  error_code?: string;
  error_message?: string;
  alternatives?: AlternativeOption[];
  created_at: string;
}

/** 备选方案 */
export interface AlternativeOption {
  type: 'same_department_other_doctor' | 'related_department' | 'reschedule' | 'online_consultation';
  department_code?: string;
  department_name?: string;
  doctor_id?: string;
  doctor_name?: string;
  date?: string;
  fee?: number;
  description: string;
}

// ==================== 对话消息 ====================

/** 对话消息 */
export interface ChatMessage {
  id: string;
  role: MessageRole;
  content: string;
  type: MessageType;
  options?: string[];
  metadata?: Record<string, unknown>;
  timestamp: Date;
}

// ==================== 状态管理 ====================

/** 分诊会话状态 */
export interface TriageSession {
  sessionId: string | null;
  patientId: string;
  status: TriageStatus;
  priority: TriagePriority | null;
  isCritical: boolean;
  messages: ChatMessage[];
  recommendations: DepartmentRecommendation[];
  primaryRecommendation: DepartmentRecommendation | null;
  riskAssessment: RiskAssessment | null;
  confirmationItems: string[];
  confirmedItems: boolean[];
  selectedDepartment: string | null;
  selectedDoctor: string | null;
  isLoading: boolean;
  error: string | null;
}
