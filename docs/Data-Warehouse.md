# 分层和血缘

|输入|目标|粒度与变换|
|---|---|---|
|字典的全部 22 表、离线 API|ods.record|数据集 × 源主键，JSON 载荷、来源、变更任务|
|平台、本地、分页、离线订单|dwd.orders|渠道 × 订单，UTC 时间、USD 金额、补入标志|
|工单、批次、序列号、BOM、费用和假设|dwd.cost|一张工单，三批次、成品成本和贡献 USD|
|产品、周需求、库存、在途、供应策略|dwd.plan|一款成品，8 周预测、首次风险日、覆盖期、建议件数|
|订单事实|dws.hourly|洛杉矶本地小时，补齐前后单量和订单金额|
|小时汇总|ads.overview|看板查询投影，API 仅输出聚合|
|合成客户、商品、广告、销售、库存、工单|独立本地 JSONL|供异常评估，排除在原题订单看板之外|

每日存货金额、渠道和供应商等维表保留在 ODS，供口径核验。Q1 是流程设计，没有独立事实输入。维度关系在载入时验证，JSON 层不伪造物理外键。

```mermaid
erDiagram
    CHANNEL ||--o{ ORDERS : identifies
    SALES_ORDER ||--|{ SALES_LINE : contains
    SALES_ORDER ||--o{ CHARGE : incurs
    SALES_LINE ||--o| WORK_ORDER : fulfills
    BOM ||--|{ BOM_LINE : requires
    PRODUCT ||--o{ BOM_LINE : material
    BOM ||--o{ WORK_ORDER : defines
    SERIALIZED_UNIT ||--o{ WORK_ORDER : upgraded
    LOT ||--o{ SERIALIZED_UNIT : origin
    LOT ||--o{ STOCK : balance
    WAREHOUSE ||--o{ STOCK : holds
    PRODUCT ||--o{ LOT : batches
    WORK_ORDER ||--|| COST : calculates
    PRODUCT ||--o{ DEMAND : weekly
    WAREHOUSE ||--o{ DEMAND : location
    CHANNEL ||--o{ DEMAND : sales
    PRODUCT ||--o{ SNAPSHOT : inventory
    PRODUCT ||--o{ INBOUND : receives
    VENDOR ||--o{ POLICY : supplies
    PRODUCT ||--o{ POLICY : rules
    PRODUCT ||--o{ PLAN : forecasts
    RUN ||--o{ RECORD : changed
```
