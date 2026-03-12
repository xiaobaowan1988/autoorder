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
