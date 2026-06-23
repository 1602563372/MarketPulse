# MarketPulse 后端总结

## 项目定位

后端是一个轻量级行情监控服务，使用 FastAPI 提供接口，使用 SQLite 保存关注币、预警规则和告警日志。

当前版本没有登录、没有前端模板渲染。旧版的 YAML 规则和 JSONL 告警日志会在数据库首次初始化时迁移一次。

## 技术栈

- Python
- FastAPI
- Uvicorn
- requests
- SQLite
- PyYAML
- pydantic-settings
- python-dotenv

## 启动方式

```bash
cd backend
uv sync
uv run uvicorn app.main:app --reload
```

默认后端地址：

```text
http://127.0.0.1:8000
```

## 主要目录

```text
backend/
├── app/
│   ├── main.py
│   ├── core/config.py
│   ├── db/database.py
│   ├── api/routes/
│   ├── schemas/
│   ├── services/
│   └── tasks/
├── config/rules.yaml
├── data/market_pulse.db
├── data/alert_logs.jsonl
├── logs/app.log
├── .env
├── .env.example
└── pyproject.toml
```

## 核心文件

- `app/main.py`：创建 FastAPI 应用，注册路由，配置 CORS，启动后台监控任务。
- `app/core/config.py`：读取 `.env` 配置。
- `app/db/database.py`：初始化 SQLite 表，并把旧 `rules.yaml`、`alert_logs.jsonl` 迁移进数据库。
- `app/api/routes/prices.py`：价格查询接口。
- `app/api/routes/watchlist.py`：关注币管理接口。
- `app/api/routes/rules.py`：规则管理接口。
- `app/api/routes/logs.py`：告警日志接口。
- `app/services/price_service.py`：请求 Binance 当前价格。
- `app/services/watchlist_service.py`：读写 SQLite 关注币表。
- `app/services/rule_service.py`：读写 SQLite 规则表。
- `app/services/log_service.py`：读写 SQLite 告警日志表。
- `app/services/monitor_service.py`：用当前价格判断单条规则是否触发。
- `app/services/notification_service.py`：发送飞书通知。
- `app/tasks/monitor_task.py`：后台定时监控循环，按交易对分组请求价格。

## 后端接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/health` | 健康检查 |
| `GET` | `/prices/{symbol}` | 查询当前价格 |
| `GET` | `/watchlist` | 查询关注币 |
| `GET` | `/watchlist/{symbol}` | 查询单个关注币 |
| `POST` | `/watchlist` | 新增关注币 |
| `PATCH` | `/watchlist/{symbol}` | 修改关注币启用状态或备注 |
| `DELETE` | `/watchlist/{symbol}` | 删除关注币 |
| `GET` | `/rules` | 查询全部规则 |
| `GET` | `/rules/{rule_id}` | 查询单条规则 |
| `POST` | `/rules` | 新增规则，规则 ID 由后端自动生成 |
| `PATCH` | `/rules/{rule_id}` | 修改规则 |
| `DELETE` | `/rules/{rule_id}` | 删除规则 |
| `GET` | `/logs` | 查询全部告警日志 |
| `GET` | `/logs/{rule_id}` | 查询某条规则的告警日志 |

## 数据库存储

主数据库文件：

```text
backend/data/market_pulse.db
```

主要表：

- `watched_coins`：关注币，使用标准化交易对作为唯一键。
- `rules`：预警规则。
- `alert_logs`：告警日志。
- `migration_state`：记录旧文件是否已经迁移。

旧文件仍可保留在项目里，但不再作为主存储：

- `backend/config/rules.yaml`
- `backend/data/alert_logs.jsonl`

规则说明：

- `id` 是后端内部唯一 ID，新增规则时自动生成，前端不需要填写。
- `condition: above` 表示当前价格大于等于目标价时触发。
- `condition: below` 表示当前价格小于等于目标价时触发。
- `cooldown_seconds` 是同一规则触发后的冷却时间。

## 行情查询

后端请求 Binance Vision：

```text
https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT
```

用户可以传：

```text
BTC-USDT
BTC/USDT
BTCUSDT
```

后端会统一转成：

```text
BTCUSDT
```

注意：

- `/prices/{symbol}` 是手动价格查询接口。
- 后台监控也会请求价格。
- 两条链路都会调用 `get_current_price()`，但用途不同。

## 后台监控流程

```text
FastAPI 启动
-> 初始化 SQLite 表并迁移旧文件
-> lifespan 启动 monitor_task
-> 定时读取 rules 表
-> 过滤 enabled=true 的规则
-> 按标准交易对分组
-> 每个交易对只请求一次 Binance 当前价格
-> 用同一个价格逐条判断该交易对下的规则
-> 写入 alert_logs 表
-> 发送飞书通知
-> 等待 MONITOR_INTERVAL_SECONDS 后进入下一轮
```

示例：

```text
BTC-USDT above 66000
BTC/USDT below 61000
```

这两条规则会归到同一个 `BTCUSDT` 分组。

一轮监控中：

```text
BTCUSDT 只查一次价格
check_rule 执行两次，分别判断两条规则
```

## 飞书通知

`.env` 中需要配置：

```env
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/你的-token
```

如果没有配置，规则仍会触发并写入日志，但不会发送飞书通知。

## 重要配置

配置文件：

```text
backend/.env
```

常用字段：

```env
BINANCE_BASE_URL=https://data-api.binance.vision
RULES_FILE=config/rules.yaml
ALERT_LOG_FILE=data/alert_logs.jsonl
DATABASE_FILE=data/market_pulse.db
APP_LOG_FILE=logs/app.log
MONITOR_INTERVAL_SECONDS=60
DEFAULT_COOLDOWN_SECONDS=600
FEISHU_WEBHOOK_URL=
```

## 排查重点

- 没触发预警：检查 `condition`、`target_price`、`enabled`。
- 没写日志：检查 Binance 请求是否失败，以及 `data/market_pulse.db` 是否可写。
- 没发飞书：检查 `.env` 是否存在，以及 `FEISHU_WEBHOOK_URL` 是否配置。
- 前端跨域失败：检查 `app/main.py` 中 CORS 配置。
- 同一交易对多条规则：正常情况下同一轮只请求一次价格，但会逐条执行规则判断。
