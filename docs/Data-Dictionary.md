# 字段字典与来源映射

下表只包含结构。字段类型沿用 SQLite 声明，? 表示可空。每份源表以表名作为 ods.record 的 dataset，以主键数组作为 business_key。

|工作表|CSV|数据集 / SQLite 表|行数|主键|外键|
|---|---|---|---:|---|---|
|D_产品|q3_product.csv|product|10|product_id|—|
|D_仓库|q3_warehouse.csv|warehouse|2|warehouse_id|—|
|D_供应商|vendor.csv|vendor|3|vendor_id|—|
|D_渠道|channel.csv|channel|3|channel_id|—|
|Q2_平台订单|q2_independent_export.csv|q2_platform_order|10120|channel_id, external_order_id|channel_id → channel.channel_id|
|Q2_本地订单|q2_current_orders.csv|q2_local_order|9850|channel_id, external_order_id|channel_id → channel.channel_id|
|Q2_抓取日志|q2_page_log.csv|q2_page_log|21|page_log_id|—|
|Q3_库存批次|q3_inventory_lot.csv|inventory_lot|12|lot_id|product_id → product.product_id|
|Q3_当前库存|q3_stock_balance.csv|stock_balance|12|balance_id|lot_id → inventory_lot.lot_id, warehouse_id → warehouse.warehouse_id|
|Q3_序列号|q3_serialized_unit.csv|serialized_unit|12|unit_id|warehouse_id → warehouse.warehouse_id, current_lot_id → inventory_lot.lot_id, current_product_id → product.product_id|
|Q3_配置BOM|q3_bom.csv|bom|2|bom_id|output_product_id → product.product_id|
|Q3_配置明细|q3_bom_line.csv|bom_line|10|bom_line_id|product_id → product.product_id, bom_id → bom.bom_id|
|Q3_升级工单|q3_work_order.csv|work_order|12|work_order_id|sales_order_line_id → sales_order_line.sales_order_line_id, unit_id → serialized_unit.unit_id, warehouse_id → warehouse.warehouse_id, bom_id → bom.bom_id|
|Q3_销售订单|q3_sales_order.csv|sales_order|12|sales_order_id|channel_id → channel.channel_id|
|Q3_销售明细|q3_sales_order_line.csv|sales_order_line|12|sales_order_line_id|product_id → product.product_id, sales_order_id → sales_order.sales_order_id|
|Q3_订单费用|q3_sales_order_charge.csv|sales_order_charge|24|charge_id|sales_order_id → sales_order.sales_order_id|
|Q3_题目假设|q3_assumptions.csv|q3_assumptions|12|parameter|—|
|Q4_历史需求|q4_demand_history.csv|demand_history|128|history_id|channel_id → channel.channel_id, warehouse_id → warehouse.warehouse_id, product_id → product.product_id|
|Q4_库存快照|q4_inventory_snapshot.csv|inventory_snapshot|8|snapshot_id|warehouse_id → warehouse.warehouse_id, product_id → product.product_id|
|Q4_在途到货|q4_inbound_schedule.csv|inbound_schedule|3|inbound_id|warehouse_id → warehouse.warehouse_id, product_id → product.product_id|
|Q4_供应策略|q4_supply_policy.csv|supply_policy|8|policy_id|vendor_id → vendor.vendor_id, warehouse_id → warehouse.warehouse_id, product_id → product.product_id|
|Q4_每日库存金额|q4_inventory_value_daily.csv|inventory_value_daily|448|value_id|warehouse_id → warehouse.warehouse_id, product_id → product.product_id|

## product

`product_id INTEGER`、`sku TEXT`、`name TEXT`、`product_type TEXT`、`spec TEXT`、`serial_required INTEGER`、`lifecycle_status TEXT`

## warehouse

`warehouse_id INTEGER`、`warehouse_code TEXT`、`name TEXT`、`timezone_name TEXT`、`status TEXT`

## vendor

`vendor_id INTEGER`、`vendor_code TEXT`、`name TEXT`、`payment_terms TEXT`、`status TEXT`

## channel

`channel_id INTEGER`、`marketplace TEXT`、`store_code TEXT`、`timezone_name TEXT`

## q2_platform_order

`channel_id INTEGER`、`external_order_id TEXT`、`ordered_at TEXT`、`source_updated_at TEXT`、`status TEXT`、`currency TEXT`、`order_total TEXT`

## q2_local_order

`channel_id INTEGER`、`external_order_id TEXT`、`ordered_at TEXT`、`source_updated_at TEXT`、`status TEXT`、`currency TEXT`、`order_total TEXT`

## q2_page_log

`page_log_id INTEGER`、`run_id INTEGER`、`page_no INTEGER`、`attempt INTEGER`、`http_status INTEGER?`、`row_count INTEGER`、`next_cursor INTEGER?`、`status TEXT`、`error_message TEXT?`

## inventory_lot

`lot_id INTEGER`、`lot_code TEXT`、`product_id INTEGER`、`source_receipt_line_id INTEGER`、`unit_cost TEXT`、`currency TEXT`、`condition_code TEXT`、`received_at TEXT`

## stock_balance

`balance_id INTEGER`、`warehouse_id INTEGER`、`lot_id INTEGER`、`stock_bucket TEXT`、`quantity INTEGER`

## serialized_unit

`unit_id INTEGER`、`serial_no TEXT`、`current_product_id INTEGER`、`current_lot_id INTEGER`、`warehouse_id INTEGER`、`status TEXT`

## bom

`bom_id INTEGER`、`output_product_id INTEGER`、`version INTEGER`、`status TEXT`、`valid_from TEXT`

## bom_line

`bom_line_id INTEGER`、`bom_id INTEGER`、`product_id INTEGER`、`flow TEXT`、`quantity INTEGER`、`allocated_unit_value TEXT`

## work_order

`work_order_id INTEGER`、`work_order_no TEXT`、`bom_id INTEGER`、`warehouse_id INTEGER`、`unit_id INTEGER`、`sales_order_line_id INTEGER`、`status TEXT`

## sales_order

`sales_order_id INTEGER`、`channel_id INTEGER`、`external_order_id TEXT`、`currency TEXT`、`status TEXT`、`order_total TEXT`、`ordered_at TEXT`、`source_updated_at TEXT`

## sales_order_line

`sales_order_line_id INTEGER`、`sales_order_id INTEGER`、`external_line_id TEXT`、`product_id INTEGER`、`ordered_qty INTEGER`、`cancelled_qty INTEGER`、`unit_price TEXT`、`status TEXT`

## sales_order_charge

`charge_id INTEGER`、`sales_order_id INTEGER`、`charge_type TEXT`、`amount TEXT`、`currency TEXT`、`status TEXT`、`posted_at TEXT`

## q3_assumptions

`parameter TEXT`、`value TEXT`、`unit TEXT`、`meaning TEXT`

## demand_history

`history_id INTEGER`、`product_id INTEGER`、`warehouse_id INTEGER`、`channel_id INTEGER`、`week_start TEXT`、`ordered_qty INTEGER`、`cancelled_qty INTEGER`、`shipped_qty INTEGER`、`returned_qty INTEGER`、`in_stock_days INTEGER`、`promo_factor TEXT`、`cogs TEXT`

## inventory_snapshot

`snapshot_id INTEGER`、`product_id INTEGER`、`warehouse_id INTEGER`、`as_of TEXT`、`on_hand INTEGER`、`reserved INTEGER`、`blocked INTEGER`

## inbound_schedule

`inbound_id INTEGER`、`product_id INTEGER`、`warehouse_id INTEGER`、`open_qty INTEGER`、`eta TEXT`、`status TEXT`

## supply_policy

`policy_id INTEGER`、`product_id INTEGER`、`warehouse_id INTEGER`、`vendor_id INTEGER`、`lead_weeks TEXT`、`lead_std_weeks TEXT`、`review_weeks TEXT`、`service_z TEXT`、`moq INTEGER`、`pack_size INTEGER`、`make_or_buy TEXT`、`effective_from TEXT`

## inventory_value_daily

`value_id INTEGER`、`product_id INTEGER`、`warehouse_id INTEGER`、`value_date TEXT`、`inventory_value TEXT`

明细、汇总及服务层的粒度与单位见 [数仓映射](Data-Warehouse.md)。
