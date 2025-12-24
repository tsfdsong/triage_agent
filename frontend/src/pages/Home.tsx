/**
 * 首页
 * 系统入口页面
 */

import React from 'react';
import { useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { 
  Stethoscope, 
  Clock, 
  Shield, 
  Zap, 
  ArrowRight,
  Building2,
  Phone,
  HelpCircle
} from 'lucide-react';

// 功能卡片组件
const FeatureCard: React.FC<{
  icon: React.ReactNode;
  title: string;
  description: string;
  delay?: number;
}> = ({ icon, title, description, delay = 0 }) => (
  <motion.div
    initial={{ opacity: 0, y: 20 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ delay }}
    className="bg-white rounded-xl p-4 shadow-sm border border-gray-100"
  >
    <div className="flex items-start gap-3">
      <div className="w-10 h-10 rounded-lg bg-primary-50 flex items-center justify-center flex-shrink-0">
        {icon}
      </div>
      <div>
        <h3 className="font-medium text-gray-800">{title}</h3>
        <p className="text-sm text-gray-500 mt-1">{description}</p>
      </div>
    </div>
  </motion.div>
);

const HomePage: React.FC = () => {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen bg-gradient-to-b from-primary-50 to-white">
      {/* 头部 */}
      <header className="pt-8 pb-6 px-6 text-center">
        <motion.div
          initial={{ scale: 0.8, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          className="w-20 h-20 mx-auto mb-4 rounded-2xl bg-primary-500 flex items-center justify-center shadow-lg"
        >
          <Stethoscope className="w-10 h-10 text-white" />
        </motion.div>
        <motion.h1
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="text-2xl font-bold text-gray-800"
        >
          智能分诊系统
        </motion.h1>
        <motion.p
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2 }}
          className="text-gray-500 mt-2"
        >
          AI驱动的医疗分诊助手
        </motion.p>
      </header>

      {/* 主要功能入口 */}
      <main className="px-6 pb-6">
        {/* 开始分诊按钮 */}
        <motion.button
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => navigate('/triage')}
          className="w-full bg-primary-500 text-white rounded-2xl p-6 shadow-lg mb-6"
        >
          <div className="flex items-center justify-between">
            <div className="text-left">
              <h2 className="text-xl font-bold">开始智能分诊</h2>
              <p className="text-primary-100 text-sm mt-1">
                描述症状，AI为您推荐科室
              </p>
            </div>
            <div className="w-12 h-12 rounded-full bg-white/20 flex items-center justify-center">
              <ArrowRight className="w-6 h-6" />
            </div>
          </div>
        </motion.button>

        {/* 特点展示 */}
        <div className="space-y-3 mb-6">
          <FeatureCard
            icon={<Zap className="w-5 h-5 text-primary-500" />}
            title="秒级响应"
            description="危重症<3秒识别，标准症状<5秒完成分诊"
            delay={0.4}
          />
          <FeatureCard
            icon={<Shield className="w-5 h-5 text-primary-500" />}
            title="三级分诊"
            description="P1危重/P2疑难/P3标准，精准分级处理"
            delay={0.5}
          />
          <FeatureCard
            icon={<Clock className="w-5 h-5 text-primary-500" />}
            title="90%自动化"
            description="标准症状全自动，仅10%需人工介入"
            delay={0.6}
          />
        </div>

        {/* 快捷入口 */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.7 }}
          className="grid grid-cols-3 gap-3"
        >
          <button
            onClick={() => navigate('/registration')}
            className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 text-center hover:border-primary-300 transition-colors"
          >
            <Building2 className="w-6 h-6 text-gray-600 mx-auto mb-2" />
            <span className="text-sm text-gray-700">挂号</span>
          </button>
          <button className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 text-center hover:border-primary-300 transition-colors">
            <Phone className="w-6 h-6 text-gray-600 mx-auto mb-2" />
            <span className="text-sm text-gray-700">客服</span>
          </button>
          <button className="bg-white rounded-xl p-4 shadow-sm border border-gray-100 text-center hover:border-primary-300 transition-colors">
            <HelpCircle className="w-6 h-6 text-gray-600 mx-auto mb-2" />
            <span className="text-sm text-gray-700">帮助</span>
          </button>
        </motion.div>
      </main>

      {/* 底部提示 */}
      <footer className="fixed bottom-0 left-0 right-0 p-4 bg-white border-t">
        <p className="text-xs text-gray-400 text-center">
          ⚠️ 本系统提供的建议仅供参考，不构成医疗诊断
        </p>
      </footer>
    </div>
  );
};

export default HomePage;
