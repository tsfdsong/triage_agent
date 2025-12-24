/**
 * 紧急警报组件
 * P1危重症时显示的紧急警报界面
 */

import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import { AlertTriangle, Phone, MapPin, Clock, ArrowRight } from 'lucide-react';

interface EmergencyAlertProps {
  reason?: string;
  onNavigate?: () => void;
}

const EmergencyAlert: React.FC<EmergencyAlertProps> = ({ reason, onNavigate }) => {
  const [seconds, setSeconds] = useState(0);

  // 计时器
  useEffect(() => {
    const timer = setInterval(() => {
      setSeconds((s) => s + 1);
    }, 1000);
    return () => clearInterval(timer);
  }, []);

  // 格式化时间
  const formatTime = (s: number) => {
    const mins = Math.floor(s / 60);
    const secs = s % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      className="fixed inset-0 z-50 bg-danger-600 flex flex-col"
    >
      {/* 警报头部 */}
      <div className="flex-shrink-0 p-4 bg-danger-700">
        <div className="flex items-center justify-center gap-3">
          <motion.div
            animate={{ scale: [1, 1.2, 1] }}
            transition={{ repeat: Infinity, duration: 1 }}
          >
            <AlertTriangle className="w-8 h-8 text-white" />
          </motion.div>
          <h1 className="text-2xl font-bold text-white">紧急警报</h1>
        </div>
      </div>

      {/* 主要内容 */}
      <div className="flex-1 flex flex-col items-center justify-center p-6 text-center">
        {/* 脉冲动画 */}
        <motion.div
          className="relative mb-8"
          animate={{ scale: [1, 1.1, 1] }}
          transition={{ repeat: Infinity, duration: 1.5 }}
        >
          <div className="absolute inset-0 bg-white/20 rounded-full animate-ping" />
          <div className="relative w-32 h-32 bg-white rounded-full flex items-center justify-center">
            <AlertTriangle className="w-16 h-16 text-danger-600" />
          </div>
        </motion.div>

        {/* 警报信息 */}
        <h2 className="text-3xl font-bold text-white mb-4">
          检测到危重症状
        </h2>
        
        {reason && (
          <p className="text-lg text-danger-100 mb-6 max-w-md">
            {reason}
          </p>
        )}

        {/* 指引信息 */}
        <div className="w-full max-w-md space-y-4 mb-8">
          <div className="bg-white/10 rounded-xl p-4 backdrop-blur">
            <div className="flex items-center gap-3">
              <MapPin className="w-6 h-6 text-white flex-shrink-0" />
              <div className="text-left">
                <p className="text-white font-medium">请立即前往</p>
                <p className="text-2xl font-bold text-white">急诊科 - 1层急诊大厅</p>
              </div>
            </div>
          </div>

          <div className="bg-white/10 rounded-xl p-4 backdrop-blur">
            <div className="flex items-center gap-3">
              <Clock className="w-6 h-6 text-white flex-shrink-0" />
              <div className="text-left">
                <p className="text-white font-medium">等待时间</p>
                <p className="text-2xl font-bold text-white">{formatTime(seconds)}</p>
              </div>
            </div>
          </div>
        </div>

        {/* 状态提示 */}
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          className="flex items-center gap-2 text-danger-100 mb-4"
        >
          <motion.div
            animate={{ opacity: [1, 0.3, 1] }}
            transition={{ repeat: Infinity, duration: 1 }}
            className="w-3 h-3 bg-white rounded-full"
          />
          <span>已通知急诊科和急救小组</span>
        </motion.div>
      </div>

      {/* 底部按钮 */}
      <div className="flex-shrink-0 p-4 space-y-3">
        <button
          onClick={onNavigate}
          className="w-full py-4 bg-white text-danger-600 rounded-xl font-bold text-lg flex items-center justify-center gap-2 active:bg-gray-100 transition-colors"
        >
          <MapPin className="w-5 h-5" />
          导航到急诊科
          <ArrowRight className="w-5 h-5" />
        </button>

        <a
          href="tel:120"
          className="w-full py-4 bg-danger-800 text-white rounded-xl font-bold text-lg flex items-center justify-center gap-2 active:bg-danger-900 transition-colors"
        >
          <Phone className="w-5 h-5" />
          拨打急救电话 120
        </a>
      </div>

      {/* 底部提示 */}
      <div className="flex-shrink-0 p-4 bg-danger-700 text-center">
        <p className="text-sm text-danger-200">
          如情况紧急，请保持冷静，等待医护人员到达
        </p>
      </div>
    </motion.div>
  );
};

export default EmergencyAlert;
