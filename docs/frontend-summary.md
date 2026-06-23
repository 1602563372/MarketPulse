# MarketPulse 前端总结

## 项目定位

前端是 Vue 3 后台控制面板，用来调用后端 API，查看关注币行情、管理关注币、管理行情预警规则和查看告警日志。

前端不直接请求 Binance，所有数据都通过后端接口获取。

## 技术栈

- Vue 3
- Vite
- TypeScript
- Vue Router
- Pinia

## 启动方式

```bash
cd frontend
npm install
npm run dev
```

开发服务器默认端口通常是：

```text
http://127.0.0.1:5173
```

如果端口被占用，Vite 会自动换到下一个端口，例如：

```text
http://127.0.0.1:5174
```

## 后端地址配置

默认请求后端：

```text
http://127.0.0.1:8000
```

如需修改，创建：

```text
frontend/.env.local
```

写入：

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## 主要目录

```text
frontend/
├── src/
│   ├── api/
│   ├── stores/
│   ├── views/
│   ├── router/
│   ├── App.vue
│   └── main.ts
├── package.json
└── vite.config.ts
```

## 核心文件

- `src/main.ts`：创建 Vue 应用，挂载 Pinia 和 Router。
- `src/App.vue`：应用根组件，只渲染 `RouterView`。
- `src/router/index.ts`：路由配置，目前首页是控制面板。
- `src/api/marketPulse.ts`：封装所有后端 API 请求。
- `src/stores/market.ts`：Pinia 状态管理，保存规则、日志、服务状态和价格。
- `src/views/DashboardView.vue`：后台控制面板页面。

## 页面功能

当前前端拆成三个页面：

- `/`：行情查询，渲染所有关注币，并且每 5 秒请求一次后端价格接口刷新。
- `/watchlist`：关注币管理，支持添加、启停和删除关注币。
- `/rules`：规则管理，支持新增、启停、删除规则，并查看告警日志。规则 ID 由后端自动生成，页面不展示。

## 前端调用的后端接口

| 功能 | 后端接口 |
| --- | --- |
| 健康检查 | `GET /health` |
| 查询价格 | `GET /prices/{symbol}` |
| 查询关注币 | `GET /watchlist` |
| 新增关注币 | `POST /watchlist` |
| 修改关注币 | `PATCH /watchlist/{symbol}` |
| 删除关注币 | `DELETE /watchlist/{symbol}` |
| 查询规则 | `GET /rules` |
| 新增规则 | `POST /rules`，无需传规则 ID |
| 修改规则 | `PATCH /rules/{rule_id}` |
| 删除规则 | `DELETE /rules/{rule_id}` |
| 查询日志 | `GET /logs` |
| 按规则查询日志 | `GET /logs/{rule_id}` |

## 前端请求流程

```text
用户操作页面
-> DashboardView.vue 调用 Pinia store
-> stores/market.ts 调用 API 封装
-> api/marketPulse.ts 请求后端
-> 后端返回数据
-> Pinia 更新状态
-> 页面自动刷新
```

## 价格查询流程

```text
前端输入 BTC-USDT
-> 请求后端 /prices/BTC-USDT
-> 后端转成 BTCUSDT
-> 后端请求 Binance
-> 前端显示价格
```

说明：

- 前端价格查询是手动查询。
- 后台监控查价由后端定时任务执行。
- 如果两者时间接近，日志里可能同时看到前端查价和后台查价。
- 前端不会直接请求 Binance。

## 后台监控和前端的关系

```text
前端
-> 管理规则、查看日志、手动查价格

后端后台任务
-> 定时读取规则
-> 自动请求价格
-> 自动判断预警
-> 自动写日志和发飞书
```

前端不负责触发预警，只负责展示和管理。

## 构建和检查

```bash
cd frontend
npm run build
npm run lint
```

## 排查重点

- 页面打不开：检查 Vite 是否启动、端口是否变化。
- 请求失败：检查后端是否启动在 `127.0.0.1:8000`。
- 跨域失败：检查后端 CORS 是否包含当前前端端口。
- 数据不刷新：点击页面右上角刷新，或检查浏览器控制台错误。
- 看到价格请求多次：可能是前端手动查价和后端后台监控同时在查。
