# 智能分诊决策系统

基于 LangGraph 的智能分诊决策系统，实现三级分诊自动化模型。

## 🎯 系统特点

### 三级分诊模型
| 级别 | 类型 | 响应时间 | 处理方式 |
|------|------|----------|----------|
| P1 | 危重症 | <3秒 | 规则引擎识别，立即人工介入 |
| P2 | 疑难症状 | <15秒 | AI多选 + 患者确认 |
| P3/P4 | 标准症状 | <5秒 | 完全自动化 |

### 核心能力
- 🚨 **危重症快速筛查** - 规则引擎毫秒级响应
- 🔍 **标准症状匹配** - 知识库缓存高频症状
- 🤖 **AI智能诊断** - LLM处理复杂症状
- ✅ **患者确权机制** - 三重确认保障法律合规
- 📊 **完整证据链** - 全程可追溯审计

### 性能指标
- **90%+** 自动化率
- **70%** 成本优化
- **<3秒** 危重症识别

## 🚀 快速开始

### Docker Compose 部署

```bash
# 克隆并进入项目
cd triage_agent

# 配置环境变量
cp backend/.env.example backend/.env
# 编辑 backend/.env 填入 LLM API 密钥

# 启动服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

### 本地开发

**后端 (Python 3.11+):**
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**前端 (Node.js 20+):**
```bash
cd frontend
npm install
npm run dev
```

### 访问地址
- 前端: http://localhost:3000
- API文档: http://localhost:8000/docs

## 📁 项目结构

```
triage_agent/
├── backend/                 # FastAPI + LangGraph 后端
│   ├── app/
│   │   ├── agents/         # LangGraph Agents
│   │   ├── api/            # API 路由
│   │   ├── config/         # 配置管理
│   │   ├── models/         # 数据模型
│   │   ├── rules/          # 规则引擎
│   │   ├── schemas/        # Pydantic Schema
│   │   └── utils/          # 工具函数
│   └── requirements.txt
├── frontend/               # React + TypeScript 前端
│   ├── src/
│   │   ├── components/    # UI 组件
│   │   ├── pages/         # 页面
│   │   ├── services/      # API 服务
│   │   └── stores/        # 状态管理
│   └── package.json
├── docker-compose.yml
└── init.sql
```

## 🔧 配置

主要环境变量 (`backend/.env`):

```bash
# LLM 配置
DEFAULT_LLM_PROVIDER=openai
OPENAI_API_KEY=sk-xxx

# 数据库
DATABASE_URL=postgresql://user:pass@localhost:5432/triage
REDIS_URL=redis://localhost:6379/0

# 分诊阈值
TRIAGE_CONFIDENCE_THRESHOLD=0.85
```

## 📖 API 接口

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/v1/triage/start | 开始分诊 |
| POST | /api/v1/triage/message | 发送消息 |
| POST | /api/v1/triage/confirm | 确认分诊 |
| POST | /api/v1/registration/create | 创建挂号 |

## 📄 License

MIT License
