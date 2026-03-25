# Cloud Deployment Prep

**日期**: 2026-03-25  
**状态**: 预备版，基于本地真实闭环结果收口

## 1. 当前结论

截至 **2026-03-25**：

- 本地四平台真实闭环已成立
- 但云部署不能被视为“直接复制本地启动命令”

真正高风险的不是 FastAPI/React 本身，而是：

- `opencli`
- 浏览器环境
- cookie / 登录态
- LLM 网关风控

## 2. 云部署最小分层

建议至少拆成三层理解：

1. **Web 层**
   - FastAPI
   - React/Vite 构建产物
2. **采集运行层**
   - `opencli`
   - daemon
   - browser / CDP bridge
   - cookie
3. **外部网关层**
   - 平台侧风控
   - LLM provider / Cloudflare

如果只部署 Web 层，不验证后两层，等于没部署完成。

## 3. 当前已补的运行配置

### 后端

- `BACKEND_HOST`
- `BACKEND_PORT`
- `BACKEND_RELOAD`
- `CORS_ALLOW_ORIGINS`

### 前端

- `VITE_API_BASE_URL`

### 样例文件

- 根目录：`.env.example`
- 前端目录：`frontend/.env.example`

## 4. 启动脚本

已提供：

- `scripts/start-backend.sh`
- `scripts/start-frontend.sh`
- `scripts/preflight-cloud.sh`

用途：

- `start-backend.sh`：按环境变量启动 FastAPI
- `start-frontend.sh`：本地启动 Vite dev
- `preflight-cloud.sh`：做部署前快速检查

## 5. 目标机必须重做的真实验证

上线前必须在目标环境重做：

1. `opencli doctor`
2. 四平台至少各一次 `execute-real`
3. `scripts/smoke_real_llm.py`
4. `scripts/smoke_real_pipeline.py`

## 6. 关键风险

### 6.1 浏览器运行面

如果目标机没有可用浏览器/CDP/扩展：

- 本地能跑
- 云上就会直接失效

### 6.2 cookie 生命周期

cookie 在云上通常不是“一次配置永久可用”。

必须回答：

- 谁注入
- 谁更新
- 失效后怎么恢复

### 6.3 LLM 风控

本地已验证过：

- `curl` 可通
- 默认 Python 客户端签名曾被 Cloudflare 1010 拦截

所以目标环境必须保留：

- 稳定 `User-Agent`
- 真实网络出口验证

### 6.4 CORS

当前已支持 `CORS_ALLOW_ORIGINS`。

如果未来前端和后端分域，必须正确设置，否则前端联调会失败。

## 7. 当前建议

短期建议不要直接承诺“云上可一键上线”。

更准确的说法是：

- **本地真实闭环已成立**
- **云部署前的运行契约已初步收口**
- **仍需目标环境真实 smoke 才能裁决**
