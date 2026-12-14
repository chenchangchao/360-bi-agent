# 360 BI Agent

v0.1 是一个可在本机复现的双语 BI 看板。访客无需注册即可查看订单采集与补数、预测补货和批次成本。页面读取 PostgreSQL 聚合，管理员可查看导入记录。FastAPI 仅提供健康与只读就绪检查。

[验收状态](docs/PROJECT_STATUS.md) · [产品范围](docs/PRD.md) · [架构](docs/Architecture.md) · [路线图](docs/ROADMAP.md)

## 本地启动

在子工程根目录运行。需要 Bun、Node.js、uv、Make、curl。已在 macOS arm64 上使用 Bun 1.4.5、Node 22.14、uv 0.11.23、Python 3.12 和 PostgreSQL 18.7 验收。Python 由 uv 管理。首次安装需要联网。

```sh
cd /Users/dustchen/workdir/rag-agent-platform/360-bi-agent
make install
make structure
```

默认读取同级的 `New_Dream_Data_Developer_Interview_面试题`。也可以把 BI_SOURCE 设置为已授权输入目录的绝对路径。需要 data_csv、02_PRACTICE_DATA.xlsx、database/local/candidate.sqlite 和 mock_api/q2_mock_api.jsonl，业务回归还使用 submission 中的参考 CSV。仓库不附带输入包。没有包时可运行独立模拟生成器及测试，但原题 ETL 与看板验收需要本地输入。

选一种数据库方式，两者占用同一本机端口 54636。

**原生集群，已验证。** 需要 PATH 中的 PostgreSQL 18 客户端、服务端、pg_config、PGXS 头文件和 C 编译工具。首次启动把校验过的 pgvector 0.8.1 构建到项目私有目录。保留 .runtime 中的本机凭据和数据目录。

```sh
make db
make migrate
make db-check
make etl
```

**Docker Desktop，备选。** 先确认 Docker 上下文为本机且原生集群已停止。Compose 只负责数据库，应用进程仍在宿主机运行。此路径仅验证过配置解析。

```sh
make docker-db
make migrate
make db-check
make etl
```

**打开三个终端**，均在仓库根目录执行，每个终端运行一个服务。

|终端|命令|地址|
|---|---|---|
|1| `make api` | [Fastify 健康](http://127.0.0.1:3611/health) · [数据库](http://127.0.0.1:3611/ready) |
|2| `make agent` | [FastAPI 健康](http://127.0.0.1:3612/health) · [只读检查](http://127.0.0.1:3612/ready) |
|3| `make web` | [运营总览](http://127.0.0.1:3610) |

也可在第三个终端先执行 `make build`，再执行 `make start` 运行本地生产构建。不要同时运行 dev 和 start。装有 Nginx 时可额外执行 `make proxy`，从 127.0.0.1 的 3613 端口访问代理。

**管理员入口**使用单机演示密码。首次运行自动生成随机值，私有文件位于 .runtime/admin。也可自行在子工程 .env 中设置 BI_ADMIN_PASSWORD，至少 12 个字符，单行无引号。设置后重启 API。请使用本地编辑器或密码管理器，避免在终端打印密码。无需配置 DeepSeek、邮件或飞书。本版不加载上游 .env 或外部数据库地址。

**停止方式**为各服务终端 Ctrl+C。原生数据库执行 `make stop`。Docker 路径使用 `docker compose --env-file .runtime/local.env stop db`。两种操作均保留数据。

## 数据与验证

|命令|用途|
|---|---|
| `make etl SOURCE=xlsx` 或 `make etl SOURCE=sqlite` | 换源重放同一场景，默认 CSV |
| `make simulate SIZE=small SEED=360` | 生成独立关联样本，支持 medium、large，输出在被忽略的 data 目录 |
| `.venv/bin/python -m pytest -q tests/test_simulation.py` | 独立验证四个异常场景和跨表关联 |
| `make check` | 目录、Ruff、Biome、TypeScript、业务与模拟测试、Bun 单测、生产构建；先停 Web |
| `make integration` | 隔离库下验证失败回滚、重试、增量与聚合，会追加测试运行记录 |
| `make verify` | 三服务在线且已导入数据时，使用系统 Chrome 做无头端到端检查，截图写入被忽略的 output/playwright |
| `make audit` | 检查 Git 可见文件、敏感路径忽略规则、文档目录及本地链接 |

验收顺序建议为安装、启动数据库、迁移、ETL、make check、make integration、启动三个服务、make verify、make audit。首次构建若报找不到 next，检查是否在本仓库根目录完成冻结安装。若无数据，先检查两个 ready 接口和最后一次导入状态。权限或端口冲突时先排查本机实例，勿修改其他集群。

## 实现与边界

- [输入质量](docs/Data-Profiling.md) · [字段字典](docs/Data-Dictionary.md) · [数据库设计](docs/Database-Design.md)
- [数仓与 ER](docs/Data-Warehouse.md) · [ETL](docs/ETL-Pipeline.md) · [技术决策](docs/adr/0001-local-snapshot.md)
- [面试问答](docs/Interview-Questions.md) · [开发日志](docs/Development-Journal.md)

当前仅验证单份业务快照。演示环境中的同机进程隔离、内存会话与本地 HTTP 不适合直接对公网开放。生产部署、模型调用和消息发送均留待后续版本。
