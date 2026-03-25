# Technical Design Document: Opinion Radar

**版本**: 1.1  
**日期**: 2026-03-24  
**状态**: Ready for Implementation  
**作者**: OpenAI Codex

---

## 1. 技术目标

构建一个本地优先的舆情分析系统，满足以下冻结目标：

1. 支持 `xiaohongshu`、`weibo`、`zhihu`、`smzdm` 四个平台 search 能力接入
2. 通过 `opencli` + 本机浏览器环境完成采集
3. 保存任务级 raw search 快照、标准化快照、分析结果、报告文件
4. 用 SQLite 做本地索引与历史管理
5. 用本地文件系统存放大对象与报告产物
6. 用 LLM + 规则生成面向公关风控的风险线索分析与报告
7. 在失败时明确区分 collector 失败与 pipeline 失败
8. 当前只支持本地部署，未来可迁移到云服务器部署

---

## 2. 控制合同（Control Contract）

### Primary Setpoint
做成一个**单用户、本地启动、四平台、串行任务、基于 search 结果、可追溯、可分类失败、可生成风控报告**的闭环系统。

### Acceptance
满足以下条件视为达标：

1. 用户能创建任务并看到阶段推进
2. 四个平台 collector 都能接入统一流程
3. 成功任务可生成 Markdown/HTML 报告
4. 失败任务可区分失败类别并查看日志
5. 报告可追溯到分析结果、标准化快照和原始快照

### Guardrails
- 不引入 Redis、Celery、分布式调度
- 不做跨任务全局真相源
- 不做历史重分析功能
- 不把分析结果回写到标准化事实表
- 不把 API Key 写进仓库
- 不默认假设四个平台都有完整正文

### Recovery Target
- 单个任务失败不影响其他任务
- 取消或失败后，worker 能恢复到可继续处理下一个任务的状态

### Boundary
本轮允许触碰：
- 前端页面与 API
- 本地 worker
- SQLite schema
- 本地文件目录
- `opencli` 采集适配层
- LLM 分析层

本轮不触碰：
- 云端调度系统
- 多用户权限
- 分布式队列
- 多平台合并分析

---

## 3. 总体架构

```text
[ React Frontend ]
        |
        v
[ FastAPI Backend ]
        |
        +--> Task API / History API / Report API
        +--> Serial Worker
        +--> Collector Adapters
        +--> Normalizer
        +--> Analyzer Pipeline
        +--> Report Renderer
        |
        v
[ SQLite + Local Filesystem ]
        |
        +--> data/raw
        +--> data/analysis
        +--> data/reports
        +--> data/db
```

### 架构原则

1. `opencli` 是 capability runtime，不是稳定统一 SDK
2. 原始输出必须先落盘，再做后续处理
3. 标准化数据是事实层，分析结果是派生层
4. 每个任务保留独立快照，不做跨任务全局合并
5. worker 串行执行，先求稳定，再求吞吐
6. 失败分类必须贯穿任务、日志、接口和前端展示
7. 第一阶段默认围绕 search-result facts，不承诺全文事实

---

## 4. 技术选型

## 4.1 后端

- **Python 3.11+**
- **FastAPI**：API 与本地服务
- **SQLAlchemy 2.x**：ORM
- **Alembic**：数据库迁移
- **Pydantic v2**：配置与请求校验
- **Jinja2**：报告模板
- **OpenAI-compatible SDK**：LLM 调用（Responses API 兼容）

## 4.2 前端

- **React**
- **TypeScript**
- **Vite**
- **React Query**：服务端状态管理
- **ECharts / Recharts**：图表
- **shadcn/ui 或 Ant Design**：组件库，二选一，不要混用

## 4.3 数据与存储

- **SQLite**：本地索引与关系
- **Local Filesystem**：raw JSON、analysis JSON、Markdown、HTML

## 4.4 任务机制

- 单进程后端 + 单串行 worker
- DB 记录任务状态、阶段、重试次数、错误分类
- 默认自动重试有限次，支持人工重跑

---

## 5. 部署边界

## 5.1 当前部署形态

本阶段只支持本地启动：

- `frontend` 本地 dev/build
- `backend` 本地运行
- `opencli` 在本机运行
- 采集依赖本机浏览器环境和登录态
- 真实 search 依赖 daemon / browser bridge，不能假设瞬时返回

## 5.2 未来云部署预留

仅做以下预留，不提前引入复杂度：

1. 所有路径由 `DATA_ROOT` 控制
2. 所有模型配置由环境变量控制
3. 采集适配层与分析层不直接依赖页面代码
4. 文件路径与 URL 暴露分离

---

## 6. 目录设计

```text
opinion-radar/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── db/
│   │   ├── models/
│   │   ├── repositories/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── collectors/
│   │   ├── normalizers/
│   │   ├── analyzers/
│   │   ├── reports/
│   │   ├── workers/
│   │   └── llm/
│   └── tests/
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   ├── hooks/
│   │   └── types/
├── data/
│   ├── raw/
│   ├── analysis/
│   ├── reports/
│   └── db/
└── docs/
```

说明：
- `repositories/` 单独拆出，别把 ORM 操作塞爆 service
- `llm/` 单独封装，避免分析器里直接散落模型调用

---

## 7. 任务状态机设计

## 7.1 状态设计

任务主状态：

- `pending`
- `running`
- `success`
- `failed`
- `canceled`

任务阶段：

- `queued`
- `collecting`
- `normalizing`
- `analyzing`
- `reporting`
- `done`

为什么分两层：
- `status` 表示生命周期结果
- `stage` 表示当前执行位置

别把所有东西都塞进一个字段里。

## 7.2 状态转换

```text
pending/queued
  -> running/collecting
  -> running/normalizing
  -> running/analyzing
  -> running/reporting
  -> success/done

pending/*
  -> canceled/done

running/*
  -> canceled/done

running/*
  -> failed/done
```

## 7.3 重试策略

- 默认 `max_retries = 2`
- 总尝试次数 = 1 次初始执行 + 2 次自动重试
- 自动重试只针对可重试错误：
  - `COLLECTOR_TIMEOUT`
  - `COLLECTOR_BROWSER_UNAVAILABLE`
  - `LLM_TIMEOUT`
  - `SYSTEM_TRANSIENT_ERROR`
- 以下错误默认不自动重试：
  - `COLLECTOR_AUTH_EXPIRED`
  - `COLLECTOR_OUTPUT_INVALID`
  - `NORMALIZATION_SCHEMA_ERROR`
  - `REPORT_TEMPLATE_ERROR`

## 7.4 取消语义

- `pending` 任务：直接取消
- `running` 任务：标记 `cancel_requested`，并终止当前子进程 / 当前分析步骤
- 被取消任务不得写成 `failed`

---

## 8. 核心流程设计

## 8.1 正常流程

```text
Create Task
-> Save task(pending, queued)
-> Worker claims next pending task
-> Set running/collecting
-> Execute opencli collector
-> Save raw JSON snapshot
-> Set running/normalizing
-> Normalize and dedupe within task
-> Save normalized snapshot
-> Set running/analyzing
-> Run analyzer pipeline (LLM + rules)
-> Save analysis results
-> Set running/reporting
-> Render markdown/html report
-> Save report version
-> Mark success/done
```

## 8.2 失败流程

```text
Task running
-> Failure occurs
-> Classify error category
-> Persist stderr / traceback / stage
-> Decide retryable or not
-> Retry or mark failed
```

## 8.3 手动重跑流程

```text
Select historical task
-> Copy platform/query params/options
-> Create a brand new task
-> Run full pipeline again
```

注意：
- **手动重跑不是重新分析旧快照**
- 它是一个新任务，产生新快照、新分析、新报告

---

## 9. opencli 集成设计

## 9.1 集成原则

通过 Python `subprocess` 调用 `opencli`，读取 JSON 输出。

硬规则：

1. 使用参数数组调用，不经过 shell
2. 强制要求 JSON 输出
3. 标准输出作为 raw 数据输入
4. 标准错误进入任务日志
5. 退出码、超时、stderr 摘要必须落库
6. collector 层不得直接做标准化或分析逻辑
7. 先做 capability audit，再执行真实平台命令

## 9.2 运行层分工

建议拆成两层：

### `OpenCLIRunner`
- 执行命令
- 管理 timeout
- 捕获 stdout / stderr / exit code
- 负责 JSON 解析和失败分类

### `PlatformCollector`
- 构造平台命令
- 映射平台参数
- 解释当前平台 search 输出
- 不负责调度、分析和报告

## 9.3 Collector 抽象

```python
class BaseCollector:
    platform: str

    def build_command(self, query: CollectRequest) -> list[str]: ...
    def collect(self, query: CollectRequest) -> CollectResult: ...
```

平台实现：
- `OpenCliXiaohongshuCollector`
- `OpenCliWeiboCollector`
- `OpenCliZhihuCollector`
- `OpenCliSmzdmCollector`

## 9.4 浏览器依赖

采集依赖本机浏览器环境，因此 collector 必须显式检查：

- `opencli` 可执行文件是否存在
- 浏览器环境是否可用
- 当前平台登录态是否可用
- daemon / bridge 是否可启动

## 9.5 capability audit

启动时建议缓存以下快照：

- `opencli list`
- `opencli <platform> --help`
- `opencli <platform> search --help`

这样可以知道当前本机到底有哪些能力、参数和输出列。

## 9.6 采集超时与产物

建议默认：
- 单次 collector 超时：`300s`
- 单次任务总超时：`1800s`

collector 必须产出：
- `command_json`
- `exit_code`
- `stdout_file`（成功时）
- `stderr_snippet`
- `started_at` / `finished_at`

## 9.5 失败分类

collector 侧失败分类：

- `COLLECTOR_CMD_NOT_FOUND`
- `OPENCLI_DAEMON_START_TIMEOUT`
- `OPENCLI_BROWSER_REQUIRED`
- `OPENCLI_COOKIE_REQUIRED`
- `OPENCLI_OUTPUT_SCHEMA_MISMATCH`
- `COLLECTOR_BROWSER_UNAVAILABLE`
- `COLLECTOR_AUTH_EXPIRED`
- `COLLECTOR_TIMEOUT`
- `COLLECTOR_CMD_FAILED`
- `COLLECTOR_OUTPUT_INVALID`

pipeline 侧失败分类：

- `NORMALIZATION_SCHEMA_ERROR`
- `NORMALIZATION_DATA_ERROR`
- `LLM_REQUEST_ERROR`
- `LLM_TIMEOUT`
- `ANALYSIS_OUTPUT_INVALID`
- `REPORT_TEMPLATE_ERROR`
- `REPORT_RENDER_ERROR`
- `SYSTEM_TRANSIENT_ERROR`
- `SYSTEM_FATAL_ERROR`

这是控制面底线。分不清失败来源，系统就不可维护。

---

## 10. 标准化模型设计

## 10.1 第一阶段统一 search-result 模型

```json
{
  "task_id": "task_xxx",
  "platform": "xiaohongshu",
  "keyword": "瑞幸咖啡",
  "title": "新品咖啡真的一般",
  "author_name": "用户A",
  "url": "https://example.com/post/abc123",
  "publish_time": "2026-03-24T10:00:00+08:00",
  "rank": 1,
  "metric_1": 100,
  "metric_2": 12,
  "evidence_level": "title_only",
  "extra_json": {}
}
```

## 10.2 冻结规则

- 标准化表只保存事实字段
- 不在标准化表里保存 `sentiment`、`risk_level` 之类派生结果
- 每个任务保留独立标准化快照
- 不做跨任务去重事实源
- 第一阶段不默认要求 `content` 一定存在

## 10.3 去重策略

仅在**单任务内部**去重，优先级：

1. `platform + post_id`
2. `platform + url`
3. `content_hash`

---

## 11. 数据存储设计

## 11.1 存储原则

采用“**SQLite 存索引 + 文件系统存文件**”方案。

理由很简单：
- raw JSON 不适合全塞数据库
- 报告和分析产物天然是文件
- SQLite 更适合做查询、索引和追溯关系

## 11.2 数据表设计

### 表 1：tasks

```sql
CREATE TABLE tasks (
  id TEXT PRIMARY KEY,
  platform TEXT NOT NULL,
  keyword TEXT NOT NULL,
  query_params_json TEXT NOT NULL,
  status TEXT NOT NULL,
  current_stage TEXT NOT NULL,
  progress INTEGER DEFAULT 0,
  retry_count INTEGER DEFAULT 0,
  max_retries INTEGER DEFAULT 2,
  error_category TEXT,
  error_code TEXT,
  error_message TEXT,
  collector_exit_code INTEGER,
  cancel_requested INTEGER DEFAULT 0,
  started_at DATETIME,
  finished_at DATETIME,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL
);
```

### 表 2：task_logs

```sql
CREATE TABLE task_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  task_id TEXT NOT NULL,
  stage TEXT,
  level TEXT NOT NULL,
  category TEXT,
  message TEXT NOT NULL,
  details_json TEXT,
  created_at DATETIME NOT NULL
);
```

### 表 3：raw_documents

```sql
CREATE TABLE raw_documents (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL,
  platform TEXT NOT NULL,
  keyword TEXT NOT NULL,
  file_path TEXT NOT NULL,
  file_hash TEXT,
  record_count INTEGER DEFAULT 0,
  command_json TEXT,
  stderr_path TEXT,
  created_at DATETIME NOT NULL
);
```

### 表 4：normalized_documents

```sql
CREATE TABLE normalized_documents (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL,
  raw_document_id TEXT NOT NULL,
  platform TEXT NOT NULL,
  keyword TEXT NOT NULL,
  source_index INTEGER,
  dedupe_key TEXT,
  content_hash TEXT,
  post_id TEXT,
  title TEXT,
  content TEXT,
  author_name TEXT,
  author_id TEXT,
  url TEXT,
  publish_time DATETIME,
  rank INTEGER,
  evidence_level TEXT,
  likes INTEGER,
  comments INTEGER,
  shares INTEGER,
  language TEXT,
  extra_json TEXT,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL
);
```

### 表 5：analysis_runs

```sql
CREATE TABLE analysis_runs (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL,
  analysis_type TEXT NOT NULL,
  status TEXT NOT NULL,
  input_document_count INTEGER DEFAULT 0,
  analyzer_version TEXT NOT NULL,
  prompt_version TEXT,
  model_provider TEXT NOT NULL,
  model_name TEXT NOT NULL,
  model_reasoning_effort TEXT,
  config_json TEXT,
  started_at DATETIME,
  finished_at DATETIME,
  created_at DATETIME NOT NULL
);
```

### 表 6：analysis_results

```sql
CREATE TABLE analysis_results (
  id TEXT PRIMARY KEY,
  analysis_run_id TEXT NOT NULL,
  result_type TEXT NOT NULL,
  result_json TEXT NOT NULL,
  evidence_document_ids_json TEXT,
  created_at DATETIME NOT NULL
);
```

### 表 7：reports

```sql
CREATE TABLE reports (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL,
  title TEXT NOT NULL,
  report_type TEXT NOT NULL,
  current_version_id TEXT,
  latest_version_no INTEGER DEFAULT 0,
  created_at DATETIME NOT NULL,
  updated_at DATETIME NOT NULL
);
```

### 表 8：report_versions

```sql
CREATE TABLE report_versions (
  id TEXT PRIMARY KEY,
  report_id TEXT NOT NULL,
  analysis_run_id TEXT NOT NULL,
  version_no INTEGER NOT NULL,
  summary TEXT,
  source_snapshot_json TEXT,
  markdown_path TEXT,
  html_path TEXT,
  created_at DATETIME NOT NULL
);
```

## 11.3 索引建议

至少补这些索引：

- `tasks(status, created_at)`
- `tasks(platform, keyword, created_at)`
- `task_logs(task_id, created_at)`
- `raw_documents(task_id)`
- `normalized_documents(task_id, publish_time)`
- `normalized_documents(task_id, dedupe_key)`
- `analysis_runs(task_id, created_at)`
- `report_versions(report_id, version_no)`

---

## 12. LLM 集成设计

## 12.1 集成原则

第一阶段分析必须接 LLM，但不要把系统做成“全靠提示词碰碰运气”。

建议模式：
- 规则负责结构化预处理、风险词命中、样本筛选
- LLM 负责摘要、归因整理、主题归纳、风险解释
- 第一阶段默认处理 search 结果，不默认处理全文正文

## 12.2 配置方式

模型配置通过环境变量注入，**不要把真实 Key 写进文档或仓库**。

建议环境变量：

```bash
OPINION_RADAR_LLM_PROVIDER=custom
OPINION_RADAR_LLM_BASE_URL=https://new.xychatai.com/codex/v1
OPINION_RADAR_LLM_MODEL=gpt-5.4-xhigh
OPINION_RADAR_LLM_REASONING_EFFORT=high
OPINION_RADAR_LLM_DISABLE_RESPONSE_STORAGE=true
OPINION_RADAR_LLM_API_KEY=***
```

## 12.3 保存什么

每次分析至少保存：

- `model_provider`
- `model_name`
- `model_reasoning_effort`
- `prompt_version`
- `analyzer_version`
- `config_json`
- `input_document_count`
- 输出 JSON
- 关联样本 ID

## 12.4 不保存什么

- 不把真实 API Key 存数据库
- 不把分析结果塞进 `normalized_documents`

---

## 13. 分析器设计

## 13.1 分析器拆分

建议保留四个分析器：

1. `sentiment_analyzer`
2. `topic_analyzer`
3. `risk_analyzer`
4. `summary_analyzer`

## 13.2 第一阶段实现策略

### 情感分析
- LLM 主判定
- 可加少量规则校验明显风险词或否定词
- 如果只有标题证据，应在输出中显式标注 `title_only`

### 主题分析
- 先做关键词聚合 + LLM 主题归纳

### 风险识别
- 规则词典做高召回
- LLM 做风险分类与解释

### 摘要分析
- 生成管理层摘要
- 强制包含风险结论和代表样本

---

## 14. 报告生成设计

## 14.1 产物格式

第一阶段：
- Markdown
- HTML

## 14.2 模板结构

第一阶段只做一套**公关风控模板**，内容固定：

1. 基本信息
2. 执行摘要
3. 样本概览
4. 情感分布
5. 热点主题
6. 风险点分析
7. 代表性样本
8. 建议动作
9. 原始来源链接
10. 证据级别说明

## 14.3 版本管理

规则：
- `reports` 是逻辑实体
- `report_versions` 是不可变版本
- 每次生成新报告版本，只新增 `report_versions`
- `reports.current_version_id` 指向当前头版本

不要覆盖旧文件。覆盖旧版本就是制造双真相。

---

## 15. API 设计

## 15.1 任务 API

### `POST /api/tasks`
创建任务

请求示例：

```json
{
  "platform": "xiaohongshu",
  "keyword": "瑞幸咖啡",
  "limit": 50,
  "time_range": "7d",
  "with_detail": true,
  "auto_report": true
}
```

### `GET /api/tasks`
任务列表，支持筛选：
- `platform`
- `keyword`
- `status`
- `date_from`
- `date_to`

### `GET /api/tasks/{task_id}`
任务详情，返回：
- task 基本信息
- 当前状态与阶段
- 错误分类
- 关联 raw/analysis/report 摘要

### `GET /api/tasks/{task_id}/logs`
任务日志列表

### `POST /api/tasks/{task_id}/cancel`
取消任务

### `POST /api/tasks/{task_id}/retry`
重试失败任务

### `POST /api/tasks/{task_id}/rerun`
复制原任务参数，创建新任务重新执行全流程

## 15.2 数据 API

### `GET /api/documents/normalized`
标准化内容列表

### `GET /api/documents/{document_id}`
标准化内容详情

## 15.3 报告 API

### `GET /api/reports`
报告列表

### `GET /api/reports/{report_id}`
报告详情 + 当前版本

### `GET /api/reports/{report_id}/versions`
报告版本列表

### `GET /api/reports/{report_id}/download`
下载当前版本文件

## 15.4 历史 API

### `GET /api/history/tasks`
历史任务列表

### `GET /api/history/reports`
历史报告列表

说明：
- 第一阶段**没有** `/reanalyze` 接口

---

## 16. 前端设计

## 16.1 页面拆分

### Dashboard
- 最近任务
- 最近报告
- 失败任务摘要
- 风险摘要

### Tasks
- 任务列表
- 任务详情
- 日志面板
- 取消 / 重试 / 重跑操作

### Documents
- 标准化内容列表
- 单条内容详情抽屉

### Reports
- 报告列表
- 报告预览
- 报告版本历史
- 下载

### History
- 历史任务
- 历史报告

## 16.2 前端状态管理

- React Query 负责服务端状态
- 表单状态本地管理
- 长任务状态用轮询，SSE 为可选增强

别一开始就为了“高级感”引入过度状态管理。

---

## 17. 安全与稳定性

## 17.1 命令执行安全

- 平台名和参数做白名单校验
- `subprocess` 使用参数数组
- 不接受用户直接输入任意 shell

## 17.2 凭证安全

- API Key 仅通过环境变量读取
- 日志中不得打印完整 Key
- 配置文件中仅保留变量名，不保留真实密钥

## 17.3 文件安全

- 所有文件落到受控目录
- 文件名使用 `task_id` / `hash` / `version_no`
- 禁止直接用用户输入做文件名

## 17.4 数据一致性

- raw 文件落盘成功后再写 raw 索引
- 标准化完成后再进入分析
- 报告生成完成后再更新 `current_version_id`
- 任务失败不得留下半成品头版本指针

---

## 18. 测试方案

## 18.1 L0：快回路

- collector 命令构造测试
- normalizer 字段映射测试
- analyzer 输出结构测试
- report renderer 模板测试
- 任务状态机测试

## 18.2 L1：中回路

- fake collector + fake llm 的完整流程集成测试
- 失败分类落库测试
- 文件与 DB 一致性测试
- 取消 / 重试 / 重跑流程测试
- capability audit 测试
- 平台 command builder 测试

## 18.3 L2：慢回路 / 真实环境 Gate

必须做真实 gate：
- 本机 `opencli` 可用性
- `opencli list` / `--help` / `search --help` capability audit
- 本机浏览器依赖
- 至少四个平台各跑一次 smoke task
- 验证 collector 失败与 pipeline 失败展示是否正确

说明：
- L0/L1 通过不代表真实采集环境通过
- 浏览器环境、登录态、平台变动，只能在 L2 看见

---

## 19. 开发阶段划分

### Phase 1：基础骨架
- 后端目录
- SQLite 模型
- 前端路由骨架
- 任务状态机

### Phase 2：采集与持久化
- 四平台 collector
- raw 文件保存
- 失败分类
- 串行 worker

### Phase 3：标准化与分析
- 标准化入库
- LLM 适配
- 分析结果落库

### Phase 4：报告与历史
- 报告模板
- 报告版本管理
- 历史查询
- 下载接口

### Phase 5：前端收口
- 仪表盘
- 任务详情
- 报告预览
- 历史页

---

## 20. 未来扩展点

1. 云服务器部署
2. PostgreSQL 迁移
3. 定时任务
4. PDF 导出
5. 多平台对比分析
6. 告警与订阅

---

## 21. 结论

这套设计现在正式收敛为：

1. `opencli` 是 capability runtime，不是稳定统一 SDK
2. 任务以**独立快照**为真相边界，不做跨任务全局合并
3. 第一阶段以 search-result facts 为主，不默认承诺全文内容
4. 标准化层与分析层严格分离
5. worker 串行执行，先稳住控制面
6. 失败分类必须能分清 collector 与 pipeline
7. LLM 接入通过环境变量配置，不把敏感信息写进仓库

守住这几条，项目就能开始干，而且不容易半路烂掉。
