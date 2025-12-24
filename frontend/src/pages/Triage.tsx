/**
 * 分诊页面
 * 智能分诊的主页面
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, User, Activity } from 'lucide-react';
import { useTriageStore } from '@/stores/triageStore';
import TriageChat from '@/components/TriageChat';
import DepartmentSelect from '@/components/DepartmentSelect';
import ConfirmDialog from '@/components/ConfirmDialog';
import EmergencyAlert from '@/components/EmergencyAlert';

const TriagePage: React.FC = () => {
  const navigate = useNavigate();
  const [showConfirmDialog, setShowConfirmDialog] = useState(false);
  const [patientIdInput, setPatientIdInput] = useState('');
  const [showPatientInput, setShowPatientInput] = useState(true);

  const {
    patientId,
    setPatientId,
    status,
    priority,
    isCritical,
    recommendations,
    selectedDepartment,
    reset,
  } = useTriageStore();

  // 开始分诊
  const handleStartTriage = () => {
    if (!patientIdInput.trim()) return;
    setPatientId(patientIdInput.trim());
    setShowPatientInput(false);
  };

  // 返回首页
  const handleBack = () => {
    reset();
    navigate('/');
  };

  // 继续到挂号
  const handleProceed = () => {
    if (selectedDepartment) {
      setShowConfirmDialog(true);
    }
  };

  // 如果是P1危重症，显示紧急警报
  if (isCritical && priority === 'P1') {
    return (
      <EmergencyAlert
        reason="检测到危重症状，请立即前往急诊科"
        onNavigate={() => {
          // 实际项目中可以跳转到地图导航
          console.log('导航到急诊科');
        }}
      />
    );
  }

  return (
    <div className="min-h-screen bg-gray-50 flex flex-col">
      {/* 顶部导航 */}
      <header className="bg-white border-b sticky top-0 z-10">
        <div className="flex items-center justify-between px-4 py-3">
          <button
            onClick={handleBack}
            className="w-10 h-10 rounded-full hover:bg-gray-100 flex items-center justify-center transition-colors"
          >
            <ArrowLeft className="w-5 h-5 text-gray-600" />
          </button>
          <h1 className="font-semibold text-gray-800">智能分诊</h1>
          <div className="w-10" /> {/* 占位 */}
        </div>

        {/* 患者信息 */}
        {patientId && (
          <div className="px-4 pb-3 flex items-center gap-2 text-sm text-gray-500">
            <User className="w-4 h-4" />
            <span>患者ID: {patientId}</span>
            {priority && (
              <>
                <span className="mx-2">|</span>
                <Activity className="w-4 h-4" />
                <span
                  className={`font-medium ${
                    priority === 'P1'
                      ? 'text-danger-500'
                      : priority === 'P2'
                      ? 'text-warning-500'
                      : 'text-success-500'
                  }`}
                >
                  {priority}
                </span>
              </>
            )}
          </div>
        )}
      </header>

      {/* 患者ID输入 */}
      {showPatientInput && (
        <div className="flex-1 flex items-center justify-center p-6">
          <div className="w-full max-w-md bg-white rounded-2xl shadow-lg p-6">
            <div className="text-center mb-6">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-primary-100 flex items-center justify-center">
                <User className="w-8 h-8 text-primary-500" />
              </div>
              <h2 className="text-xl font-semibold text-gray-800">开始智能分诊</h2>
              <p className="text-gray-500 text-sm mt-2">
                请输入您的患者ID以开始分诊
              </p>
            </div>

            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  患者ID
                </label>
                <input
                  type="text"
                  value={patientIdInput}
                  onChange={(e) => setPatientIdInput(e.target.value)}
                  placeholder="请输入患者ID"
                  className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                />
              </div>

              <button
                onClick={handleStartTriage}
                disabled={!patientIdInput.trim()}
                className="w-full py-3 bg-primary-500 text-white rounded-xl font-medium hover:bg-primary-600 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
              >
                开始分诊
              </button>
            </div>

            <p className="text-xs text-gray-400 text-center mt-4">
              没有患者ID？请先前往前台进行登记
            </p>
          </div>
        </div>
      )}

      {/* 分诊主界面 */}
      {!showPatientInput && (
        <>
          {/* 聊天区域 */}
          <div className="flex-1 overflow-hidden">
            <TriageChat />
          </div>

          {/* 科室选择区域 */}
          {recommendations.length > 0 && status === 'waiting_confirm' && (
            <div className="border-t">
              <DepartmentSelect />
              
              {/* 确认按钮 */}
              {selectedDepartment && (
                <div className="p-4 bg-white border-t">
                  <button
                    onClick={handleProceed}
                    className="w-full py-4 bg-primary-500 text-white rounded-xl font-medium hover:bg-primary-600 transition-colors"
                  >
                    确认并继续挂号
                  </button>
                </div>
              )}
            </div>
          )}
        </>
      )}

      {/* 确认对话框 */}
      <ConfirmDialog
        isOpen={showConfirmDialog}
        onClose={() => setShowConfirmDialog(false)}
      />
    </div>
  );
};

export default TriagePage;
