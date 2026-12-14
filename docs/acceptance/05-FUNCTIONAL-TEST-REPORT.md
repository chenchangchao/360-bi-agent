# 05 · 工程测试与六场景验收

## 方法和环境

2026-12-14，在 macOS arm64，Node 22.14.0、Bun 1.4.5、uv 0.13.13、CPython 3.12.13、FastAPI 0.168.0、psycopg 3.3.10、Polars 1.44.2、PostgreSQL 18.7、pgvector 0.8.1、Next 16.5.1、TypeScript 5.9.3、Playwright 1.66.0 与系统 Chrome 无头模式下复验。源码和锁文件指纹见 [02](02-ARCHITECTURE-AUDIT.md)。

审计从 76 份候选建临时副本，复用本地依赖缓存和已编译 pgvector 库及扩展 SQL。未复制原库数据目录或用户凭据。移除继承的数据库连接参数，显式指定本地只读输入目录。用专属随机凭据初始化新集群。只在副本的 `scripts/local.py`、`scripts/serve.py`、`apps/api/src/server.ts`、`apps/web/next.config.ts`、`tests/browser.mjs`、`compose.yaml`、`infrastructure/nginx.conf` 将服务端口 3610–3613 映射到 13610–13613，数据库 54636 映射到 55687。业务逻辑与测试断言不变。

下列写入命令仅描述测试过程。原路径的默认端口指向现有库，不可在原路径直接照抄写入步骤。先确认是空白独立目录、数据目录和端口，尤其 `make integration` 会写日志并故意触发失败。`review_*.py`、`review_web.mjs` 是本次临时探针，非交付的项目命令。等价操作、读数和 SQL 已列在本报告及 [03](03-DATA-QUALITY-REPORT.md)、[06](06-SECURITY-AUDIT.md)、[07](07-EVALUATION-REPORT.md)。

## 命令和结果

|命令或操作|退出码|结果与数量|
|---|---|---|
|`env UV_OFFLINE=1 BUN_CONFIG_PREFER_OFFLINE=1 make install`|0|冻结安装成功，Bun 122 包，uv 29 包。使用缓存，未检验空缓存首次下载。|
|`env UV_CACHE_DIR=.cache/uv uv lock --check --offline`、`uv pip check --offline` 使用同一缓存|各 0|锁解析 32 包，当前 29 包相容。未做在线漏洞库查询。|
|`make db`|0|全新 initdb 成功，扩展复用本机构建，源码全新编译 NOT RUN。|
|`make check`|0|structure 21 项，Ruff 和 Biome 通过，Biome 检查 16 文件。TypeScript 两个项目、下列单测和生产构建均成功。|
|`bun run typecheck`，含 `tsc --noEmit` 与 `tsc -p apps/web --noEmit`|0|在 make check 内执行，2 个编译检查无错误。|
|`.venv/bin/python -m pytest -q tests/test_business.py tests/test_simulation.py`|0|7 通过，0 失败，含 5 项业务和 2 项模拟。|
|`bun test tests`|0|1 通过，0 失败，2 个断言。只测 totals。|
|`bun run build`|0|Next.js webpack 生产构建，静态生成 4/4。静态生成数量不计入业务报表数。|
|`make -j1 migrate db-check etl integration`|0|001、002 迁移成功，3 角色和向量距离检查通过，CSV 发布成功。|
|`BI_INTEGRATION=1 .venv/bin/python -m pytest -q tests/test_database.py`|0|上述 integration 子命令，2 通过，0 失败。超时和回滚属于预期注入。|
|`make -j1 migrate etl SOURCE=xlsx`|0|重放未重复应用迁移，4 张目标表变更均为 0。|
|`.venv/bin/python -B review_db.py`、`.venv/bin/python -B review_consistency.py`|各 0|两库只读对照，测试库逐键、参考值和两项回滚实验。探针成功执行，发现 DQ1、DQ2。|
|`.venv/bin/python -B review_live.py` 启动 `scripts/serve.py api`、`agent`、`start`|0|生产 Web 与两后端就绪，两服务 4 个 health/ready 请求均 200。H1、H2、R1 及延迟采样见下文。常驻进程收尾时主动终止。|
|`make verify`|0|1 个 Chrome E2E 脚本通过，0 失败，`tests/browser.mjs:5-76`。|
|`node review_web.mjs`|0|独立 H1 DOM 断言通过，属审计补测，不并入仓库测试数。|
|`.venv/bin/python -B -` 内存质量和三规模探针|0|复算 4 个阈值和 3 个业务函数，发现额外质量边界。|
|`docker compose --env-file .runtime/local.env config --quiet`|原目录及副本各 0|仅静态解析成功，未打印展开后的环境变量。|
|`docker --context desktop-linux info --format '{{.ServerVersion}}'`|1|本地守护进程探测失败。沙箱最初拒绝套接字，授权后重试仍无法连接本地 daemon。|
|`which nginx` 可用性检查|1|未找到二进制。|
|`make audit`|两轮均 0|起点 76 份候选，写入报告后 88 份。忽略路径、文档、本地链接和常见凭据检查通过。|
|`make stop` 仅在临时副本运行|0|测试数据库停止，复查 55687 和 13610–13612 无监听，原服务仍在原端口。|

本轮另用只读脚本校验 12 个交付文件、28 个矩阵条目、状态计数、表格列数和代码引用行号边界。排除新增报告及 `docs/PROJECT_STATUS.md` 末尾的本次记录，76 份文件的 SHA-256 总指纹与审计前一致。

**去重后的仓库测试** 为 pytest 9 通过、Bun 1 通过，共 10 个测试函数，0 失败。另有 1 个 Playwright 端到端脚本通过。父命令、子命令、页面断言和多次重放不重复累加。成功的测试进程不消除下列功能缺陷。

|未运行项|状态|原因|
|---|---|---|
|ESLint、Fastify 独立单元套件|NOT RUN · MISSING|清单使用 Biome，无 ESLint 或 Fastify 单测。HTTP 集成已实际另测。|
|应用 Docker 镜像构建|NOT RUN · MISSING|无 Dockerfile 或应用 build 定义。|
|隔离 Compose 启动、容器迁移和 Smoke|NOT RUN · BLOCKED|本地 Docker daemon 不可用，且只有数据库编排。|
|nginx -t、实际反向代理、SSE、HTTPS|NOT RUN · BLOCKED / MISSING|无本地 Nginx，缺生产配置和 SSE 入口。|
|Linux ARM64 / AMD64、备份恢复、升级回滚|NOT RUN|仅本机原生路径，未触达目标服务器。|
|真实与 Mock 模型、Agent E2E、六维评估、MCP 收发|NOT RUN · MISSING|无运行入口。未向外部传送数据。|

## H1 与 H2 业务 HTTP 集成

- `/api/overview` 经 Next.js 代理返回 10,120 单、缺失 270 → 0、总额 7,590,000、4 个计划，总贡献 1,976。测试库核对数据目录及端口后，对按渠道和外部单号排序首行的 amount 加 1 并提交。REST 求和变为 7,590,001，新开 Chrome 等待图表并读取最后一张金额卡，实际为 **$7,590,001**。在 finally 恢复测试行后，响应与原 JSON 完全相等。原库只读。此试验证明看板受数据库驱动。
- `tests/browser.mjs:21-58` 核对页面与 REST、数量切金额画布变化、完整率 97.33% → 100%、选 SKU 后日期文本、贡献、英文、深色、390 像素视口无整页水平溢出。没有逐点像素核验，日期文本也可能在表格已存在。空库、断库重试、偏好跨重启保留、其他浏览器 NOT RUN。
- `GET /api/runs` 匿名 401，`POST /api/session` 有效本地口令 200，带会话 runs 为 200，独立访客 401。浏览器登出后 401。另一次已登录会话在重启测试 API 后 401。`GET /api/overview?date=2001-01-01` 与当前快照 JSON 完全相同，历史查询不支持。该参数不在当前契约中。
- 仅给测试库的应用角色临时启用 SQL 语句记录，绑定值记录长度设为 0，采样后复原角色配置。下列为实测 Drizzle 查询，换行不改变语义。Q2 使用 S1–S3，Q3 使用 S4，Q4 使用 S5。一次总览请求会执行全部 5 条，浏览器切页复用响应。并无 Agent 生成 SQL。

```sql
-- S1
select "hour", "orders", "repaired", "amount", "recovered"
from "ads"."overview" order by "overview"."hour";
-- S2
select "page", "status", "http", "received"
from "ads"."page_anomaly" order by "page_anomaly"."page";
-- S3
select "finished", ("summary"->'audit'->'before'->>'missing')::int,
 ("summary"->'audit'->'after'->>'missing')::int, "summary"->'audit'->'gaps'
from "app"."run" where "app"."run"."status" = $1 order by "app"."run"."id" desc limit $2;
-- S4
select "cost", "units", "contribution" from "ads"."costs" order by "costs"."cost";
-- S5
select "sku", "method", "forecast", "available", "inbound", "safety", "coverage", "suggested", "risk"
from "ads"."replenishment" order by "replenishment"."sku";
```

## 六个业务问题

下表是需求验收问法。实际执行可用的生成器、计算函数、测试库、REST 和页面步骤。没有对应自然语言产品入口，未把人工操作伪装成模型执行。F1 使用 seed 360，2026-10-19 至 25 对比 10-26 至 11-01。Q4 与模拟库存为两套独立输入。

|ID 与用户问题|数据和预期|实际走过的路径和 SQL|结果与数据证据|结论|
|---|---|---|---|---|
|C1 销量为什么下降，应如何处理？|F1 small 产品 0，销量比低于 0.65|generate → 按窗口求 sold 比，无 SQL|138 → 70，0.5072。需求减半是生成时设定，未推断原因|MOCK，阈值通过，归因 MISSING|
|C2 哪些 SKU 有缺货风险，应补多少？|F1 产品 1 损失量大于 0，另对照 Q4 参考计划|generate 无 SQL。Q4 经 plans → 入库 → S5 → 库存页|损失 0 → 114。另一组 Q4 建议 30、0、15、35，4/4 风险日相符，预测 32/32|PARTIAL，补货 BI 通过，自动预警 MISSING|
|C3 广告转化是否恶化，原因是什么？|F1 产品 2，转化率低于 4%|generate → 转化数除以点击数，无 SQL|70/700 → 14/700，即 10% → 2%，无渠道归因|MOCK，阈值通过，业务链 MISSING|
|C4 客服首次响应为什么变慢？|F1 产品 3，均值比超过 3|generate → 工单首响均值，无 SQL|32 → 30 张，9.1875 → 74.1333 分钟，无工单诊断|MOCK，阈值通过，业务链 MISSING|
|C5 分页少了多少订单，能否补齐？|Q2 两快照加离线 API，预期缺 270，补后 0|reconcile → 入库 → S1–S3 → 总览|第 7、21 页缺 150、120，补后 10,120，补回 202,500 USD|PARTIAL，原样本通过，反例 DQ1、DQ2 失败|
|C6 批次成本与利润贡献是多少？|Q3 12 单，按参考逐笔对比|costs → 入库 → S4 → 工单成本|5 档，成本 9,854，贡献 1,976 USD。批次和金额全匹配，净利润无口径|PARTIAL，贡献 BI 通过，自动分析 MISSING|

### 逐场景运行字段

|ID|意图识别|Agent 计划|工具调用|What/Why/How 报告|Trace ID|Token|Agent 延迟|Agent E2E|
|---|---|---|---|---|---|---|---|---|
|C1|未执行|未生成|无|未生成|无|N/A|N/A|NOT RUN|
|C2|未执行|未生成|无|未生成|无|N/A|N/A|NOT RUN|
|C3|未执行|未生成|无|未生成|无|N/A|N/A|NOT RUN|
|C4|未执行|未生成|无|未生成|无|N/A|N/A|NOT RUN|
|C5|未执行|未生成|无|未生成|无|N/A|N/A|NOT RUN|
|C6|未执行|未生成|无|未生成|无|N/A|N/A|NOT RUN|

未产生可评分的 Agent 执行。单次已加载数据的函数耗时仅作审计观察，Q2 reconcile 91.619 ms、Q3 costs 1.280 ms、Q4 plans 34.054 ms，均 n=1，未包含完整 ETL 与渲染。F1 四个场景由同一批生成，耗时见[评估报告](07-EVALUATION-REPORT.md)，不可拆分填入单个问题。
