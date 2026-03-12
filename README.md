# AutoOrder — AI Agent 驱动的智能订餐服务

一个由 AI Agent 自动驱动的外卖订餐系统，基于 Claude API 的 tool-use 能力实现 ReAct 式推理循环。

## 系统架构

```
┌─────────────────────────────────────────────────────┐
│                  用户交互层 (API)                      │
│            FastAPI REST endpoints                    │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│               AI Agent 大脑层                         │
│  ┌─────────────┐  ┌──────────┐  ┌───────────────┐   │
│  │ System      │  │ ReAct    │  │ Conversation  │   │
│  │ Prompt      │  │ Loop     │  │ Memory        │   │
│  └─────────────┘  └──────────┘  └───────────────┘   │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│               工具与 API 整合层                        │
│  ┌──────────┐ ┌────────┐ ┌──────┐ ┌─────────────┐  │
│  │Restaurant│ │Ordering│ │Track │ │User Memory  │  │
│  │Search    │ │& Pay   │ │      │ │& Preferences│  │
│  └──────────┘ └────────┘ └──────┘ └─────────────┘  │
└──────────────────────┬──────────────────────────────┘
                       │
┌──────────────────────▼──────────────────────────────┐
│               数据与安全层                             │
│        SQLAlchemy + SQLite (async)                   │
│        支付拦截 (Human-in-the-loop)                   │
└─────────────────────────────────────────────────────┘
```

## 核心特性

- **ReAct 推理循环**: Agent 自主规划多步骤订餐流程，调用工具完成任务
- **Google Chat 集成**: 直接在 Google Chat 中与订餐 Agent 对话，支持富文本卡片和支付按钮
- **9 个内置工具**: 餐厅搜索、菜单查询、库存检查、下单、确认、取消、配送追踪、用户画像、历史订单
- **上下文理解**: 支持模糊表达（"和上次一样"、"常吃的那家"）
- **安全支付**: Human-in-the-loop，Agent 生成支付链接而非自动扣款
- **防幻觉 (Grounding)**: 只从数据库/API 实际返回的数据中选择，不编造餐厅或菜品
- **防无限循环**: 最大迭代次数限制，超时自动降级到人工客服

## 快速开始

```bash
# 安装
pip install -e ".[dev]"

# 配置
export AUTOORDER_ANTHROPIC_API_KEY="sk-ant-..."

# 运行
python -m autoorder.main

# 测试
pytest tests/ -v
```

## API 使用

```bash
# 发送消息
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "帮我点一份必胜客的超级至尊披萨，送到家里"}'

# 清除会话
curl -X DELETE http://localhost:8000/api/v1/chat/default
```

## 项目结构

```
src/autoorder/
├── agent/          # AI Agent 大脑层
│   ├── core.py     # ReAct 推理循环
│   ├── prompts.py  # 系统提示词
│   └── registry.py # 工具注册
├── api/            # FastAPI 接口层
│   ├── app.py
│   └── routes.py
├── gchat/          # Google Chat 集成
│   ├── cards.py    # Cards v2 富文本消息格式化
│   ├── handler.py  # 事件处理（MESSAGE/ADDED_TO_SPACE等）
│   ├── routes.py   # Google Chat webhook 路由
│   └── verify.py   # Bearer token 请求验证
├── db/             # 数据持久化层
│   ├── engine.py
│   ├── tables.py
│   └── repository.py
├── models/         # 领域模型
│   └── domain.py
├── tools/          # Agent 工具箱
│   ├── base.py     # 工具基类与注册表
│   ├── restaurant.py  # 餐厅搜索/菜单
│   ├── ordering.py    # 下单/确认/取消
│   ├── delivery.py    # 配送追踪
│   └── user_memory.py # 用户画像/历史
├── config.py
└── main.py
```

## Agent 工作流示例

用户: "今晚7点帮我定个披萨送到家里，和上次一样，但要加一份薯条。"

1. **意图解析** → 提取: 时间(19:00), 地点(家), 主商品(披萨), 附加(薯条)
2. **记忆检索** → `get_order_history` + `get_user_profile` 查出上次是必胜客超级至尊，家的地址
3. **菜单查询** → `get_menu(rest_001)` 获取实时菜单和价格
4. **库存校验** → `check_item_availability` 确认披萨和薯条有货
5. **异常处理** → 如薯条售罄，自动建议替代品（烤鸡翅）
6. **订单确认** → 展示明细和总价，等待用户确认
7. **生成支付** → `create_order` + `confirm_order` 生成支付链接

## Google Chat 集成

### 架构

```
Google Chat  ──POST──▶  /api/v1/gchat  ──▶  handler.py  ──▶  AI Agent
                                                                 │
Google Chat  ◀──JSON──  cards.py  ◀────────  format_reply  ◀─────┘
```

Google Chat 将所有用户交互事件（消息、添加到空间等）以 HTTP POST 发送到
`/api/v1/gchat` 端点。Agent 处理后，返回 Google Chat Cards v2 格式的富文本响应。

### 设置步骤

#### 1. 部署服务

将服务部署到一个公网可访问的 HTTPS 端点（如 Google Cloud Run、Railway、ngrok 本地调试）：

```bash
# 安装
pip install -e .

# 配置
export AUTOORDER_ANTHROPIC_API_KEY="sk-ant-..."
export AUTOORDER_GOOGLE_CHAT_PROJECT_NUMBER="123456789"  # 可选，用于验证请求

# 启动
python -m autoorder.main
```

#### 2. 在 Google Cloud Console 配置 Chat App

1. 前往 [Google Cloud Console](https://console.cloud.google.com/)
2. 创建或选择一个 GCP 项目
3. 启用 **Google Chat API**（搜索 "Google Chat API" → 启用）
4. 进入 **Google Chat API → Configuration** 页面
5. 填写配置：
   - **App name**: `智能订餐助手`
   - **Avatar URL**: （可选，设置一个图标）
   - **Description**: `AI Agent 驱动的智能订餐服务`
   - **Functionality**: 勾选 ✅ `Receive 1:1 messages` 和 ✅ `Join spaces and group conversations`
   - **Connection settings**: 选择 **HTTP endpoint URL**，填入 `https://your-domain.com/api/v1/gchat`
   - **Authentication Audience**: 选择 `HTTP endpoint URL` 或 `Project Number`
   - **Visibility**: 选择谁可以使用此 App

6. 点击 **Save**

#### 3. 在 Google Chat 中使用

- **私聊**: 在 Google Chat 中搜索 `智能订餐助手`，直接发消息
- **群聊**: 将 App 添加到 Chat Space，使用 `@智能订餐助手` 提问

### 消息格式

Agent 的回复会根据内容自动选择格式：

| 场景 | 格式 |
|------|------|
| 普通对话 | 纯文本消息 |
| 包含订单信息 | Cards v2 卡片：菜品列表 + 价格明细 |
| 需要支付 | 卡片 + 「去支付」按钮（跳转支付链接） |

### 请求验证

Google Chat 发送请求时会附带 Bearer Token。验证配置：

```bash
# 方式一：使用 GCP 项目号验证
export AUTOORDER_GOOGLE_CHAT_PROJECT_NUMBER="123456789"
export AUTOORDER_GOOGLE_CHAT_AUDIENCE_TYPE="PROJECT_NUMBER"

# 方式二：使用 App URL 验证
export AUTOORDER_GOOGLE_CHAT_APP_URL="https://your-domain.com/api/v1/gchat"
export AUTOORDER_GOOGLE_CHAT_AUDIENCE_TYPE="APP_URL"

# 开发模式：不配置 PROJECT_NUMBER 则跳过验证
```

### 本地开发调试

使用 ngrok 将本地服务暴露到公网，方便 Google Chat 调用：

```bash
# 终端 1：启动服务
python -m autoorder.main

# 终端 2：暴露到公网
ngrok http 8000

# 将 ngrok 给出的 HTTPS URL（如 https://xxxx.ngrok.io/api/v1/gchat）
# 填入 Google Chat API Configuration 的 HTTP endpoint URL
```
