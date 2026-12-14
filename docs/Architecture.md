# v0.1 架构

```mermaid
flowchart LR
  F[只读 CSV / Excel / SQLite] --> W[Python + Polars]
  J[离线 JSONL] --> W
  W -->|bi_etl 事务| P[(PostgreSQL + pgvector)]
  P -->|ADS 和任务记录| A[Bun / Fastify / Drizzle]
  P -->|bi_agent 就绪检查| B[FastAPI]
  A -->|REST| N[Next.js 同源代理]
  N --> C[TanStack Query / ECharts]
  Z[Zustand 偏好] --> C
  S[种子生成器] --> T[本地独立样本]
  T --> E[异常评估测试]
```

进程只监听 IPv4 回环地址。Next.js 3610 把同源 /api 路由转至 Fastify 3611，避免向浏览器提供连接串。FastAPI 3612 使用单独的只读身份。本机可选 Nginx 3613 代理，默认无需启动。数据加工是显式命令，页面刷新不会触发入库。

|接口|权限与语义|
|---|---|
|两服务 GET /health、GET /ready|进程检查、实际库访问检查，失败返回 503|
|GET /api/overview|公开汇总，同一只读可重复读事务取得时序、异常、成本、计划和发布时间|
|POST /api/session|本地密码，单 IP 每分钟最多 8 次，签发 1 小时随机 HttpOnly、SameSite Strict Cookie|
|DELETE /api/session|服务端销毁会话并清 Cookie|
|GET /api/runs|仅管理员，最近十条任务元数据，不返回载荷和错误堆栈|

前端由 apps/web/src/app/page.tsx 管理页面，图表按需加载，ResizeObserver 响应尺寸变化。样式使用 Tailwind 与本地 shadcn/ui Button，状态偏好存 localStorage。服务端会话仅驻内存，API 重启失效。尚未做多副本会话同步和公网 HTTPS 安全配置。

业务契约在 [TypeScript 定义](../packages/contracts/index.ts)，查询映射见 [Drizzle Schema](../packages/database/schema.ts)，数据库 DDL 以版本化 SQL 为准。
