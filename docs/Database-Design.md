# 本地数据库设计

固定连接 127.0.0.1 的 54636 端口，业务库 bi360。原生方式创建独立 PostgreSQL 18 数据目录，SCRAM 验证，禁用 Unix socket。本地编译的 pgvector 0.8.1 扩展使用项目路径加载，下载包校验 SHA-256，不向系统扩展目录写入。容器路径只发布本机端口，使用独立卷。

|角色|允许范围|
|---|---|
|bi_owner|创建独立库、扩展、账号和迁移，运行时应用不用此身份|
|bi_etl|ods、dwd、app 表 SELECT / INSERT / UPDATE，任务序列及 ADS 查询|
|bi_app|读取 ads 视图和 app.run，管理员鉴权在 API 中完成|
|bi_agent|默认只读事务，仅授予业务聚合视图查询，没有原始表访问权|

PUBLIC 在本库没有临时表或建模式权限。角色限制针对数据库授权，开发机上同一系统用户仍可访问本地私有凭据，不能替代生产环境的进程隔离。Agent schema 预留，尚无记忆表或向量检索。

## 迁移

[scripts/local.py](../scripts/local.py) 在事务级咨询锁 36001 下按文件名顺序执行 [SQL 迁移](../packages/database/migrations)，public.bi_migrations 保存版本与散列。已执行文件若变化直接失败，新变更另加编号脚本。首次迁移创建六个 schema 和核心表，002 增加分页异常视图。失败会回滚本次事务；已成功的变更需通过下一次前向迁移修正。

ODS 以数据集和序列化主键为联合主键，run_id 引用 app.run。DWD 使用渠道和外部订单号、工单号或 SKU 做主键，金额为 numeric(14,2)。订单时间为 timestamptz，按业务时区聚合。dwd.plan 当前仅保存一个预测截面。源外键由读取器做完整性校验。粒度和关系见 [数仓映射](Data-Warehouse.md)。

make db-check 覆盖六个命名空间、ADS 读取、越权拒绝、默认只读和向量距离。保留 .runtime/local.env 与实例配对。不要向已初始化实例重新生成密码文件。
