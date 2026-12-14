# 360 BI Agent · Release Readiness Review

**最终上线建议为 NO-GO。** 当前工程具备本地 BI 演示能力。公开使用数据的范围、生产制品和完整 Agent 能力都未达到本次正式上线要求。

|审计对象|范围|
|---|---|
|日期与版本|2026-12-14，Asia/Shanghai，v0.1 本地工作树，main 无提交，76 份审计前候选，指纹见 [02](02-ARCHITECTURE-AUDIT.md)|
|项目|`/Users/dustchen/workdir/rag-agent-platform/360-bi-agent`|
|拟部署目标|`360-bi.chenchangchao.com`，Oracle Cloud `144.24.19.62`。本轮未连接、探测或修改正式服务器。|
|隔离边界|原库仅在只读事务中核对。另建集群运行迁移、加载、回滚、联动与故障实验。临时服务已停止，副本、临时库和凭据已清理。没有改动业务实现、原始包或 submission。|
|发布限制|仅供本地审计。本文及分报告包含业务样本汇总，授权未明前不应公开发布。未提交或推送 Git，未调用外部模型、上传 Trace 或发送消息。|

## 一、评分与各模块完成情况

未指定权重，采用可复算的严格口径。原需求每个一级条目一票，复合条目需整体实测通过。VERIFIED 得 1 分，IMPLEMENTED、PARTIAL、MOCK、MISSING、BLOCKED 均为 0 分，不合并缺失项或剔除未测项。计算的是整句简历陈述的可举证比例，不能用于推算工时或 v0.1 PRD 完成百分比。

|模块|总条目|VERIFIED|PARTIAL|MOCK|MISSING|完整举证比例|
|---|---:|---:|---:|---:|---:|---:|
|原平台复刻 B1–B8|8|2|5|0|1|25%|
|Agent 技术升级 A1–A20|20|0|2|1|17|0%|
|合计|28|2|7|1|18|**7.14%**|

28 项中 IMPLEMENTED 与 BLOCKED 均为 0，工程环境阻塞另计。仅 B2 数据处理和 B4 REST 可视化足以支持整项表述。其余可拆出局部成果，见[完整矩阵](01-RESUME-MATCH-MATRIX.md)和[简历表述建议](00-EXECUTIVE-SUMMARY.md)。

|实际模块|当前覆盖与证据|边界|
|---|---|---|
|数据仓库和 ETL|四层可查，三种适配器及离线 JSONL，ODS 30,844 行，DWD 10,120 单、12 工单、4 SKU。`apps/worker/pipeline.py:20-122`、`packages/database/migrations/001_core.sql:13-54`|全量读、差量写、单一快照。广告和客服未进 ADS，不能证明持续采集。|
|业务报表|`apps/web/src/app/page.tsx:163-418、486-495` 的 3 个主题视图。按每主题最多折算一份，报表覆盖上限 3/24，即 12.5%。|缺历史和跨主题筛选，无 24 项逐份验收规格。|
|REST 和浏览器|`apps/api/src/server.ts:46-85` 只读查询，`apps/web/src/components/charts.tsx:8-49` 渲染。试验金额 7,590,000 → 7,590,001 USD，Chrome 与 REST 同步，复原后一致。|一个总览响应供三页复用。生产构建仅在本机运行。|
|认证与安全|`apps/api/src/server.ts:87-125` 管理员登录、访客拒绝和退出通过。`scripts/local.py:155-177` 只读角色与向量算子通过。|未提供完整 RBAC、共享会话或 Text2SQL 安全执行。|
|运行时与检索|`apps/agent/main.py:1-29` 两个健康端点返回 200。pgvector 0.8.1 距离为 5，向量列为 0。|Provider、Tool Registry、StateGraph、并行、SSE、共享语义、混合检索、SQL AST、Checkpoint、长期记忆与多 Agent 缺失。|
|自动化与评估|`evaluation/scenarios.json:1-40` 四项场景阈值。`docs/Interview-Questions.md:3-37` 六组双语问答。|无自动报表、IM、邮件、MCP、LangSmith、六维评估或完整升级知识库。|
|部署|`compose.yaml:1-18` 仅数据库，`infrastructure/nginx.conf:1-23` 本机代理。|无完整应用镜像、生产 TLS、容器级运维和恢复验证。|

## 二、实测、未测与反例

- **工程** · 离线冻结安装、锁检查、包兼容、Ruff、Biome、双 TypeScript 检查、Next 生产构建、两次迁移运行和权限检查通过。pytest 9/9，Bun 1/1，Chrome E2E 1 条通过。Bun 单测只覆盖 totals，另有 Fastify 实际 HTTP 集成。两服务 health、ready 合计 4/4 成功。详细[命令、退出码和实际 SQL](05-FUNCTIONAL-TEST-REPORT.md)。
- **数据** · Q2 第 7、21 页分别缺 150 与 120，补后差集为 0。Q3 逐单三批次与金额 12/12 匹配，总成本 9,854，贡献 1,976 USD。Q4 预测 32/32，补货结果 4/4 相符。CSV 首发后 SQLite 与 XLSX 重放业务变更为 0。详见[质量报告](03-DATA-QUALITY-REPORT.md)。
- **失败反例** · 即使测试套件通过，状态 OK 的短页仍可从 ADS 异常页消失。已有订单金额差异 1 笔会让 270 笔缺单对应 271 笔补回。单独移除一条已过账费用后成本函数仍返回贡献 2,072。查询 2001-01-01 与当前快照响应相同。
- **六个问题** · 销售、广告和客服只有模拟阈值。缺货有模拟与独立 Q4 补货 BI，Q2 和 Q3 有实际计算、数据库和页面。6 个问题的 Agent E2E 全部 NOT RUN，没有意图、计划、工具轨迹、What/Why/How 报告、Trace ID 或模型用量。详见[运行时](04-AGENT-RUNTIME-AUDIT.md)。
- **六维结果** · Agent 样本 0，任务成功率、SQL 执行准确率、工具准确率、Recall@K 与 MRR、Token、P50/P95 全为 N/A。独立观测为三档模拟数据 12 个阈值成立，以及本地总览 REST 串行 30 个有效请求，P50 5.079 ms、P95 7.326 ms。详见[评估和原始采样](07-EVALUATION-REPORT.md)。
- **其他 NOT RUN** · ESLint、Fastify 独立单元套件、全新编译 pgvector、应用镜像、Compose Smoke、Nginx 语法与代理、两种 Linux 架构、HTTPS、恢复演练、恶意 SQL 和提示注入拦截、跨用户 Agent 隔离。Compose 配置解析通过，Docker daemon 不可用，本机无 Nginx。

## 三、Mock、占位和固定假设

|位置|实际内容|
|---|---|
|`apps/worker/reconcile.py:37-55`|Q2 读取冻结的 Mock API JSONL，按每 500 行推页。未调用真实平台。|
|`apps/worker/simulate.py:23-84`、`evaluation/scenarios.json:1-40`|固定种子与干预规则生成四种异常，cause 为预设标签，无自动归因。|
|`apps/worker/pipeline.py:53`、`apps/worker/forecast.py:12、139`|固定规模与截止日，属于样本门槛。浏览器数值确由数据库产生。|
|`mcp-servers/README.md:1-2`、`apps/agent/main.py:1-29`|MCP 为预留目录，FastAPI 只做真实就绪检查。Mock Provider 也不存在。|
|`docs/ROADMAP.md:5-11`|未来版本规划没有作为当前能力计分。|

## 四、风险、优先级和上线条件

**安全要点** · 匿名端点提供本地题包汇总，公开授权未证实。页面缺少非官方声明。已检查文件和构建分块未发现已知密钥命中，Git 历史为空，无法推断其他副本。Cookie 未设 Secure，登录以外缺全局限流，缺生产安全头。Agent 角色读取 ODS、DWD 和任务表被拒，执行超时为 0，不能证明自由 SQL 安全。详见[安全审计](06-SECURITY-AUDIT.md)。

|优先级|清单|
|---|---|
|P0 · 3 项|PUB1 公开授权与数据隔离，REL1 生产交付路径，CAP1 完整报表和 Agent 能力缺口。|
|P1 · 8 项|DQ1 分页漏列、DQ2 纠错混算、DQ3 首次质量门槛、AUTH1 身份与会话、SEC1 执行和费用限制、REP1 版本与构建、HIS1 历史查询、OPS1 运行保障。|
|P2 · 4 项|UX1 个人复刻声明、TIME1 时间边界、TEST1 回归覆盖、DOC1 文档与知识库。|

**服务器全部待确认** · 架构、vCPU、内存、磁盘、已占端口、现有 Nginx、Docker 及 Compose 版本、云安全规则、DNS、证书、备份和恢复目标。无远程验证。参阅[部署就绪度](08-DEPLOYMENT-READINESS.md)。

**发布决定** · 保持本地演示。先隔离公开数据并修正质量反例，建立可追溯构建和生产同构预发布环境，补齐当前承诺的业务与 Agent 路径，再根据[缺陷与关闭标准](09-ISSUE-BACKLOG.md)和[发布清单](10-RELEASE-CHECKLIST.md)复验。当前结论为 **NO-GO**。
