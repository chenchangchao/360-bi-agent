# v0.1 本地验收记录

仅记录本机实测。上游数据包与父项目保持原样。

- M1 已完成。独立 Git、Bun workspaces 与 uv 3.12 环境已建立。make structure 检查 21 项，Git 忽略规则抽查通过。Compose 缺凭据时按设计拒绝解析，注入测试占位后 config --quiet 通过。Docker Desktop 未运行，改用隔离的本机 PostgreSQL 18 验收。
- M2 已完成。scripts/catalog.py 只读核对 Excel 索引、CSV 表头和行数、SQLite 键与行数，22 表 150 字段通过。已生成映射、ER 图与质量分析。
- M3 已完成本机验证。PostgreSQL 18.7 在项目专属目录初始化，迁移 001_core 成功，六个 schema、三账号授权/越权拒绝、pgvector 0.8.1 距离计算已实测。沙箱内禁止共享内存与回环连接，授权后在本机执行。Compose 启动未实测。
- M4 已完成。5 项业务测试通过。首次 CSV 发布变更 30,844 条 ODS、10,120 张订单、12 张成本单、4 条补货计划。Q2 检出 150 + 120 单并补齐，Q3 逐单三批次、成本、贡献及 Q4 全部 32 点、风险日、建议量与参考输出吻合。make integration 在事务内模拟超时，通过失败日志、回滚、重试与 SQLite 重放零变更验证。
- M5 已完成。make simulate 生成 small 样本，Git 已忽略。2 项测试通过，覆盖固定种子、外键、销售与库存守恒，以及三种规模下独立定义的四个异常阈值。模拟数据与 Q2 看板隔离。
- M6 已完成。make install 使用锁文件通过。make check 通过结构、Ruff、Biome、TypeScript、7 项 Python 测试、1 项 Bun 测试及 Next.js 生产构建。Fastify 与 FastAPI 的 health 和 ready 均正常。make verify 对生产构建执行 Chrome 实测，覆盖 REST、订单图切换、补数前后、预测选择、成本、英中界面、深色模式、390px 视口、登录、退出和匿名 401。环形图样式冲突已修复，重绘后无整页横向溢出，明细表允许横向滚动。
- M7 已完成。11 份规定的 Markdown 文档及 ADR 已生成。make audit 检查文档存在性、相对链接、忽略规则、Git 候选文件类型与常见密钥特征。新增脚本经 Ruff 修正后 make lint 通过。子工程无暂存项、无 Git 远端。父工程原有未跟踪文件未改动，本次只新增子工程目录。

## 最终验收 · 2026-12-14

|检查|实际结果|
|---|---|
|安装与静态检查|冻结安装、目录检查、Ruff、Biome、TypeScript 和 Next.js webpack 生产构建均通过|
|业务回归|7 项 Python 和 1 项 Bun 单测通过|
|数据库|原生 PostgreSQL 18.7 + pgvector 0.8.1，迁移 001、002 已应用。两项集成测试通过，包含回滚和单键变更后重放，测试事务不保留改动|
|三种源|CSV 首次入库，SQLite 与 Excel 各自在同一隔离库重放，ODS 和三张 DWD 表的变更数均为零。任务日志正常追加|
|实机链路|Fastify 与 FastAPI 均可访问专属库，Next.js 生产构建在系统 Chrome 无头模式下验证。10,120 单，补回 270 单，完整率从 97.33% 升至 100%|
|Git|本地数据库、密码、截图和模拟样本均被忽略。未执行 git add、commit、push，未连接远程生产库|

## 已知边界和未验证事项

- Docker Desktop 未运行，仅 docker compose config --quiet 通过。Nginx 未安装，代理配置未进行 nginx -t 和实际代理测试。实测链路直接走 Next.js 同源代理。
- 运行原题看板及参考回归需本地授权数据包。独立模拟生成器支持无输入运行。没有持续同步、CDC、跨日分区、原始数据版本归档、后台调度或生产 SLA 验证。
- 本版交付三个分析视图和 FastAPI 健康/就绪端点。未实现其余报表、模型、检索、Text2SQL、LangGraph、MCP、LangSmith、自动报告等后续功能。未使用邮件、飞书、Oracle Cloud 或真实模型 API，未部署。
- 本机开发会话依赖正在运行的服务，停止后按 [README](../README.md) 重启。

## 发布就绪度复审 · 2026-12-14

按完整简历与公网目标复审，结论为 **NO-GO**。独立集群复验通过 9 项 pytest、1 项 Bun 测试、1 条 Chrome 端到端流程以及生产构建。另复现异常页漏列、补回与纠错混算等问题。Agent 当前仅提供健康与就绪端点，六维评估未运行。公开数据授权和生产部署条件尚未核实。本轮未改业务实现，原有数据库只读复核，测试实例已清理，未连接正式服务器。

详见[汇总报告](acceptance/ACCEPTANCE_REPORT.md)、[需求矩阵](acceptance/01-RESUME-MATCH-MATRIX.md)和[发布问题清单](acceptance/09-ISSUE-BACKLOG.md)。
