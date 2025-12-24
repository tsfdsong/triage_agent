/**
 * 科室选择组件
 * P2级分诊时展示多个候选科室供患者选择
 */

import React from 'react';
import { motion } from 'framer-motion';
import { Building2, Star, ChevronRight, AlertCircle } from 'lucide-react';
import { useTriageStore } from '@/stores/triageStore';
import type { DepartmentRecommendation } from '@/types';

// 单个科室卡片
const DepartmentCard: React.FC<{
  recommendation: DepartmentRecommendation;
  isSelected: boolean;
  onSelect: () => void;
}> = ({ recommendation, isSelected, onSelect }) => {
  // 根据置信度计算星级
  const stars = Math.round(recommendation.confidence * 5);

  return (
    <motion.div
      whileHover={{ scale: 1.02 }}
      whileTap={{ scale: 0.98 }}
      onClick={onSelect}
      className={`p-4 rounded-xl border-2 cursor-pointer transition-all ${
        isSelected
          ? 'border-primary-500 bg-primary-50 shadow-md'
          : 'border-gray-200 bg-white hover:border-primary-300'
      }`}
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div
            className={`w-12 h-12 rounded-xl flex items-center justify-center ${
              isSelected ? 'bg-primary-500' : 'bg-gray-100'
            }`}
          >
            <Building2
              className={`w-6 h-6 ${isSelected ? 'text-white' : 'text-gray-500'}`}
            />
          </div>
          <div>
            <h3 className="font-medium text-gray-800">
              {recommendation.department_name}
            </h3>
            <div className="flex items-center gap-1 mt-1">
              {Array.from({ length: 5 }).map((_, i) => (
                <Star
                  key={i}
                  className={`w-3 h-3 ${
                    i < stars ? 'text-warning-500 fill-warning-500' : 'text-gray-300'
                  }`}
                />
              ))}
              <span className="text-xs text-gray-500 ml-1">
                匹配度 {(recommendation.confidence * 100).toFixed(0)}%
              </span>
            </div>
          </div>
        </div>
        {isSelected && (
          <div className="w-6 h-6 rounded-full bg-primary-500 flex items-center justify-center">
            <svg className="w-4 h-4 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
        )}
      </div>

      {/* 推荐理由 */}
      <p className="mt-3 text-sm text-gray-600 line-clamp-2">
        {recommendation.reasoning}
      </p>

      {/* 匹配的症状 */}
      {recommendation.matched_symptoms.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1">
          {recommendation.matched_symptoms.slice(0, 3).map((symptom, index) => (
            <span
              key={index}
              className="px-2 py-0.5 bg-gray-100 text-gray-600 text-xs rounded-full"
            >
              {symptom}
            </span>
          ))}
        </div>
      )}
    </motion.div>
  );
};

// 主组件
const DepartmentSelect: React.FC = () => {
  const {
    recommendations,
    selectedDepartment,
    riskAssessment,
    selectDepartment,
    isLoading,
  } = useTriageStore();

  if (recommendations.length === 0) {
    return null;
  }

  return (
    <div className="p-4 bg-gray-50">
      <div className="max-w-2xl mx-auto">
        {/* 标题 */}
        <div className="mb-4">
          <h2 className="text-lg font-semibold text-gray-800">选择就诊科室</h2>
          <p className="text-sm text-gray-500 mt-1">
            根据您的症状描述，我们为您推荐以下科室
          </p>
        </div>

        {/* 风险提示 */}
        {riskAssessment && riskAssessment.level !== 'low' && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className={`mb-4 p-4 rounded-xl flex items-start gap-3 ${
              riskAssessment.level === 'critical'
                ? 'bg-danger-50 border border-danger-200'
                : riskAssessment.level === 'high'
                ? 'bg-warning-50 border border-warning-200'
                : 'bg-blue-50 border border-blue-200'
            }`}
          >
            <AlertCircle
              className={`w-5 h-5 flex-shrink-0 mt-0.5 ${
                riskAssessment.level === 'critical'
                  ? 'text-danger-500'
                  : riskAssessment.level === 'high'
                  ? 'text-warning-500'
                  : 'text-blue-500'
              }`}
            />
            <div>
              <p
                className={`font-medium ${
                  riskAssessment.level === 'critical'
                    ? 'text-danger-700'
                    : riskAssessment.level === 'high'
                    ? 'text-warning-700'
                    : 'text-blue-700'
                }`}
              >
                {riskAssessment.guidance}
              </p>
              {riskAssessment.warning_signs.length > 0 && (
                <p className="text-sm text-gray-600 mt-1">
                  如出现以下症状请立即就医：
                  {riskAssessment.warning_signs.join('、')}
                </p>
              )}
            </div>
          </motion.div>
        )}

        {/* 科室列表 */}
        <div className="space-y-3">
          {recommendations.map((rec) => (
            <DepartmentCard
              key={rec.department_code}
              recommendation={rec}
              isSelected={selectedDepartment === rec.department_code}
              onSelect={() => selectDepartment(rec.department_code)}
            />
          ))}
        </div>

        {/* 其他选项 */}
        <div className="mt-4 pt-4 border-t border-gray-200">
          <button className="w-full flex items-center justify-between p-3 rounded-lg hover:bg-gray-100 transition-colors">
            <span className="text-sm text-gray-600">查看更多科室</span>
            <ChevronRight className="w-4 h-4 text-gray-400" />
          </button>
          <button className="w-full flex items-center justify-between p-3 rounded-lg hover:bg-gray-100 transition-colors">
            <span className="text-sm text-gray-600">咨询在线客服</span>
            <ChevronRight className="w-4 h-4 text-gray-400" />
          </button>
        </div>

        {/* 免责声明 */}
        <p className="mt-4 text-xs text-gray-400 text-center">
          ⚠️ 以上建议仅供参考，不构成医疗诊断。如有疑问请咨询专业医生。
        </p>
      </div>
    </div>
  );
};

export default DepartmentSelect;
