# 06 · 公网安全与隐私审计

## 结论

**当前版本不得直接对公网开放。** 已验证本地登录门禁和部分数据库授权。最大的现实风险是未核实公开授权的业务汇总出现在免登录接口，以及项目尚无可验证的生产入口和安全配置。未接触目标服务器，未做公网探测、外部投递或真实凭据攻击。

## 数据、密钥和交付边界

|检查|证据与结果|限制或要求|
|---|---|---|
|Git 历史|本地子库 0 提交、0 索引条目、0 reflog、0 远端。父库无提交。`.gitignore:1-31` 忽略 .env、运行目录、常见数据扩展、构建输出与图片目录。可见环境模板仅 .env.example。|无本地历史可回溯，不能证明其他副本、远端或未来提交安全。父工程抽检上游 .env 被忽略，但原题目录下一个 Q2 CSV 未被忽略。禁止在父目录无差别暂存。|
|候选、浏览器和日志|`scripts/audit.py:8-57` 和独立检查。审计前 76 份候选、21 份生产浏览器 JS 分块及原库和测试库两份 PostgreSQL 日志，常见密钥模式与本地已知敏感字段值的内存比对均无命中。未发现业务源码中把服务端密钥放入 NEXT_PUBLIC。|只比对已知值和常见模式，额外比对筛选长度大于 7 的密钥、密码、Secret 和连接地址等字段。短值、编码变体、历史备份、外部日志未全覆盖。未输出任何真实值。|
|凭据传递|`scripts/local.py:23-48`、`scripts/serve.py:11-31、57-68` 生成本地凭据，核对私有文件模式 0600，进程环境按需转发。API 使用 Bun --no-env-file。|管理员口令本机明文保存，默认同操作系统用户可读多角色文件。迁移 `scripts/local.py:123-135` 构造含凭据的角色 DDL，防止在管理员连接启用全文 SQL 日志。容器环境、进程检查和 CI 日志要单独保护。|
|Docker|只有 `compose.yaml:1-18` 引用数据库镜像，无应用 Dockerfile、.dockerignore。|构建上下文和镜像层检查 NOT RUN。Git 忽略规则无法代替镜像排除。需白名单复制、排除 .runtime、.env、.cache、原始包、测试输出、数据库卷和本地审计明细。|
|公开授权|`docs/PRD.md:3` 限本地模拟输入。`apps/api/src/server.ts:46-85` 匿名返回小时金额、缺单、成本、贡献、库存与预测。`apps/worker/simulate.py:16-39` 可能复用原始 SKU。|未找到覆盖公开展示、重分发及衍生汇总的授权证据。不得推定授权。上线前使用来源清晰的独立合成维度与数据，或取得对应授权并限制字段。本地报告含样本汇总，公开仓库也要单独复审。|
|身份说明|`apps/web/src/app/page.tsx:486-495、538` 显示 DEMO、只读演示及业务名称。|缺少清晰的中英文个人复刻、非 360 官方服务、数据性质说明。|

## 访问控制和攻击面

- **网络** · 实际本机 PostgreSQL、Fastify、FastAPI、Web 仅监听 127.0.0.1。`compose.yaml:10` 数据库也仅映射回环。`infrastructure/nginx.conf:14-21` 只代理 Agent 就绪，未代理整个服务。MCP 没有进程。公网开放情况待确认。
- **身份** · H2 实测 runs 匿名和独立客户端 401、登录后 200、登出或重启后 401。`apps/api/src/server.ts:87-125` 采用随机会话标识、恒时摘要比较和内存 Map。无持久用户、角色分配、对象级 ACL、MFA 或共享会话。Agent 用户间访问隔离 NOT RUN，缺会话对象。不能从两名浏览器访客推断多租户安全。
- **Cookie、CSRF、CORS** · 响应实测 HttpOnly、SameSite=Strict、Path=/api、Max-Age=3600，未设 Secure。GET 总览携带外部 Origin，未见 Access-Control-Allow-Origin。未发现专门的 CSRF Token 或来源校验。该单次 GET 不覆盖所有跨域策略。跨站写入和预检组合 NOT RUN。上线前强制 HTTPS、安全 Cookie、明确来源与写请求防护。
- **限流** · `server.ts:31-39、90-93` 正文上限 4,096 字节，登录配置每分钟 8 次。未压测阈值。总览没有全局限流，代理客户端地址和多实例配额未验证。无模型单次 Token、日预算、全局费用熔断。邮件、IM 和模型通路均缺失，未来须默认禁发并设置收件人许可和审计。
- **SQL 注入** · 现有总览为固定 Drizzle 查询，流水线用受控标识符、批量参数，SQLite 表名取内部目录并做标识符检查。没有公开自由 SQL 路由。未执行攻击载荷测试，没有可证明的 Text2SQL 沙箱。数据库授权实测见下。
- **XSS、SSRF、提示注入** · 走读 React 渲染和 ECharts Canvas，未发现直接注入原始 HTML 或由用户指定目标地址的服务端请求。`apps/web/next.config.ts:6-8` 为固定回环代理。未做动态 XSS、SSRF 或 Prompt Injection 攻击测试，后者无模型入口。未确认漏洞可利用性。
- **响应头和日志** · 本地生产构建 GET / 未见 CSP、HSTS、X-Frame-Options、X-Content-Type-Options。Fastify 设置 no-store 和通用错误响应，ETL 记录异常类型，Nginx access_log off。禁用访问日志也会降低可追溯性。需要脱敏结构化审计、保留周期和轮转。LangSmith 见 [07](07-EVALUATION-REPORT.md)。

## D2 数据库最小权限

`packages/database/migrations/001_core.sql:1-11、48-54` 与 `002_diagnostics.sql:6` 定义授权。仅在测试库用独立角色执行。bi_agent 的默认事务只读为 on，非超级用户，无建库、建角色、绕过 RLS 权限。显式表授权为 4 张 ADS 视图 SELECT。ADS 查询成功，读 ods.record、dwd.orders、app.run 均返回 SQLSTATE 42501。`scripts/local.py:155-177` 还验证 bi_app、bi_agent 读 ODS 和零行删除明细遭拒。bi_etl 可入库，测试未在原库尝试任何写入。

```sql
SHOW transaction_read_only;
SHOW statement_timeout;
SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolbypassrls
 FROM pg_roles WHERE rolname=current_user;
SELECT table_schema,table_name,privilege_type FROM information_schema.role_table_grants
 WHERE grantee=current_user;
SELECT has_database_privilege('bi360','TEMP'),has_database_privilege('bi360','CREATE'),
       has_database_privilege('postgres','CONNECT');
SELECT count(*) FROM pg_proc WHERE pronamespace='public'::regnamespace
 AND has_function_privilege(oid,'EXECUTE');
```

bi360 TEMP 和 CREATE 为假，postgres CONNECT 为真，public 下 118 个函数对象有 EXECUTE 权限，statement_timeout 为 0。函数计数不证明存在可利用漏洞。默认只读和表权限只支持目前固定查询场景，仍需按业务收敛库连接及函数面，设置时长、行数、字节限制并复测。对象级授权、行级隔离和跨用户记忆均未得到验证。
