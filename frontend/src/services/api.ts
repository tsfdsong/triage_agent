/**
 * API服务
 * 封装后端API调用
 */

import axios, { AxiosInstance, AxiosError } from 'axios';
import type {
  TriageStartRequest,
  TriageMessageRequest,
  DepartmentSelectRequest,
  TriageConfirmRequest,
  TriageResultResponse,
  TriageMessageResponse,
  RegistrationRequest,
  RegistrationResultResponse,
} from '@/types';

// API基础配置
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1';

// 创建axios实例
const apiClient: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// 请求拦截器
apiClient.interceptors.request.use(
  (config) => {
    // 可以在这里添加认证token等
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
apiClient.interceptors.response.use(
  (response) => {
    return response;
  },
  (error: AxiosError) => {
    // 统一错误处理
    if (error.response) {
      const status = error.response.status;
      if (status === 401) {
        // 未授权，跳转登录
        console.error('未授权访问');
      } else if (status === 500) {
        console.error('服务器错误');
      }
    }
    return Promise.reject(error);
  }
);

// ==================== 分诊API ====================

/** 开始分诊 */
export async function startTriage(
  request: TriageStartRequest
): Promise<TriageResultResponse> {
  const response = await apiClient.post<TriageResultResponse>(
    '/triage/start',
    request
  );
  return response.data;
}

/** 发送消息 */
export async function sendMessage(
  request: TriageMessageRequest
): Promise<TriageMessageResponse> {
  const response = await apiClient.post<TriageMessageResponse>(
    '/triage/message',
    request
  );
  return response.data;
}

/** 选择科室 */
export async function selectDepartment(
  request: DepartmentSelectRequest
): Promise<TriageResultResponse> {
  const response = await apiClient.post<TriageResultResponse>(
    '/triage/select-department',
    request
  );
  return response.data;
}

/** 确认分诊 */
export async function confirmTriage(
  request: TriageConfirmRequest
): Promise<TriageResultResponse> {
  const response = await apiClient.post<TriageResultResponse>(
    '/triage/confirm',
    request
  );
  return response.data;
}

/** 获取分诊结果 */
export async function getTriageResult(
  sessionId: string
): Promise<TriageResultResponse> {
  const response = await apiClient.get<TriageResultResponse>(
    `/triage/${sessionId}`
  );
  return response.data;
}

/** 获取对话历史 */
export async function getMessages(
  sessionId: string
): Promise<{ session_id: string; messages: unknown[]; total: number }> {
  const response = await apiClient.get(`/triage/${sessionId}/messages`);
  return response.data;
}

// ==================== 挂号API ====================

/** 创建挂号 */
export async function createRegistration(
  request: RegistrationRequest
): Promise<RegistrationResultResponse> {
  const response = await apiClient.post<RegistrationResultResponse>(
    '/registration/create',
    request
  );
  return response.data;
}

/** 获取科室列表 */
export async function getDepartments(): Promise<{
  departments: Array<{
    code: string;
    name: string;
    doctor_count: number;
    has_available: boolean;
  }>;
}> {
  const response = await apiClient.get('/registration/departments');
  return response.data;
}

/** 获取科室医生列表 */
export async function getDoctors(departmentCode: string): Promise<{
  department_code: string;
  department_name: string;
  doctors: Array<{
    id: string;
    name: string;
    title: string;
    fee: number;
    available_slots: string[];
    remaining_slots: number;
  }>;
}> {
  const response = await apiClient.get(
    `/registration/departments/${departmentCode}/doctors`
  );
  return response.data;
}

/** 获取订单详情 */
export async function getOrder(orderId: string): Promise<{
  order_id: string;
  status: string;
  department_name: string;
  doctor_name: string;
  visit_date: string;
  time_slot: string;
  queue_number: number;
  fee: number;
  payment_status: string;
}> {
  const response = await apiClient.get(`/registration/orders/${orderId}`);
  return response.data;
}

/** 取消订单 */
export async function cancelOrder(orderId: string): Promise<{
  success: boolean;
  order_id: string;
  refund_status: string;
  message: string;
}> {
  const response = await apiClient.post(`/registration/orders/${orderId}/cancel`);
  return response.data;
}

// ==================== 系统API ====================

/** 健康检查 */
export async function healthCheck(): Promise<{
  status: string;
  version: string;
  service: string;
  environment: string;
}> {
  const response = await apiClient.get('/health');
  return response.data;
}

export default apiClient;
