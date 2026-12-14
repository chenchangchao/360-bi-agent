# 02 · 工程架构和证据边界

## 快照和复验条件

- 审计日期为 2026-12-14，时区为 Asia/Shanghai。项目根目录 `/Users/dustchen/workdir/rag-agent-platform/360-bi-agent`。只审计这个独立子库，使用同级输入包和 submission 作本地只读对照。
- `git --no-optional-locks status -sb` 显示 main 尚无提交，工作树全为未跟踪文件。`git log -5 --format='%h %as' --all` 无结果，`git rev-list --all --count` 为 0。暂存索引、reflog、远端均空。没有可定位的 Git SHA 或上一个发布标签。父库也无提交，不把父库文件计入交付。
- 审计前按 `git ls-files -co --exclude-standard -z` 去重排序，拼接每个相对路径 UTF-8 字节、零字节、内容、零字节。76 份候选的 SHA-256 为 `3af534ab41176413e855a61760268db458e0c37c13a731c05f01ac3ba5832b33`。bun.lock 为 `72cc19b3e85147eab3c51452f65f2d9e71ce52427ba192c0e187422c9acfc521`，uv.lock 为 `5f4f35252826cc2bc197009f5ec017f7d57aed60715f73979902e5d3e1b1fb05`。报告及新增状态记录不属于原快照。
- `AGENTS.md:1-2` 要求本地启动器、专用角色和隔离验证。`README.md:3-51、55-73` 与 `docs/PRD.md:3-18` 限定单机三个分析视图。`docs/PROJECT_STATUS.md` 作为历史线索，重新执行检查。`docs/ROADMAP.md:5-11` 明列 24 报表、Agent、检索和评估属于后续阶段。以下区分本地交付与完整上线目标。

## 实际调用路径

```mermaid
flowchart LR
  I["CSV / XLSX / SQLite"] --> W["Python worker"]
  J["离线 JSONL"] --> W
  W --> O["ods.record"]
  W --> D["dwd.orders / cost / plan"]
  W --> L["app.run"]
  O --> A["ads.page_anomaly"]
  D --> H["dws.hourly"]
  H --> V["ads.overview"]
  D --> C["ads.costs / replenishment"]
  A --> F["Fastify + Drizzle"]
  V --> F
  C --> F
  L --> F
  F --> N["Next.js 同源代理"]
  N --> E["React Query / ECharts"]
  P["FastAPI ready"] --> V
  G["独立模拟生成器"] --> X["JSONL / pytest 阈值检查"]
```

Worker 从规范化内存对象同时计算 ODS 与 DWD 后在事务中发布。DWS 只承担小时订单聚合，成本和补货直接从 DWD 出视图，分页诊断直接读取 ODS。网络请求没有经过模型或工具调度。架构图表示数据流，FastAPI 箭头表示就绪探测。

|层|定位|走读和运行结论|
|---|---|---|
|工作区|`package.json:1-21`、`pyproject.toml:1-13`、`Makefile:1-53`|Bun 工作区覆盖 Web、API 与 packages，uv 管理 Python 服务和 worker。冻结安装可用。依赖清单无 LangChain、LangGraph、LangSmith。|
|数据|`warehouse/catalog.json`、`apps/worker/sources.py:51-138`、`apps/worker/pipeline.py:20-122`|22 表适配、规范化校验、按内容 Upsert、事务锁、任务日志及临时错误重试。`data` 为本机模拟输出，生成结果没有流入 ADS。|
|数据库|`packages/database/migrations/001_core.sql:1-54`、`packages/database/migrations/002_diagnostics.sql:1-6`、`packages/database/schema.ts:14-93`|实际 DDL 由本地脚本执行 SQL，Drizzle 负责类型映射和读取。Schema 映射未表达全部检查、角色、DWS 及 agent 空间，不能单靠它重建权限。|
|契约|`packages/contracts/index.ts:1-33`、`packages/shared/index.ts:2-15`|TypeScript 响应类型与汇总计算。无 Agent 复用的语义注册、运行时契约验证和版本接口。|
|REST|`apps/api/src/server.ts:17-45、46-85、87-125`|GET health、ready、overview、runs，POST 和 DELETE session。总览在只读可重复读事务中连续查询，管理员只读最近十次任务。|
|浏览器|`apps/web/next.config.ts:5-8`、`apps/web/src/app/page.tsx:26-44、163-317、323-418、426-541`、`apps/web/src/components/charts.tsx:8-24、28-168`|Next.js 同源代理、TanStack Query、Zustand 偏好、UI Button、ECharts Canvas。通过响应刷新和本地页签切换展示。|
|AI 服务|`apps/agent/main.py:1-29`、`scripts/serve.py:25-68`|仅 FastAPI 进程与数据库就绪探测。API 和 Web 未调用 AI 业务路由。|
|测试和扩展|`tests/test_business.py:22-74`、`tests/test_database.py:13-66`、`tests/test_simulation.py:8-61`、`tests/metrics.test.ts:3-17`、`tests/browser.mjs:5-76`、`evaluation/scenarios.json:1-40`、`mcp-servers/README.md:1-2`|业务和数据库回归、模拟数据断言、一个客户端流程。MCP 目录预留，无六维评估器。|
|运行和部署|`scripts/local.py:33-48、87-177`、`compose.yaml:1-18`、`infrastructure/nginx.conf:1-23`|原生回环服务。Compose 仅数据库。无 Dockerfile、.dockerignore 或生产编排。|

## S0 的缺失判定与边界

对 Git 候选文件按目录枚举，再对 apps、packages、scripts、tests、evaluation、mcp-servers、清单及锁文件检查 provider、DeepSeek、OpenAI、LangChain、LangGraph、StateGraph、LangSmith、checkpoint、embedding、retriever、Text2SQL、SSE、MCP、SMTP、飞书等实现符号、路由、依赖和调用方。交叉核对 FastAPI 的实际 OpenAPI、数据库表列与 HTTP 探针。排除文档承诺、包名子串和空目录。判定限制在此工作树，无法推断其他仓库或外部系统。

本地单服务可演示。全量读取、固定业务窗口、无版本快照、无独立历史接口和未持久化管理员会话限制横向扩展。详见[数据](03-DATA-QUALITY-REPORT.md)、[运行时](04-AGENT-RUNTIME-AUDIT.md)与[部署](08-DEPLOYMENT-READINESS.md)。
