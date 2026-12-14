# 04 · Agent 运行时、检索与 SQL

## R1 真实请求

在隔离环境用 `scripts/serve.py agent` 启动 Uvicorn，直连回环 13612。GET /health、/ready 均为 200 且 ok 为真。OpenAPI paths 仅有这两个 GET。GET /chat、/query、/stream、/tools、/memory、/mcp、/sql、/retrieve 八项均为 404。结合 `apps/agent/main.py:1-29` 的完整应用、依赖、迁移、前端请求和 [S0 走读](02-ARCHITECTURE-AUDIT.md)，未发现其他 Agent 业务入口。框架自带文档端点不纳入业务路由。

`/ready` 实际执行两条 SQL，检查 bi_agent 和只读状态，再验证 ADS 可查询。异常走 503 分支，断库失败路径本轮 NOT RUN。

```sql
select current_user,current_setting('transaction_read_only');
select 1 from ads.overview limit 1;
```

|验收能力|状态|证据和测试边界|
|---|---|---|
|FastAPI 进程与就绪|VERIFIED|`tests/browser.mjs:5-12` 和 R1 都得到 200，两个健康路由覆盖。|
|DeepSeek、兼容 Provider、Mock 切换|MISSING|`pyproject.toml:1-13` 与入口没有调用方、适配器或模型配置。真实与 Mock 运行均 NOT RUN。无模型名、请求 ID、用量返回。预算上限 0 次、0 Token，未绕过产品直接探测外部 API。|
|工具注册、参数校验、授权、异常隔离|MISSING|无注册、发现、调用和回传协议。管理员密码校验只属于 REST 登录。非法参数、无权调用、故障工具均 NOT RUN。|
|LangChain、LangGraph StateGraph、计划与并行|MISSING|无构造、compile、invoke、条件边、Reducer、意图识别、并行分支或独立任务代理。未生成任何执行图。图测试 NOT RUN。|
|迭代限制、超时、重试、降级|MISSING|`apps/worker/pipeline.py:94-122` 处理 ETL 瞬态错误，`apps/api/src/server.ts:20-29` 设置数据库连接超时。无 Agent 循环治理和模型降级，NOT RUN。|
|PostgreSQL Checkpoint 与会话|MISSING|`001_core.sql:11-38`、实库 agent 表 0。app.run 记录发布任务。Fastify 管理员会话重启失效与图恢复无关。中断、重启、恢复和会话隔离 NOT RUN。|
|SSE|MISSING|无流式路由或 EventSource 消费者，无节点、工具、Token、完成事件。首包、顺序、断线和取消 NOT RUN。|
|多 Agent 与 MCP|MISSING|`mcp-servers/README.md:1-2` 预留。无独立角色边界或 Client/Server、初始化握手、列举和调用。PostgreSQL 由进程内驱动直连，邮件和飞书 0 条，协议测试 NOT RUN。|
|LangSmith|MISSING|无接入、采集、脱敏或上传链路。审计未发送任何 Trace，外部项目历史不可见。|

## RAG 与长期记忆

D2 在隔离库以 owner 运行 `select '[3,4]'::vector <-> '[0,0]'::vector` 得到 5，验证了扩展算子。以下元数据查询返回扩展 0.8.1、向量列数 0。

```sql
select extversion,
 (select count(*) from information_schema.columns where udt_name='vector')
from pg_extension where extname='vector';
```

没有文档导入器、Chunking、Embedding、向量存储、全文或关键词索引、融合排序、有效引用组装或跨会话记忆。文档中的相对链接未进入检索流程。文档入库、pgvector 近邻召回、关键词和混合召回、引用准确性、用户 A/B 隔离、跨会话命中全部 **NOT RUN**。

## 语义层与 Text2SQL

- `packages/shared/index.ts:2-15` 对小时结果作前端汇总。`apps/web/src/app/page.tsx:168-171` 按缺失数算完整率，卡片另读 repaired。两种口径在异常输入上出现分歧，见 [DQ2](03-DATA-QUALITY-REPORT.md)。没有 BI 和 Agent 共用的指标定义、维度授权或执行器。跨端同条件一致性 NOT RUN。
- `apps/api/src/server.ts:46-85` 是开发时确定的 Drizzle 查询，`apps/worker/pipeline.py:20-45` 用固定内部模型拼接安全标识符。无自然语言 SQL 生成器、AST 解析、语句/函数白名单、结果行数和字节预算或自动取消。没有可提交任意 SQL 的产品接口。
- [D2 角色实测](06-SECURITY-AUDIT.md)支持有限的 ADS 读取隔离。数据库默认只读、权限拒绝、扩展运算分别通过。statement_timeout 为 0，连接超时不能代替执行超时。Text2SQL 越权语句、恶意 SQL、直接和间接 Prompt Injection 拦截均 **NOT RUN**。没有将缺少接口算作安全测试通过。
- 复验须在隔离环境先验证受限数据集、跨用户拒绝、AST 策略及数据库双层限制，再核对同口径 BI、SQL、回答和引用。模型测试应区分离线与真实提供方，限定单次和累计预算，记录真实请求标识与脱敏用量。当前没有可填报的 Trace ID。
