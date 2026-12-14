# 03 · 数据仓库与质量复验

## D1 检查结论

2026-12-14 使用 PostgreSQL 18.7、pgvector 0.8.1。原有 54636 库只在默认只读、5 秒超时、可重复读事务下执行查询，并核对 `transaction_read_only=on`。初始化、迁移、ETL、故障注入和变更仅在新建的 55687 集群。两库事实层计数、订单时段和金额、成本汇总及订单差集一致。以下逐键和参考文件复核在测试库完成。任务日志独立，不能按两库相等验收。

|对象|实查规模|粒度、有效性与边界|
|---|---:|---|
|ods.record|30,844 行，23 集合|22 张表加 1 份离线 API。dataset + business_key 唯一，origin 和 run_id 可追溯至最后一次内容变化。|
|dwd.orders|10,120|渠道 + 外部单号，UTC 时点、USD、修复标志。|
|dwd.cost|12|每工单一台，3 个批次、成本和贡献。|
|dwd.plan|4|每 SKU 一条，预测数组各 8 周。未把仓、快照日纳入主键。|
|dws.hourly / ads.overview|15 / 15|洛杉矶本地小时视图，2026-09-21 00 至 14 时有数据。不能据此认定全天业务都已发生。|
|ads.costs / ads.replenishment|5 / 4|单位成本档与 SKU 计划视图。|
|ads.page_anomaly|2|分页日志过滤视图，第 7、21 页。|
|app.run|测试库 5 条|2 次 CSV 成功、SQLite 失败和重试成功各 1 次、XLSX 成功 1 次。|
|agent|0 张业务表|schema 存在，未持久化 Agent 状态。数据库中 vector 类型列为 0。|

### 数据来源和幂等性

1. `apps/worker/sources.py:51-138` 使用 Polars 读 CSV、openpyxl 只读读取工作簿、SQLite 只读不可变连接。`tests/test_business.py:22-34` 验证 22 张规范化表内容相同、同键等值折叠、冲突键拒绝、空白 SKU 拒绝。另在内存构造孤立订单行，`load` 拒绝并抛出 ValueError。主键和目录声明的引用受检。仅 ODS 的运行号有对应数据库外键，JSON 内业务关系主要靠应用。
2. 首次 CSV 发布，顺序按 ODS、订单、成本、计划计算，变更为 30,844 / 10,120 / 12 / 4。对 `(dataset, JSON 编码的业务键) → payload` 从输入重新构造映射，与 ODS 全量读取比较，30,844 对 30,844 且字典相等。该步复用了源规范化函数，另用 SQL 差集和独立参考输出校验计算结果。
3. 再跑 CSV，SQLite 注入临时超时后重试，XLSX 重放，完成时业务变更均为 0，成功日志的 fingerprints 只有 1 组。`tests/test_database.py:13-66` 先更新再抛错，回滚后验证状态顺序和聚合，又在强制回滚事务中将一行金额加 1，重放变更数为 1 → 0。两项通过。
4. `apps/worker/pipeline.py:20-45、48-91、94-122` 按 2,000 行分批，ON CONFLICT 和 IS DISTINCT FROM 忽略 origin、run_id 的单独变化。事务锁与发布原子性可见，最多 3 次临时故障尝试。全量重读再差量写，固定数量门槛 10,120 单与 12 工单，已有目标键消失时拒绝发布。无水位、CDC、版本归档或并发压力验证。失败日志仅存异常类型，连接中断时日志完整性未验。
5. 原题模拟包、submission 基准、补数 JSONL 和独立场景生成器有不同路径。`apps/worker/simulate.py:16-39、87-94` 可复用原题 SKU，输出不在当前 ETL 输入中。现有 Demo 不能保证只展示可公开合成数据。Q1 的系统所有权和切换记录在 `docs/Data-Profiling.md:7-9`，没有真实 ERP 同步或写回。

## 业务验算

**Q2 订单** · `apps/worker/reconcile.py:11-77` 和 `tests/test_business.py:37-44`。渠道 1，OPEN，USD，无偏移输入视作 UTC。洛杉矶业务日对应 UTC 09-21 07 时至 09-22 07 时的半开窗口。平台 10,120、本地 9,850，共有键内容差 0，多余 0，缺失 270。第 7 页 HTTP 200 收到 350 行，缺 150，第 21 页缺 120。按离线 JSONL 顺序每 500 行重建页号，并验证集合等于基准。补后缺失、多余、差异都为 0，金额合计 7,590,000 USD，补回 202,500 USD，完整率 97.33% → 100%。只能定位分页现象，网络根因和线上重试未验证。

**Q3 批次与贡献** · `apps/worker/cost.py:19-28、32-104` 和 `tests/test_business.py:47-58`。仓 1，序列号绑定基础机批次，配件按收货时间和批次 ID 先进先出，消耗可售库存。三项成本加人工减回收分摊。订单额减 POSTED 费用和成本得到贡献。按工单编号关联 `submission/Q3/q3_order_cost.csv`，数据库三批次、成本、贡献 **12/12** 吻合，5 档，总成本 **9,854 USD**，总贡献 **1,976 USD**。空库存被拒。单机单单假设不支持多行订单分摊，贡献不能当财务净利润。

**Q4 补货** · `apps/worker/forecast.py:19-52、55-85、88-140` 与 `tests/test_business.py:61-74`。仓 2，2026-09-28 截止，16 周 × 4 SKU × 2 渠道为 128 行需求，4 行不足 7 天，8 行有促销。快照和策略各 8 行，在途 3 行。净销量扣取消退货后按有货天数和促销因子还原。逐折仅填补历史，最近 4 周滚动绝对误差选 NAIVE、MA4、TREND。覆盖期取交期加复核期，安全库存含交期波动。只计覆盖期已确认在途，按最小起订量和包装向上取整。风险周为未来 8 周预计结余首次为负。对 `submission/Q4/forecast.csv` 和 `replenishment.csv` 复核数据库，方法与预测 **32/32**，可用、在途、安全量、覆盖、建议和风险日 **4/4** 相符。未逐个复核模型每折误差，未做未来真实销量检验。

|SKU|模型|可用|在途|安全量|覆盖周|建议量|风险周起始|
|---|---|---:|---:|---:|---:|---:|---|
|DELL-32-1T|TREND|12|0|4.21|5|30|2026-10-05|
|HP-16-1T|TREND|65|0|2.68|3|0|2026-11-16|
|LEN-32-1T|TREND|26|5|4.34|4|15|2026-10-19|
|LEN-32-2T|MA4|40|20|9.01|4|35|2026-10-05|

## 反例与数据风险

|复现方法|实测|影响|
|---|---|---|
|测试库强制回滚事务，复制第 7 页日志，仅把业务状态改成 OK，保留后续游标和 350 行|worker 仍报 7、21，`ads.page_anomaly` 只剩 21。`002_diagnostics.sql:1-5` 仅按状态过滤，API 以视图为驱动|DQ1，漏列 150 单所在页。原样本正常显示两页。|
|同样隔离，将首笔已存在订单的本地金额设为 1，运行 publish|缺 270、共有键差 1，补后差 0。ADS 修复数 271，金额 203,225，缺口仍为 150 + 120。回滚后复查修复数 270，总额 7,590,000|DQ2，`reconcile.py:67-69` 合并两种修复，`001_core.sql:39-44` 汇总全额，`page.tsx:183-198` 将其展示为补回。|
|内存去除首条已过账费用后单独调用 costs|贡献变为 2,072，未报警|DQ3，首次输入不全可能静默高估。|
|内存去除 448 条日库存金额中的一条再调用 plans|仍生成计划|DQ3，该表不参与预测，缺少独立完整性检查。后两例仅为计算函数测试，已有库键数门槛可能拦截实际删行。|

各题在自己的时间、仓库和币种约束内可解释。未统一跨题时间和可换算币种，DWD 无币种维度。模拟金额为分，仓库为十进制 USD。带偏移时点需防 `replace(tzinfo=UTC)` 覆盖原偏移及追加重复后缀。`pipeline.py:103-109` 用事务时间 now() 记成功完成时间，无法精确代表实际完成时刻。

## 可复核的只读 SQL

以下摘录本轮查询。两条差集 SQL 对应当前单一业务窗口，扩窗应先应用同样的渠道、币种、状态和时间过滤。

```sql
SELECT dataset,count(*) FROM ods.record GROUP BY dataset ORDER BY dataset;
SELECT table_schema,table_type,count(*) FROM information_schema.tables
 WHERE table_schema IN ('agent','ods','dwd','dws','ads','app') GROUP BY 1,2 ORDER BY 1;
SELECT min(hour),max(hour),sum(orders),sum(repaired),sum(amount),sum(recovered) FROM ads.overview;
SELECT * FROM ads.page_anomaly ORDER BY page;
SELECT count(*),sum(cost),sum(contribution),count(DISTINCT cost) FROM dwd.cost;
SELECT sku,method,available,inbound,safety,coverage,suggested,risk FROM ads.replenishment ORDER BY sku;
SELECT source,status,count(*) FROM app.run GROUP BY source,status ORDER BY 1,2;
SELECT count(DISTINCT summary->'fingerprints') FROM app.run WHERE status='success';
WITH diff AS (
 SELECT a.business_key,b.business_key AS local_key
 FROM (SELECT * FROM ods.record WHERE dataset='q2_platform_order') a
 FULL JOIN (SELECT * FROM ods.record WHERE dataset='q2_local_order') b USING(business_key))
SELECT count(*) FILTER(WHERE local_key IS NULL),
       count(*) FILTER(WHERE business_key IS NULL) FROM diff;
-- 270, 0
WITH src AS (
 SELECT (payload->>'channel_id')::int channel_id,payload->>'external_order_id' external_id,
        (payload->>'order_total')::numeric amount,
        (payload->>'ordered_at')::timestamp AT TIME ZONE 'UTC' ordered_at
 FROM ods.record WHERE dataset='q2_platform_order')
SELECT count(*) FROM src s FULL JOIN dwd.orders d USING(channel_id,external_id)
 WHERE s.amount IS DISTINCT FROM d.amount OR s.ordered_at IS DISTINCT FROM d.ordered_at;
-- 0
```

更多证据见[浏览器与应用实际 SQL](05-FUNCTIONAL-TEST-REPORT.md)、[缺陷清单](09-ISSUE-BACKLOG.md)。本报告包含本地样本汇总，公开前需按数据授权范围单独复审。
