/**
 * 确认对话框组件
 * 实现三重确认机制
 */

import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { CheckCircle2, AlertTriangle, X, Loader2 } from 'lucide-react';
import { useTriageStore } from '@/stores/triageStore';

interface ConfirmDialogProps {
  isOpen: boolean;
  onClose: () => void;
}

const ConfirmDialog: React.FC<ConfirmDialogProps> = ({ isOpen, onClose }) => {
  const {
    confirmationItems,
    confirmedItems,
    toggleConfirmItem,
    confirmTriage,
    primaryRecommendation,
    riskAssessment,
    isLoading,
    error,
  } = useTriageStore();

  // 检查是否所有项都已确认
  const allConfirmed = confirmedItems.length > 0 && confirmedItems.every(Boolean);

  // 处理确认
  const handleConfirm = async () => {
    await confirmTriage();
    if (!error) {
      onClose();
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* 背景遮罩 */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/50 z-40"
          />

          {/* 对话框 */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 20 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 20 }}
            className="fixed inset-x-4 top-1/2 -translate-y-1/2 max-w-lg mx-auto bg-white rounded-2xl shadow-xl z-50 overflow-hidden"
          >
            {/* 头部 */}
            <div className="flex items-center justify-between p-4 border-b">
              <h2 className="text-lg font-semibold text-gray-800">确认分诊信息</h2>
              <button
                onClick={onClose}
                className="w-8 h-8 rounded-full hover:bg-gray-100 flex items-center justify-center transition-colors"
              >
                <X className="w-5 h-5 text-gray-500" />
              </button>
            </div>

            {/* 内容 */}
            <div className="p-4 max-h-[60vh] overflow-y-auto">
              {/* 推荐信息 */}
              {primaryRecommendation && (
                <div className="mb-4 p-4 bg-primary-50 rounded-xl">
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle2 className="w-5 h-5 text-primary-500" />
                    <span className="font-medium text-primary-700">推荐科室</span>
                  </div>
                  <p className="text-lg font-semibold text-gray-800">
                    {primaryRecommendation.department_name}
                  </p>
                  <p className="text-sm text-gray-600 mt-1">
                    匹配度：{(primaryRecommendation.confidence * 100).toFixed(0)}%
                  </p>
                  <p className="text-sm text-gray-500 mt-2">
                    {primaryRecommendation.reasoning}
                  </p>
                </div>
              )}

              {/* 风险提示 */}
              {riskAssessment && riskAssessment.level !== 'low' && (
                <div className="mb-4 p-4 bg-warning-50 rounded-xl">
                  <div className="flex items-center gap-2 mb-2">
                    <AlertTriangle className="w-5 h-5 text-warning-500" />
                    <span className="font-medium text-warning-700">注意事项</span>
                  </div>
                  <p className="text-sm text-gray-700">{riskAssessment.guidance}</p>
                  {riskAssessment.warning_signs.length > 0 && (
                    <p className="text-sm text-gray-600 mt-2">
                      如出现以下症状请立即就医：
                      <span className="text-danger-600">
                        {riskAssessment.warning_signs.join('、')}
                      </span>
                    </p>
                  )}
                </div>
              )}

              {/* 确认勾选项 */}
              <div className="space-y-3">
                <p className="text-sm font-medium text-gray-700">请阅读并确认以下内容：</p>
                {confirmationItems.map((item, index) => (
                  <label
                    key={index}
                    className="flex items-start gap-3 p-3 rounded-lg border border-gray-200 hover:border-primary-300 cursor-pointer transition-colors"
                  >
                    <div className="relative mt-0.5">
                      <input
                        type="checkbox"
                        checked={confirmedItems[index] || false}
                        onChange={() => toggleConfirmItem(index)}
                        className="sr-only"
                      />
                      <div
                        className={`w-5 h-5 rounded border-2 flex items-center justify-center transition-colors ${
                          confirmedItems[index]
                            ? 'bg-primary-500 border-primary-500'
                            : 'border-gray-300'
                        }`}
                      >
                        {confirmedItems[index] && (
                          <svg
                            className="w-3 h-3 text-white"
                            fill="none"
                            viewBox="0 0 24 24"
                            stroke="currentColor"
                          >
                            <path
                              strokeLinecap="round"
                              strokeLinejoin="round"
                              strokeWidth={3}
                              d="M5 13l4 4L19 7"
                            />
                          </svg>
                        )}
                      </div>
                    </div>
                    <span className="text-sm text-gray-700 leading-relaxed">{item}</span>
                  </label>
                ))}
              </div>

              {/* 错误提示 */}
              {error && (
                <div className="mt-4 p-3 bg-danger-50 rounded-lg text-sm text-danger-600">
                  {error}
                </div>
              )}
            </div>

            {/* 底部按钮 */}
            <div className="p-4 border-t bg-gray-50 flex gap-3">
              <button
                onClick={onClose}
                className="flex-1 py-3 px-4 rounded-xl border border-gray-300 text-gray-700 font-medium hover:bg-gray-100 transition-colors"
              >
                取消
              </button>
              <button
                onClick={handleConfirm}
                disabled={!allConfirmed || isLoading}
                className={`flex-1 py-3 px-4 rounded-xl font-medium flex items-center justify-center gap-2 transition-colors ${
                  allConfirmed && !isLoading
                    ? 'bg-primary-500 text-white hover:bg-primary-600'
                    : 'bg-gray-200 text-gray-400 cursor-not-allowed'
                }`}
              >
                {isLoading ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    确认中...
                  </>
                ) : (
                  '确认并继续'
                )}
              </button>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
};

export default ConfirmDialog;
