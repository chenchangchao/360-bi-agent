# 面试追问 / Interview notes

## 1. 为什么 HTTP 200 还会漏单？ / Why can a successful fetch lose orders?

成功响应只代表收到了响应。第 7 页部分返回，第 21 页跳过，独立快照键差集才给出实际漏单量。核对本地键后再检查补数快照本身的完整性，可避免已修复库掩盖抓取截断。

The original and repaired snapshots remain separate. Key comparison measures loss even when transport reports success. See [reconcile](../apps/worker/reconcile.py).

## 2. 全量读如何做到增量写？ / Why does replay change zero rows?

对源主键做冲突处理，只在内容不同的情况下更新，排除每次运行都变化的任务 ID。日志每次追加。旧键消失时拒绝发布，以免误删历史。

The upsert compares business values using IS DISTINCT FROM. A retry may add an audit entry while leaving facts unchanged. See [batches](../apps/worker/pipeline.py) and [database tests](../tests/test_database.py).

## 3. 为什么每单成本不同？ / Why does one SKU have several costs?

基础机序列号决定批次，内存和硬盘按 FIFO 消耗。同一 SKU 有五个成本档。费用先按订单聚合，再减去已回收的旧件分摊，避免重复计价。

The unit follows its original lot. Component availability changes after each job. Recovered value leaves the finished unit cost. See [costs](../apps/worker/cost.py).

## 4. 如何防止预测泄漏？ / How do we avoid look-ahead?

每折先切时间，再回填该折历史。缺货目标不参加评分，同仓渠道不得重复累计有货天数。建议量为零仍可能在覆盖期后缺货。

Imputation is scoped to the training prefix. An eight-week stock trajectory can show a later shortage even when the shorter replenishment window is covered. See [choose and plans](../apps/worker/forecast.py).

## 5. 看板怎么保证一致？ / How do the charts share one snapshot?

ETL 在单个事务里发布事实与任务状态。API 用可重复读事务查多个视图，客户端从同一次 REST 响应计算卡片和图表。

Publication is atomic. All aggregates are read in one repeatable-read transaction. See [Fastify](../apps/api/src/server.ts) and [browser verification](../tests/browser.mjs).

## 6. Agent 只读如何验证？ / How is the agent constrained?

用独立登录角色，仅授予 ADS 查询权，默认事务只读。权限检查实际尝试读取原始层和改写明细层，均预期失败。自然语言 SQL 安全策略留给后续版本。

Database privileges enforce the boundary even if a client changes a session default. The agent currently exposes readiness only. See [role checks](../scripts/local.py) and [FastAPI](../apps/agent/main.py).
