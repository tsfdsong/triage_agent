/**
 * 主应用组件
 * 配置路由和全局布局
 */

import React from 'react';
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import HomePage from '@/pages/Home';
import TriagePage from '@/pages/Triage';
import RegistrationPage from '@/pages/Registration';

const App: React.FC = () => {
  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50">
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/triage" element={<TriagePage />} />
          <Route path="/registration" element={<RegistrationPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
};

export default App;
