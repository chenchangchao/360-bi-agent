# 版本路线

|阶段|范围|退出条件|
|---|---|---|
|v0.1 本地验证|订单、成本和补货三种视图，四层数仓、基准校验、关联模拟样本|输入到浏览器可追溯，失败不发布，权限与幂等可测|
|v0.2 指标和报表|先明确指标、时区、维度与访问范围，再逐步扩展至 24 项业务报表|同口径图表和 SQL 数值一致，合成场景与原始快照隔离|
|v0.3 单 Agent|DeepSeek、OpenAI-compatible Provider、工具注册、LangChain、LangGraph StateGraph、SSE|工具调用可回放，取消与失败可追踪|
|v0.4 检索与 SQL|pgvector 混合检索、安全只读 Text2SQL、Checkpoint 和长期记忆|越权测试、查询预算、来源引用和恢复机制可验证|
|后续协作与评估|多 Agent、PostgreSQL/邮件/飞书 MCP、定期日报周报月报、What/Why/How、LangSmith 与六维评估、双语面试库|先用离线真值验收，再单独授权外部动作|

正式环境计划使用 Oracle Cloud、Docker Compose 和 Nginx。域名、TLS、密钥管理、数据公开授权、备份、告警和恢复演练均留到部署任务。本版没有创建远程资源。
