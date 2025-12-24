/**
 * 分诊聊天组件
 * 实现分诊对话界面
 */

import React, { useState, useRef, useEffect } from 'react';
import { Send, AlertTriangle, Bot, User, Loader2 } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useTriageStore } from '@/stores/triageStore';
import type { ChatMessage } from '@/types';

// 消息气泡组件
const MessageBubble: React.FC<{ message: ChatMessage }> = ({ message }) => {
  const isUser = message.role === 'user';
  const isSystem = message.role === 'system';
  const isEmergency = message.type === 'emergency_alert';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0 }}
      className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}
    >
      <div className={`flex items-start gap-2 max-w-[80%] ${isUser ? 'flex-row-reverse' : ''}`}>
        {/* 头像 */}
        <div
          className={`w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0 ${
            isUser
              ? 'bg-primary-500'
              : isEmergency
              ? 'bg-danger-500 animate-pulse'
              : 'bg-gray-500'
          }`}
        >
          {isUser ? (
            <User className="w-5 h-5 text-white" />
          ) : isEmergency ? (
            <AlertTriangle className="w-5 h-5 text-white" />
          ) : (
            <Bot className="w-5 h-5 text-white" />
          )}
        </div>

        {/* 消息内容 */}
        <div
          className={`rounded-2xl px-4 py-3 ${
            isUser
              ? 'bg-primary-500 text-white rounded-br-md'
              : isEmergency
              ? 'bg-danger-50 border-2 border-danger-500 text-danger-700 rounded-bl-md'
              : isSystem
              ? 'bg-gray-100 text-gray-700 rounded-bl-md'
              : 'bg-white border border-gray-200 text-gray-800 rounded-bl-md shadow-sm'
          }`}
        >
          {isEmergency && (
            <div className="flex items-center gap-2 mb-2 text-danger-600 font-semibold">
              <AlertTriangle className="w-5 h-5" />
              <span>紧急警报</span>
            </div>
          )}
          <div className="whitespace-pre-wrap text-sm leading-relaxed">
            {message.content}
          </div>

          {/* 选项按钮 */}
          {message.options && message.options.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-2">
              {message.options.map((option, index) => (
                <button
                  key={index}
                  className="px-3 py-1 text-sm bg-primary-100 text-primary-700 rounded-full hover:bg-primary-200 transition-colors"
                >
                  {option}
                </button>
              ))}
            </div>
          )}

          {/* 时间戳 */}
          <div className={`text-xs mt-2 ${isUser ? 'text-primary-200' : 'text-gray-400'}`}>
            {message.timestamp.toLocaleTimeString('zh-CN', {
              hour: '2-digit',
              minute: '2-digit',
            })}
          </div>
        </div>
      </div>
    </motion.div>
  );
};

// 加载动画组件
const TypingIndicator: React.FC = () => (
  <motion.div
    initial={{ opacity: 0 }}
    animate={{ opacity: 1 }}
    exit={{ opacity: 0 }}
    className="flex items-center gap-2 mb-4"
  >
    <div className="w-8 h-8 rounded-full bg-gray-500 flex items-center justify-center">
      <Bot className="w-5 h-5 text-white" />
    </div>
    <div className="bg-gray-100 rounded-2xl rounded-bl-md px-4 py-3">
      <div className="flex gap-1">
        <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
        <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
        <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
      </div>
    </div>
  </motion.div>
);

// 主聊天组件
const TriageChat: React.FC = () => {
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  
  const {
    messages,
    isLoading,
    sessionId,
    startTriage,
    sendMessage,
  } = useTriageStore();

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  // 发送消息
  const handleSend = async () => {
    if (!input.trim() || isLoading) return;

    const message = input.trim();
    setInput('');

    if (!sessionId) {
      // 首次发送，开始分诊
      await startTriage(message);
    } else {
      // 继续对话
      await sendMessage(message);
    }
  };

  // 按回车发送
  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full bg-gray-50">
      {/* 消息列表 */}
      <div className="flex-1 overflow-y-auto p-4">
        {/* 欢迎消息 */}
        {messages.length === 0 && (
          <div className="text-center py-8">
            <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-primary-100 flex items-center justify-center">
              <Bot className="w-8 h-8 text-primary-500" />
            </div>
            <h3 className="text-lg font-medium text-gray-800 mb-2">智能分诊助手</h3>
            <p className="text-gray-500 text-sm max-w-md mx-auto">
              您好！我是智能分诊助手。请描述您的症状，我会帮您分析并推荐合适的科室。
            </p>
            <div className="mt-6 flex flex-wrap justify-center gap-2">
              {['发热咳嗽', '头痛头晕', '腹痛腹泻', '皮肤瘙痒'].map((symptom) => (
                <button
                  key={symptom}
                  onClick={() => setInput(symptom)}
                  className="px-4 py-2 bg-white border border-gray-200 rounded-full text-sm text-gray-600 hover:border-primary-300 hover:text-primary-500 transition-colors"
                >
                  {symptom}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* 消息列表 */}
        <AnimatePresence>
          {messages.map((message) => (
            <MessageBubble key={message.id} message={message} />
          ))}
        </AnimatePresence>

        {/* 加载指示器 */}
        <AnimatePresence>
          {isLoading && <TypingIndicator />}
        </AnimatePresence>

        <div ref={messagesEndRef} />
      </div>

      {/* 输入框 */}
      <div className="border-t bg-white p-4">
        <div className="flex gap-2 items-end max-w-4xl mx-auto">
          <div className="flex-1 relative">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyPress={handleKeyPress}
              placeholder="请描述您的症状..."
              rows={1}
              className="w-full px-4 py-3 pr-12 border border-gray-200 rounded-2xl resize-none focus:outline-none focus:ring-2 focus:ring-primary-500 focus:border-transparent"
              style={{ minHeight: '48px', maxHeight: '120px' }}
            />
          </div>
          <button
            onClick={handleSend}
            disabled={!input.trim() || isLoading}
            className="w-12 h-12 rounded-full bg-primary-500 text-white flex items-center justify-center hover:bg-primary-600 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors"
          >
            {isLoading ? (
              <Loader2 className="w-5 h-5 animate-spin" />
            ) : (
              <Send className="w-5 h-5" />
            )}
          </button>
        </div>
        <p className="text-xs text-gray-400 text-center mt-2">
          按 Enter 发送，Shift + Enter 换行
        </p>
      </div>
    </div>
  );
};

export default TriageChat;
