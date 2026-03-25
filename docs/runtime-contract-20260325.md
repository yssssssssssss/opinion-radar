# Opinion Radar Runtime Contract

**日期**: 2026-03-25  
**范围**: 本地运行 / 未来云部署前置约束  
**状态**: 当前真实环境已验证

---

## 1. 当前已真实验证的范围

截至 **2026-03-25**，以下链路已经在本机真实环境通过：

- `xiaohongshu -> LLM -> report`
- `weibo -> LLM -> report`
- `zhihu -> LLM -> report`
- `smzdm -> LLM -> report`

也就是说，当前项目不是“只能跑假流程”，而是：

- **四平台本地真实闭环可运行**

---

## 2. 运行面硬约束

### 2.1 opencli 不是 SDK，是运行时

项目对 `opencli` 的依赖应视为：

- capability runtime
- browser bridge
- platform command entry

不要把它当成稳定统一 SDK。

### 2.2 浏览器环境是硬依赖

当前四个平台都依赖浏览器环境：

- daemon
- extension / browser bridge
- cookie / 登录态

缺任意一项，都可能导致：

- `OPENCLI_DAEMON_START_TIMEOUT`
- `OPENCLI_BROWSER_REQUIRED`
- `OPENCLI_COOKIE_REQUIRED`

### 2.3 本地默认前提

当前本地真实闭环默认前提：

- `opencli doctor` 通过
- 浏览器扩展已连接
- cookie 已可用
- `.env` 已配置 LLM key

### 2.4 云部署不是直接把本地命令搬上去

未来上云时，必须单独回答：

1. 云上浏览器怎么提供
2. `opencli` daemon 怎么保持可用
3. cookie 怎么注入与更新
4. 网络出口是否触发平台风控或 Cloudflare 风控

---

## 3. LLM 运行契约

### 3.1 base_url 已可达

已验证：

- `https://new.xychatai.com/codex/v1/responses`

可返回：

- `401 Missing Authorization header`（无鉴权探针）
- `200 text/event-stream`（带鉴权直连）

### 3.2 当前关键兼容点

真实环境中，默认 Python 客户端签名会触发 Cloudflare 1010。

因此当前项目内的兼容约束是：

- 必须显式发送稳定 `User-Agent`
- 保留 `Accept: text/event-stream, application/json`
- 客户端必须兼容 JSON / SSE 两种响应形态

这不是“可有可无的优化”，而是当前运行契约的一部分。

### 3.3 云部署风险

即使本地可用，云环境仍可能再次触发：

- Cloudflare 403 / 1010
- 机房出口风控
- 不同 TLS / HTTP 指纹导致的拦截

因此上线前必须在目标出口环境重做真实 smoke。

---

## 4. 平台差异契约

### 4.1 xiaohongshu

当前实测特点：

- 有 `title / author / likes / url`
- `author` 里可能混入时间信息
- 当前只按 `title_only` 处理

### 4.2 weibo

当前实测特点：

- 有 `title / author / time / url`
- `time` 是中文时间文本
- 当前未做统一标准时间解析

### 4.3 zhihu

当前实测特点：

- 有 `title / type / author / votes`
- 当前样本里没有 `url`

因此当前契约必须接受：

- 报告可能没有来源链接
- 但任务、raw、analysis、report 仍可闭环

### 4.4 smzdm

当前实测特点：

- 有 `title / mall / comments / price / url`
- 部分 `url` 是协议相对路径 `//...`

项目内已做修正：

- 自动标准化为 `https://...`

---

## 5. 本地启动契约

当前本地模板模式下：

- FastAPI 启动时自动初始化 SQLite 目录与基础表

这解决的是：

- “服务启动成功，但第一次写任务时表不存在”

但要明确：

- 这只是本地模板开发便利措施
- 云部署和正式迁移仍建议走 Alembic

---

## 6. 当前不承诺的能力

截至 **2026-03-25**，当前项目**不应对外承诺**：

- 全文级舆情分析
- 稳定正文抓取
- 统一标准时间线
- 云环境零调整直接可跑
- 无 cookie / 无浏览器运行

当前真实成立的能力边界是：

- **四平台 search-result 级别的风控线索扫描与报告**

---

## 7. 下一阶段建议

1. 前端联调最小工作台
2. 补报告预览 / 下载 API
3. 把部署前 smoke checklist 固化成脚本
4. 在目标云环境做一次完整真实冒烟
