# 01 · 简历需求追踪矩阵

2026-12-14 · 依据本次本地工作树和隔离复验。每项沿用需求原有一级条目。复合条目只有全部关键能力有真实运行证据才记为 VERIFIED。源码行号以审计前工作树为准。缺失项列出实际入口、邻近实现或规划所在行，便于核查搜索边界。

|需求|状态|仓库相对路径与行号|API 或页面|对应测试和审计探针|本次结果|缺陷或边界|支持完整简历表述|
|---|---|---|---|---|---|---|---|
|B1 销售、库存、广告、客服采集与 ADS|PARTIAL|`apps/worker/pipeline.py:48-91`<br>`apps/worker/simulate.py:41-84`<br>`packages/database/migrations/001_core.sql:39-47`|/api/overview，总览、补货、成本|tests/test_business.py:22-25、tests/test_simulation.py:36-61、D1|三源一致，ADS 有 4 视图，四场景阈值命中|广告、客服只在独立生成器，无采集及 ADS，销售和库存为固定快照|否，限订单和库存离线加工|
|B2 Python、SQL 与 ETL|VERIFIED|`apps/worker/sources.py:51-138`<br>`apps/worker/pipeline.py:20-122`<br>`packages/database/migrations/001_core.sql:13-47`|make etl，/api/overview|tests/test_business.py:22-74、tests/test_database.py:13-66、D1|5 项业务、2 项库测通过，30,844 行逐键一致|全量读取、差量写入，不支持 CDC 或跨日增量|是，标明本地快照|
|B3 24 项业务报表|PARTIAL|`apps/web/src/app/page.tsx:163-418、426-497`<br>`apps/api/src/server.ts:46-85`|/ 下三个页签|tests/browser.mjs:21-44|3 个业务视图可进入，目标覆盖上限 3/24|页签按主题计，缺 21 项或更多，无 24 项逐份规格|否，可说 3 个分析视图|
|B4 REST API 与交互可视化|VERIFIED|`apps/api/src/server.ts:46-85`<br>`apps/web/src/app/page.tsx:40-44、163-317、439-443`<br>`apps/web/src/components/charts.tsx:28-168`|GET /api/overview，/|tests/browser.mjs:21-58、H1|生产构建 Chrome 通过，切换画布变化，试验加 1 美元后 DOM 同步|单个聚合响应，全局筛选与任意钻取未实现|是，限现有三视图|
|B5 用户认证与角色权限管理|PARTIAL|`apps/api/src/server.ts:87-125`<br>`apps/web/src/app/page.tsx:46-143`|POST、DELETE /api/session，GET /api/runs|tests/browser.mjs:59-70、H2|访客 401，登录后 200，独立访客、登出和重启后 401|共享管理员口令与内存会话，无用户目录、角色授权或租户|否，可说本地管理员门禁|
|B6 指标口径、粒度与历史查询|PARTIAL|`apps/worker/reconcile.py:15-26`<br>`packages/database/migrations/001_core.sql:20-47`<br>`apps/api/src/server.ts:46-85`|/api/overview，/api/runs|tests/metrics.test.ts:3-17、H2|汇总单测通过，date 取 2001-01-01 得到相同 JSON|小时聚合和任务日志可查，历史业务快照缺失|否，可说固定窗口|
|B7 企业 IM、邮件、LLM 自动报表|MISSING|`mcp-servers/README.md:1-2`<br>`docs/ROADMAP.md:7-9`|无发送或调度入口|S0，无投递测试|NOT RUN，外部消息 0|无报表任务、通道或发送授权流程|否|
|B8 What/Why/How、预警、归因和建议|PARTIAL|`apps/worker/forecast.py:88-140`<br>`apps/worker/reconcile.py:37-77`<br>`apps/web/src/app/page.tsx:323-418`|库存补货、运营总览|tests/test_business.py:37-44、61-74，D1|风险日、补货数、缺口核对通过，报告 NOT RUN|仅规则计算，无主动告警、归因验证和结构化报告|否，限补货建议和缺单检测|
|A1 FastAPI、LangChain、LangGraph|PARTIAL|`apps/agent/main.py:1-29`<br>`pyproject.toml:1-13`|GET /health、/ready|tests/browser.mjs:5-12、R1|两端点 200，两种编排库未接入|仅探活与只读就绪|否，可说 FastAPI 就绪服务|
|A2 模型 Provider 与切换|MISSING|`apps/agent/main.py:1-29`<br>`pyproject.toml:4-8`|无模型路由|S0、R1，未发现切换测试|NOT RUN，真实和 Mock 调用均 0|无 DeepSeek、兼容适配器或 Mock Provider|否|
|A3 Tool Registry|MISSING|`apps/agent/main.py:1-29`|无，/tools 返回 404|S0、R1，无工具测试|NOT RUN|无注册、参数 Schema、授权及异常策略|否|
|A4 RAG Retriever|MISSING|`apps/agent/main.py:1-29`<br>`packages/database/migrations/001_core.sql:1-38`|无，/retrieve 返回 404|S0、R1、D1|NOT RUN，向量列 0|无切块、索引、混合召回与引用|否|
|A5 StateGraph 工作流|MISSING|`apps/agent/main.py:1-29`<br>`docs/ROADMAP.md:7-8`|无图入口|S0、R1，无图测试|NOT RUN|无构图、编译、执行、条件路由或 Reducer|否|
|A6 意图识别与任务规划|MISSING|`apps/agent/main.py:8-29`|无，/chat、/query 返回 404|S0、R1，无意图测试|NOT RUN|六题无问答入口和计划输出|否|
|A7 并行工具调用|MISSING|`apps/agent/main.py:1-29`<br>`apps/api/src/server.ts:49-65`|无工具入口|S0，无并发节点测试|NOT RUN|BI 顺序查询不构成 Agent 并行|否|
|A8 PostgreSQL Checkpoint|MISSING|`packages/database/migrations/001_core.sql:11-38`<br>`apps/agent/main.py:16-29`|无恢复入口|D1、S0，无恢复测试|NOT RUN，agent 业务表 0|app.run 只记录 ETL|否|
|A9 SSE 流式事件|MISSING|`apps/agent/main.py:8-29`<br>`apps/api/src/server.ts:41-125`|无，/stream 返回 404|S0、R1，无流测试|NOT RUN|无节点、工具、Token、完成事件或断连恢复|否|
|A10 指标语义层|MISSING|`packages/shared/index.ts:2-15`<br>`apps/agent/main.py:16-29`|只有 BI 总览|tests/metrics.test.ts:3-17、S0|跨端同条件对账 NOT RUN|汇总函数仅供 BI，无共享指标执行器|否|
|A11 安全只读 Text2SQL|MISSING|`scripts/local.py:155-177`<br>`apps/agent/main.py:16-29`|无，/sql 返回 404|D2、R1，无生成和 AST 测试|角色隔离通过，Text2SQL NOT RUN|无自然语言转 SQL、AST、行数和时间预算|否，可单列 ADS 只读角色|
|A12 销售、缺货、广告、客服四种智能分析|MOCK|`apps/worker/simulate.py:41-84`<br>`evaluation/scenarios.json:1-40`|仅离线 generate，Q4 另有 BI 补货页|tests/test_simulation.py:8-61、F1|3 规模 × 4 条阈值成立，Agent NOT RUN|异常由种子和干预规则生成，无 Agent 诊断|否，可说合成测试样本|
|A13 指标分解、SKU 下钻、假设验证与证据汇总|MISSING|`apps/web/src/app/page.tsx:323-418`<br>`apps/agent/main.py:1-29`|仅手动选择 SKU|tests/browser.mjs:39-41、S0|选择控件可操作，Agent 推理 NOT RUN|无推理树、证据链接和验证循环|否|
|A14 PostgreSQL 会话状态|MISSING|`apps/api/src/server.ts:87-111`<br>`packages/database/migrations/001_core.sql:11-38`|无 Agent 会话接口|H2、D1，无 Agent 会话测试|NOT RUN，管理员重启后 401|管理员会话只在进程 Map|否|
|A15 pgvector 长期记忆|MISSING|`apps/agent/main.py:16-29`<br>`scripts/local.py:175-177`|无，/memory 返回 404|D1、D2、R1|距离 5，记忆读写 NOT RUN|无向量列、跨会话检索及用户隔离|否|
|A16 MCP 数据库、邮件、IM 工具|MISSING|`mcp-servers/README.md:1-2`<br>`apps/agent/main.py:1-29`|无，/mcp 返回 404|S0、R1，无协议测试|NOT RUN|无客户端、服务端或协议握手，数据库直连|否|
|A17 多 Agent 协作|MISSING|`apps/agent/main.py:1-29`<br>`docs/ROADMAP.md:5-9`|无协作入口|S0、R1，无协作测试|NOT RUN|无独立执行角色、交接或汇总|否|
|A18 LangSmith 可观测性|MISSING|`pyproject.toml:4-8`<br>`apps/agent/main.py:1-29`|无追踪入口|S0，无 Trace 测试|NOT RUN，审计未上传|无采集、脱敏或追踪实现|否|
|A19 六维 Agent 评估|MISSING|`evaluation/scenarios.json:1-40`<br>`tests/test_simulation.py:36-61`|无评估命令或服务|F1、S0|样本阈值测试通过，六维 NOT RUN|无 Agent 测例执行、评分器和结果集|否|
|A20 完整技术文档与中英文面试知识库|PARTIAL|`docs/Interview-Questions.md:3-37`<br>`scripts/audit.py:58-77`<br>`docs/ROADMAP.md:4-9`|本地 Markdown|make audit、人工文档核对|文档清单与相对链接通过，6 组双语问答|限 v0.1，无完整升级知识库与相应运行证据|否，可说本地开发文档和双语问答|

## 如何复核

- **S0** 走读入口、依赖、迁移、全部项目源文件与测试，并搜索符号和路径，见[架构审计](02-ARCHITECTURE-AUDIT.md)。**R1** 实测 FastAPI OpenAPI 与 8 个候选 GET 路径，见[运行时审计](04-AGENT-RUNTIME-AUDIT.md)。404 只作交叉证据。
- **D1** 数据计数、差集和逐键对照，**D2** 角色权限与向量扩展实测，见[数据报告](03-DATA-QUALITY-REPORT.md)与[安全审计](06-SECURITY-AUDIT.md)。**H1** 金额联动，**H2** 访客、管理员、重启及历史查询，见[功能测试](05-FUNCTIONAL-TEST-REPORT.md)。**F1** 固定种子三规模重算，见[评估报告](07-EVALUATION-REPORT.md)。这些编号指本次审计操作，不代表仓库自带测试。
- VERIFIED 为实现并实测通过，IMPLEMENTED 为已有完整实现尚未运行，PARTIAL 为部分实现，MOCK 为仅模拟或占位，MISSING 为未实现，BLOCKED 为已有待验功能因依赖无法检验。NOT RUN 专指测试未执行。登录测试、SQL 距离计算、数据生成分别只能支持其本身。
- 按完整可举证条目等权计分，VERIFIED 每项 1，其他每项 0。BI 为 2/8，Agent 为 0/20。合计 2 VERIFIED、7 PARTIAL、1 MOCK、18 MISSING、0 IMPLEMENTED、0 BLOCKED。**2/28 = 7.14%**。这是完整简历陈述的证据覆盖率，衡量范围大于 v0.1 PRD。容器与代理验证的 BLOCKED 另记在工程报告。
