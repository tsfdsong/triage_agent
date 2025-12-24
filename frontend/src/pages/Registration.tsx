/**
 * 挂号页面
 * 展示挂号结果和后续操作
 */

import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowLeft,
  CheckCircle2,
  Calendar,
  Clock,
  MapPin,
  User,
  CreditCard,
  ChevronRight,
  AlertCircle,
} from 'lucide-react';
import { useTriageStore } from '@/stores/triageStore';
import * as api from '@/services/api';

const RegistrationPage: React.FC = () => {
  const navigate = useNavigate();
  const { sessionId, patientId, selectedDepartment, primaryRecommendation, reset } = useTriageStore();
  
  const [isLoading, setIsLoading] = useState(true);
  const [result, setResult] = useState<{
    success: boolean;
    orderId?: string;
    departmentName?: string;
    doctorName?: string;
    visitDate?: string;
    timeSlot?: string;
    queueNumber?: number;
    fee?: number;
    error?: string;
  } | null>(null);

  // 创建挂号
  useEffect(() => {
    const createRegistration = async () => {
      if (!sessionId || !patientId || !selectedDepartment) {
        navigate('/triage');
        return;
      }

      try {
        const res = await api.createRegistration({
          session_id: sessionId,
          patient_id: patientId,
          department_code: selectedDepartment,
        });

        setResult({
          success: res.success,
          orderId: res.order_id,
          departmentName: res.department_name,
          doctorName: res.doctor_name,
          visitDate: res.visit_date,
          timeSlot: res.time_slot,
          queueNumber: res.queue_number,
          fee: res.fee,
          error: res.error_message,
        });
      } catch (error) {
        setResult({
          success: false,
          error: '挂号请求失败，请重试',
        });
      } finally {
        setIsLoading(false);
      }
    };

    createRegistration();
  }, [sessionId, patientId, selectedDepartment, navigate]);

  // 返回首页
  const handleBackHome = () => {
    reset();
    navigate('/');
  };

  // 加载中
  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <motion.div
            animate={{ rotate: 360 }}
            transition={{ repeat: Infinity, duration: 1, ease: 'linear' }}
            className="w-12 h-12 border-4 border-primary-200 border-t-primary-500 rounded-full mx-auto mb-4"
          />
          <p className="text-gray-600">正在为您挂号...</p>
        </div>
      </div>
    );
  }

  // 挂号失败
  if (!result?.success) {
    return (
      <div className="min-h-screen bg-gray-50">
        <header className="bg-white border-b sticky top-0 z-10">
          <div className="flex items-center justify-between px-4 py-3">
            <button
              onClick={() => navigate('/triage')}
              className="w-10 h-10 rounded-full hover:bg-gray-100 flex items-center justify-center"
            >
              <ArrowLeft className="w-5 h-5 text-gray-600" />
            </button>
            <h1 className="font-semibold text-gray-800">挂号结果</h1>
            <div className="w-10" />
          </div>
        </header>

        <div className="p-6">
          <div className="bg-white rounded-2xl p-6 text-center">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-danger-100 flex items-center justify-center">
              <AlertCircle className="w-8 h-8 text-danger-500" />
            </div>
            <h2 className="text-xl font-semibold text-gray-800 mb-2">挂号失败</h2>
            <p className="text-gray-500 mb-6">{result?.error || '请稍后重试'}</p>
            <button
              onClick={() => navigate('/triage')}
              className="w-full py-3 bg-primary-500 text-white rounded-xl font-medium"
            >
              重新选择
            </button>
          </div>
        </div>
      </div>
    );
  }

  // 挂号成功
  return (
    <div className="min-h-screen bg-gray-50">
      {/* 成功头部 */}
      <div className="bg-success-500 text-white pt-8 pb-12 px-6 text-center">
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ type: 'spring', stiffness: 200 }}
          className="w-20 h-20 mx-auto mb-4 rounded-full bg-white flex items-center justify-center"
        >
          <CheckCircle2 className="w-12 h-12 text-success-500" />
        </motion.div>
        <motion.h1
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="text-2xl font-bold"
        >
          挂号成功
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          className="text-success-100 mt-2"
        >
          订单号：{result.orderId}
        </motion.p>
      </div>

      {/* 挂号信息卡片 */}
      <div className="px-4 -mt-6">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="bg-white rounded-2xl shadow-lg overflow-hidden"
        >
          {/* 科室信息 */}
          <div className="p-4 border-b">
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-xl bg-primary-100 flex items-center justify-center">
                <MapPin className="w-7 h-7 text-primary-500" />
              </div>
              <div>
                <h2 className="text-xl font-semibold text-gray-800">
                  {result.departmentName}
                </h2>
                <p className="text-gray-500">{result.doctorName}</p>
              </div>
            </div>
          </div>

          {/* 详细信息 */}
          <div className="p-4 space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3 text-gray-600">
                <Calendar className="w-5 h-5" />
                <span>就诊日期</span>
              </div>
              <span className="font-medium text-gray-800">
                {result.visitDate ? new Date(result.visitDate).toLocaleDateString('zh-CN') : '今日'}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3 text-gray-600">
                <Clock className="w-5 h-5" />
                <span>就诊时段</span>
              </div>
              <span className="font-medium text-gray-800">{result.timeSlot}</span>
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3 text-gray-600">
                <User className="w-5 h-5" />
                <span>排队序号</span>
              </div>
              <span className="text-2xl font-bold text-primary-500">
                {result.queueNumber}
              </span>
            </div>

            <div className="flex items-center justify-between pt-4 border-t">
              <div className="flex items-center gap-3 text-gray-600">
                <CreditCard className="w-5 h-5" />
                <span>挂号费用</span>
              </div>
              <span className="text-xl font-semibold text-gray-800">
                ¥{result.fee}
              </span>
            </div>
          </div>
        </motion.div>
      </div>

      {/* 操作按钮 */}
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.5 }}
        className="px-4 mt-6 space-y-3"
      >
        <button className="w-full flex items-center justify-between p-4 bg-white rounded-xl shadow-sm">
          <div className="flex items-center gap-3">
            <MapPin className="w-5 h-5 text-gray-500" />
            <span className="text-gray-700">查看就诊位置</span>
          </div>
          <ChevronRight className="w-5 h-5 text-gray-400" />
        </button>

        <button className="w-full flex items-center justify-between p-4 bg-white rounded-xl shadow-sm">
          <div className="flex items-center gap-3">
            <Calendar className="w-5 h-5 text-gray-500" />
            <span className="text-gray-700">添加到日历</span>
          </div>
          <ChevronRight className="w-5 h-5 text-gray-400" />
        </button>
      </motion.div>

      {/* 底部按钮 */}
      <div className="fixed bottom-0 left-0 right-0 p-4 bg-white border-t">
        <button
          onClick={handleBackHome}
          className="w-full py-4 bg-primary-500 text-white rounded-xl font-medium"
        >
          返回首页
        </button>
      </div>
    </div>
  );
};

export default RegistrationPage;
