# Opinion Radar Implementation Plan

**版本**: 1.0  
**日期**: 2026-03-24  
**状态**: Ready to Execute

---

## 1. 目标

基于已冻结的 PRD 与技术设计，按最小可验证路径落地一个：

- 单用户
- 本地优先
- 四平台采集
- 串行任务执行
- 独立任务快照
- LLM 分析
- 公关风控报告
- 失败可分类
- 可追溯

系统。

---

## 2. 落地原则

1. **先骨架，后能力**：先把任务、状态、存储、日志骨架立住，再接采集与分析。
2. **先 fake，后 real**：先用 fake collector / fake llm 打通流程，再接真实 `opencli` 和真实模型。
3. **先单路径闭环，后多页面完善**：先保证“创建任务 -> 报告生成”闭环，再补仪表盘和历史页。
4. **先把失败分清，再追求成功率**：collector 失败和 pipeline 失败必须一开始就能分出来。
5. **所有阶段都要有验证命令**：没有可执行验证，就不算完成。

---

## 3. 建议实施顺序

### Phase 0：仓库与运行基线

目标：把项目从“只有文档”变成“可开发”。

产物：
- backend 基础目录
- frontend 基础目录
- 统一 README
- 环境变量样例文件
- 本地数据目录

验收：
- 后端能启动健康检查接口
- 前端能启动空白首页

---

### Phase 1：任务与存储骨架

目标：先把控制面和状态面立住。

产物：
- SQLite 初始化
- Alembic 首版迁移
- `tasks` / `task_logs` / `raw_documents` / `normalized_documents` / `analysis_runs` / `analysis_results` / `reports` / `report_versions` 模型
- 任务状态机
- 串行 worker 骨架
- 任务 API 基础 CRUD

验收：
- 能创建任务
- 能看到状态从 `pending` 到 `running`
- 任务日志能写入数据库
- 能取消一个 pending 任务

---

### Phase 2：Fake 闭环

目标：在没有真实平台依赖的情况下先打通主链。

产物：
- fake collector
- fake llm adapter
- normalizer 骨架
- analyzer pipeline 骨架
- report renderer 骨架

验收：
- 一个 fake 任务可走完整链路
- 生成 raw 文件、normalized 记录、analysis 记录、report 文件
- 能在任务详情页看到完整阶段推进

---

### Phase 3：真实 opencli 接入

目标：把四平台 collector 接进来。

产物：
- `OpenCliXiaohongshuCollector`
- `OpenCliWeiboCollector`
- `OpenCliZhihuCollector`
- `OpenCliSmzdmCollector`
- collector 错误分类
- 子进程超时与取消机制

验收：
- 四个平台至少各有一个 smoke 任务可执行
- collector 失败可分类展示
- stderr、exit code、命令上下文可追溯

---

### Phase 4：标准化与任务内去重

目标：把 raw 数据变成稳定事实层。

产物：
- 四平台 normalizer
- 统一内容模型
- 任务内去重逻辑
- 原始快照 -> 标准化记录回溯关系

验收：
- 下游分析不依赖平台原始 JSON 结构
- 任务内重复内容能被去重
- 任意标准化记录都能追到 raw 文件

---

### Phase 5：真实 LLM 分析

目标：让分析链路从 fake 变成真实能力。

产物：
- 自定义 provider 适配
- prompt version 管理
- sentiment/topic/risk/summary 四类分析器
- analysis result schema
- evidence document ids 保存

验收：
- 能用真实模型生成结构化分析结果
- 分析结果包含风险摘要与代表样本
- 保存模型配置、版本、输入范围

---

### Phase 6：报告与历史

目标：交付风控报告主能力。

产物：
- Markdown 报告模板
- HTML 渲染模板
- `reports` / `report_versions` 管理逻辑
- 报告预览与下载 API
- 历史任务 / 历史报告查询 API

验收：
- 成功任务自动生成报告
- 报告可预览、可下载
- 报告可追溯到 analysis 与任务快照
- 新版本不会覆盖旧版本

---

### Phase 7：前端收口

目标：把主工作台补齐到可用。

产物：
- 新建任务页
- 任务列表页
- 任务详情页（状态、阶段、日志、失败分类）
- 数据浏览页
- 报告中心
- 历史记录页

验收：
- 用户不看数据库也能完成完整操作链路
- 失败任务定位路径清晰
- 历史查询顺畅

---

### Phase 8：真实环境 Gate

目标：不让“测试都绿了但真实环境没法用”这种烂事发生。

产物：
- 四平台 smoke checklist
- 浏览器依赖 checklist
- LLM 连通性 checklist
- 失败分类回归清单

验收：
- 四个平台至少各成功跑通一次
- 至少制造一次 collector 失败并确认展示正确
- 至少制造一次 pipeline 失败并确认展示正确

---

## 4. 关键技术决策清单

## 4.1 必须先定

1. 前端组件库二选一：`shadcn/ui` 或 `Ant Design`
2. 后端包管理：`uv` 或 `poetry`
3. 前端包管理：`pnpm` 或 `npm`
4. 默认抓取参数：
   - 默认 limit
   - 最大 limit
   - 默认时间范围
   - 默认是否抓详情

## 4.2 可以边做边定

1. 图表库用 ECharts 还是 Recharts
2. 任务详情页日志是否用 SSE
3. 风险词典首版粒度

---

## 5. 建议的验证策略

## L0：纯本地快回路

- `backend` 单元测试
- schema / state machine 测试
- normalizer 测试
- report renderer 测试

## L1：假依赖中回路

- fake collector + fake llm 集成测试
- 取消 / 重试 / 重跑流程
- 文件与 DB 一致性

## L2：真实环境慢回路

- 真 `opencli`
- 真浏览器环境
- 真登录态
- 真模型调用
- 四平台 smoke

---

## 6. 风险优先级

### P0
- opencli 命令模板与真实环境不一致
- 浏览器依赖导致 collector 不稳定
- LLM 输出结构不稳定
- 任务取消不能正确终止子进程

### P1
- 平台字段漂移导致 normalizer 易坏
- 报告模板过度依赖某平台字段
- SQLite 查询在历史数据增加后变慢

### P2
- 前端体验不够顺手
- 图表表现一般

---

## 7. 推荐首次开发切片

如果现在就开始写代码，建议第一刀只做这 6 件事：

1. 后端 app skeleton
2. SQLite + Alembic 首版 schema
3. 任务状态机 + 串行 worker
4. fake collector
5. fake llm
6. 最小报告生成

这 6 件事做完，就能验证主架构不是空想。

---

## 8. 完成定义（Definition of Done）

一个阶段算完成，至少满足：

1. 代码已落地
2. 有明确验证命令
3. 关键日志可观测
4. 失败路径至少测过一次
5. 不破坏已完成阶段的回归

---

## 9. 下一步建议

最合理的下一步不是直接怼四个平台，而是：

1. 先起项目骨架
2. 先打 fake 闭环
3. 再接真实 `opencli`
4. 最后做前端收口

别反过来。
