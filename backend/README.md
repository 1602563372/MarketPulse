# MarketPulse

MarketPulse 是一个轻量级行情监控后端，基于 FastAPI 和 SQLite 实现价格查询、关注币管理、规则管理和后台预警闭环。当前版本不做用户系统、不包含前端模板渲染。

## 技术栈

- Python 3.10+
- FastAPI
- Uvicorn
- requests
- SQLite
- PyYAML
- pydantic-settings
- python-dotenv

## 项目结构

```text
backend/
├── app/
│   ├── main.py
│   ├── core/config.py
│   ├── db/database.py
│   ├── api/routes/
│   │   ├── rules.py
│   │   ├── prices.py
│   │   ├── logs.py
│   │   └── watchlist.py
│   ├── schemas/
│   │   ├── rule.py
│   │   ├── log.py
│   │   └── watchlist.py
│   ├── services/
│   │   ├── price_service.py
│   │   ├── rule_service.py
│   │   ├── watchlist_service.py
│   │   ├── monitor_service.py
│   │   ├── log_service.py
│   │   └── notification_service.py
│   └── tasks/monitor_task.py
├── config/rules.yaml
├── data/market_pulse.db
├── data/alert_logs.jsonl
├── logs/app.log
├── .env.example
├── pyproject.toml
├── requirements.txt
└── README.md
```

## 安装依赖

在 `backend` 目录执行：

```bash
uv sync
```

如需本地环境变量：

```bash
cp .env.example .env
```

如果要启用飞书通知，把飞书群机器人的 webhook 填到 `.env`：

```env
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/你的-token
```

## 启动方式

```bash
uv run uvicorn app.main:app --reload
```

或使用项目脚本：

```bash
uv run python main.py
```

启动后访问：

```text
http://127.0.0.1:8000/health
```

## 数据库

主数据保存在 SQLite：

```text
data/market_pulse.db
```

启动时会自动创建表。若数据库中还没有迁移记录，会从旧文件导入一次：

- `config/rules.yaml` -> `rules`
- `data/alert_logs.jsonl` -> `alert_logs`

字段说明：

- `id`：规则内部唯一 ID，由后端自动生成，前端不需要填写。
- `symbol`：交易对，支持 `BTC-USDT`、`BTC/USDT`、`BTCUSDT`，请求前会统一为 `BTCUSDT`。
- `condition`：只支持 `above` 或 `below`。
- `target_price`：目标价格，必须大于 0。
- `enabled`：是否启用，默认 `true`。
- `cooldown_seconds`：同一规则触发后的冷却时间，不传时使用 `DEFAULT_COOLDOWN_SECONDS`。

## 接口列表

### 健康检查

```http
GET /health
```

返回：

```json
{"status": "ok"}
```

### 当前价格

```http
GET /prices/{symbol}
```

示例：

```http
GET /prices/BTC-USDT
```

返回：

```json
{
  "symbol": "BTCUSDT",
  "price": 65000.12
}
```

### 关注币管理

```http
GET /watchlist
GET /watchlist?only_enabled=true
GET /watchlist/{symbol}
POST /watchlist
PATCH /watchlist/{symbol}
DELETE /watchlist/{symbol}
```

新增关注币示例：

```json
{
  "symbol": "BTC-USDT",
  "enabled": true,
  "note": "重点关注"
}
```

`symbol` 会标准化为 `BTCUSDT` 作为唯一键，因此 `BTC-USDT`、`BTC/USDT`、`BTCUSDT` 不会重复保存。

### 规则管理

```http
GET /rules
GET /rules/{rule_id}
POST /rules
PATCH /rules/{rule_id}
DELETE /rules/{rule_id}
```

新增规则示例：

```json
{
  "symbol": "BTC-USDT",
  "condition": "below",
  "target_price": 60000,
  "enabled": true,
  "cooldown_seconds": 600
}
```

部分修改示例：

```json
{
  "enabled": false
}
```

### 告警日志

```http
GET /logs
GET /logs/{rule_id}
```

日志按 `created_at` 倒序返回，数据来自 SQLite 的 `alert_logs` 表。`rule_id` 是后端内部字段，前端默认不展示。

## 后台监控逻辑

FastAPI 启动时通过 lifespan 创建后台任务。任务每 `MONITOR_INTERVAL_SECONDS` 秒执行一轮：

1. 从 SQLite 读取规则。
2. 过滤 `enabled=true` 的规则。
3. 请求 Binance Vision：`GET /api/v3/ticker/price?symbol=BTCUSDT`。
4. 判断触发条件：`above` 使用 `current_price >= target_price`，`below` 使用 `current_price <= target_price`。
5. 触发后写入 SQLite 的 `alert_logs` 表。
6. 如果配置了 `FEISHU_WEBHOOK_URL`，发送飞书群机器人通知。
7. 使用内存字典记录同一规则最后触发时间，避免冷却期内重复触发。
8. 单条规则失败只记录日志，不影响其他规则继续检查。

运行日志会同时输出到控制台和 `logs/app.log`。

## 飞书通知位置

飞书通知入口在 `app/services/notification_service.py`，调用位置在 `app/tasks/monitor_task.py`。只有规则真实触发并成功写入数据库后，才会调用 `send_feishu_alert()`。

通知失败不会中断后台监控任务，只会写入运行日志。

## 后续可扩展方向

- 更多通知推送，例如邮件、企业微信或 Telegram。
- 前端后台，用于可视化管理规则和查看日志。
- 增加股票、外汇等更多数据源。
