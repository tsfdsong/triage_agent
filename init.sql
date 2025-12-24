-- 智能分诊系统数据库初始化脚本

-- 创建扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 患者表
CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patient_id VARCHAR(50) UNIQUE NOT NULL,
    name VARCHAR(100),
    gender VARCHAR(10),
    birth_date DATE,
    phone VARCHAR(20),
    id_card VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 分诊会话表
CREATE TABLE IF NOT EXISTS triage_sessions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(50) UNIQUE NOT NULL,
    patient_id VARCHAR(50) NOT NULL,
    chief_complaint TEXT NOT NULL,
    priority VARCHAR(10),
    status VARCHAR(50) DEFAULT 'pending',
    is_critical BOOLEAN DEFAULT FALSE,
    response_time_ms INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 分诊结果表
CREATE TABLE IF NOT EXISTS triage_results (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(50) NOT NULL,
    department_code VARCHAR(50),
    department_name VARCHAR(100),
    confidence DECIMAL(5,4),
    reasoning TEXT,
    is_confirmed BOOLEAN DEFAULT FALSE,
    confirmed_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES triage_sessions(session_id)
);

-- 对话消息表
CREATE TABLE IF NOT EXISTS messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(50) NOT NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    message_type VARCHAR(50) DEFAULT 'text',
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES triage_sessions(session_id)
);

-- 证据记录表
CREATE TABLE IF NOT EXISTS evidence_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    session_id VARCHAR(50) NOT NULL,
    evidence_type VARCHAR(50) NOT NULL,
    content JSONB NOT NULL,
    content_hash VARCHAR(64) NOT NULL,
    device_fingerprint VARCHAR(100),
    ip_address VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES triage_sessions(session_id)
);

-- 挂号订单表
CREATE TABLE IF NOT EXISTS registration_orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id VARCHAR(50) UNIQUE NOT NULL,
    session_id VARCHAR(50),
    patient_id VARCHAR(50) NOT NULL,
    department_code VARCHAR(50) NOT NULL,
    department_name VARCHAR(100),
    doctor_id VARCHAR(50),
    doctor_name VARCHAR(100),
    visit_date DATE,
    time_slot VARCHAR(50),
    queue_number INTEGER,
    fee DECIMAL(10,2),
    status VARCHAR(50) DEFAULT 'pending',
    payment_status VARCHAR(50) DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 创建索引
CREATE INDEX IF NOT EXISTS idx_sessions_patient ON triage_sessions(patient_id);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON triage_sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_created ON triage_sessions(created_at);
CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
CREATE INDEX IF NOT EXISTS idx_orders_patient ON registration_orders(patient_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON registration_orders(status);

-- 插入示例科室数据(可选)
-- INSERT INTO departments ...

COMMENT ON TABLE triage_sessions IS '分诊会话表';
COMMENT ON TABLE triage_results IS '分诊结果表';
COMMENT ON TABLE messages IS '对话消息表';
COMMENT ON TABLE evidence_records IS '证据记录表';
COMMENT ON TABLE registration_orders IS '挂号订单表';
