# Opinion Radar

本仓库当前包含：

- 产品文档
- 技术设计
- 实现计划
- Phase 0 + Phase 1 开发骨架

## 默认技术选型

- Frontend: React + TypeScript + Vite + pnpm
- Backend: FastAPI + SQLAlchemy + Alembic + uv
- UI: 预留 shadcn/ui，当前仅搭基础骨架，不做联网安装

## 目录

```text
backend/   FastAPI 后端
frontend/  React 前端
data/      本地数据目录
docs/      PRD / 技术设计 / 实现计划
```

## 当前状态

已完成：

- 文档冻结
- 后端基础目录
- 前端基础目录
- SQLite/Alembic 骨架
- 任务状态机与串行 worker 占位
- fake pipeline 最小闭环
- opencli capability audit 与真实 collector 基座
- 真实 custom LLM 接口代码接入
- 真实 LLM SSE/JSON 双形态解析加固
- 标题级、无 URL 搜索结果去重修正
- 真实 custom LLM 冒烟成功
- 真实全链路冒烟成功（xiaohongshu -> LLM -> report）
- 真实全链路冒烟成功（weibo / zhihu / smzdm）

未完成：

- 报告与历史完整闭环
- 云服务器部署与远程浏览器运行面收口

参考文档：

- `docs/real-pipeline-smoke-20260325.md`
- `docs/real-pipeline-smoke-20260325-multi-platform.md`
- `docs/runtime-contract-20260325.md`
- `docs/cloud-deployment-prep-20260325.md`

## 本地开发

### 一键启动

```bash
bash scripts/dev.sh
```

停止：

```bash
bash scripts/dev-stop.sh
```

### Backend

```bash
cp .env.example .env
# 按需填入 OPINION_RADAR_LLM_API_KEY

cd backend
uv sync
uv run uvicorn app.main:app --reload
```

说明：

- 本地启动时会自动初始化 SQLite 目录与基础表
- 这只用于本地模板开发；未来云部署仍建议走 Alembic

如需跑测试：

```bash
cd backend
uv sync --dev
```

本机 opencli 能力审计参考：

- `docs/opencli-capability-audit.md`

开发期 fake 闭环接口：

```bash
curl -X POST http://127.0.0.1:8000/api/tasks \
  -H 'Content-Type: application/json' \
  -d '{"platform":"xiaohongshu","keyword":"瑞幸咖啡","limit":3,"time_range":"7d","with_detail":true,"auto_report":true}'

curl -X POST http://127.0.0.1:8000/api/tasks/<task_id>/execute-fake
```

开发期真实 search 入口（依赖本机 opencli / 浏览器 / cookie / daemon）：

```bash
curl -X POST http://127.0.0.1:8000/api/tasks/<task_id>/execute-real
```

真实 LLM 直连冒烟：

```bash
cp .env.example .env
# 填入 OPINION_RADAR_LLM_API_KEY

cd backend
uv sync
PYTHONPATH=. uv run python scripts/smoke_real_llm.py
```

真实全链路冒烟（opencli search + normalize + LLM + report）：

```bash
cp .env.example .env
# 填入 OPINION_RADAR_LLM_API_KEY

cd backend
uv sync
PYTHONPATH=. uv run python scripts/smoke_real_pipeline.py
```

### Frontend

```bash
cd frontend
pnpm install
pnpm dev
```

前端开发默认通过 Vite 代理转发 `/api` 到：

- `http://127.0.0.1:8000`

因此本地联调启动顺序建议：

```bash
# terminal 1
cp .env.example .env
cd backend
uv sync --dev
bash ../scripts/start-backend.sh

# terminal 2
cd frontend
pnpm install
bash ../scripts/start-frontend.sh
```

## 注意

- 真实密钥必须通过环境变量注入
- 当前目录还不是 git 仓库
- 云部署前请先执行：`bash scripts/preflight-cloud.sh`
