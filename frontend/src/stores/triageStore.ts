/**
 * 状态管理
 * 使用Zustand管理全局状态
 */

import { create } from 'zustand';
import type {
  TriageSession,
  TriageStatus,
  TriagePriority,
  ChatMessage,
  DepartmentRecommendation,
  RiskAssessment,
  MessageType,
} from '@/types';
import * as api from '@/services/api';

interface TriageStore extends TriageSession {
  // 操作方法
  setPatientId: (id: string) => void;
  startTriage: (chiefComplaint: string) => Promise<void>;
  sendMessage: (message: string) => Promise<void>;
  selectDepartment: (departmentCode: string, doctorId?: string) => Promise<void>;
  confirmTriage: () => Promise<void>;
  toggleConfirmItem: (index: number) => void;
  reset: () => void;
  addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
}

// 初始状态
const initialState: TriageSession = {
  sessionId: null,
  patientId: '',
  status: 'pending',
  priority: null,
  isCritical: false,
  messages: [],
  recommendations: [],
  primaryRecommendation: null,
  riskAssessment: null,
  confirmationItems: [],
  confirmedItems: [],
  selectedDepartment: null,
  selectedDoctor: null,
  isLoading: false,
  error: null,
};

// 生成消息ID
const generateMessageId = () => `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;

export const useTriageStore = create<TriageStore>((set, get) => ({
  ...initialState,

  setPatientId: (id: string) => {
    set({ patientId: id });
  },

  addMessage: (message) => {
    const newMessage: ChatMessage = {
      id: generateMessageId(),
      timestamp: new Date(),
      ...message,
    };
    set((state) => ({
      messages: [...state.messages, newMessage],
    }));
  },

  startTriage: async (chiefComplaint: string) => {
    const { patientId, addMessage } = get();
    
    if (!patientId) {
      set({ error: '请先输入患者ID' });
      return;
    }

    set({ isLoading: true, error: null });

    // 添加用户消息
    addMessage({
      role: 'user',
      content: chiefComplaint,
      type: 'text',
    });

    try {
      const result = await api.startTriage({
        patient_id: patientId,
        chief_complaint: chiefComplaint,
      });

      // 更新状态
      set({
        sessionId: result.session_id,
        status: result.status as TriageStatus,
        priority: result.priority as TriagePriority,
        isCritical: result.is_critical,
        recommendations: result.recommendations,
        primaryRecommendation: result.primary_recommendation || null,
        riskAssessment: result.risk_assessment || null,
        confirmationItems: result.confirmation_items,
        confirmedItems: new Array(result.confirmation_items.length).fill(false),
        isLoading: false,
      });

      // 添加系统响应消息
      if (result.is_critical) {
        addMessage({
          role: 'system',
          content: `⚠️ 检测到危重症状！请立即前往急诊科。`,
          type: 'emergency_alert',
        });
      } else if (result.recommendations.length > 0) {
        const primary = result.primary_recommendation || result.recommendations[0];
        addMessage({
          role: 'assistant',
          content: `根据您的症状描述，建议您前往 **${primary.department_name}** 就诊。\n\n匹配度：${(primary.confidence * 100).toFixed(0)}%\n理由：${primary.reasoning}`,
          type: 'recommendation',
        });
      }
    } catch (error) {
      console.error('分诊失败:', error);
      set({
        isLoading: false,
        error: '分诊请求失败，请重试',
      });
      addMessage({
        role: 'system',
        content: '抱歉，分诊过程出现问题，请重试或联系客服。',
        type: 'text',
      });
    }
  },

  sendMessage: async (message: string) => {
    const { sessionId, addMessage } = get();
    
    if (!sessionId) {
      set({ error: '会话不存在' });
      return;
    }

    set({ isLoading: true });

    // 添加用户消息
    addMessage({
      role: 'user',
      content: message,
      type: 'text',
    });

    try {
      const result = await api.sendMessage({
        session_id: sessionId,
        message,
      });

      set({ isLoading: false });

      // 添加助手回复
      addMessage({
        role: result.role as 'assistant',
        content: result.content,
        type: result.message_type as MessageType,
        options: result.options,
        metadata: result.metadata as Record<string, unknown>,
      });
    } catch (error) {
      console.error('发送消息失败:', error);
      set({ isLoading: false, error: '发送失败' });
    }
  },

  selectDepartment: async (departmentCode: string, doctorId?: string) => {
    const { sessionId } = get();
    
    if (!sessionId) return;

    set({ isLoading: true });

    try {
      const result = await api.selectDepartment({
        session_id: sessionId,
        department_code: departmentCode,
        doctor_id: doctorId,
      });

      set({
        selectedDepartment: departmentCode,
        selectedDoctor: doctorId || null,
        primaryRecommendation: result.primary_recommendation || null,
        status: result.status as TriageStatus,
        isLoading: false,
      });
    } catch (error) {
      console.error('选择科室失败:', error);
      set({ isLoading: false, error: '选择失败' });
    }
  },

  toggleConfirmItem: (index: number) => {
    set((state) => {
      const newConfirmedItems = [...state.confirmedItems];
      newConfirmedItems[index] = !newConfirmedItems[index];
      return { confirmedItems: newConfirmedItems };
    });
  },

  confirmTriage: async () => {
    const { sessionId, confirmedItems, selectedDepartment, selectedDoctor, addMessage } = get();
    
    if (!sessionId || !selectedDepartment) {
      set({ error: '请先选择科室' });
      return;
    }

    if (!confirmedItems.every(Boolean)) {
      set({ error: '请勾选所有确认项' });
      return;
    }

    set({ isLoading: true });

    try {
      const result = await api.confirmTriage({
        session_id: sessionId,
        checkboxes: confirmedItems,
        selected_department: selectedDepartment,
        selected_doctor: selectedDoctor || undefined,
      });

      set({
        status: result.status as TriageStatus,
        isLoading: false,
      });

      addMessage({
        role: 'system',
        content: '✅ 分诊确认成功！正在为您跳转到挂号页面...',
        type: 'text',
      });
    } catch (error) {
      console.error('确认失败:', error);
      set({ isLoading: false, error: '确认失败' });
    }
  },

  reset: () => {
    set(initialState);
  },
}));
