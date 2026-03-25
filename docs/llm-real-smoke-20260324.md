# Real LLM Smoke Report

**日期**: 2026-03-24  
**环境**: 本机真实环境（沙箱外）  
**链路**: real opencli search + real custom Responses API

## 1. 配置来源

本次接入按用户提供的配置进行：

- provider: `custom`
- wire_api: `responses`
- model: `gpt-5.4-xhigh`
- reasoning_effort: `high`
- base_url: `https://new.xychatai.com/codex/v1`

注意：

- 真实 key **没有写入仓库**
- 仅用于一次性进程内验证

## 2. 代码接入状态

当前已实现：

- `CustomResponsesLLMClient`
- `RealAnalysisPipeline`
- `execute-real` 任务链路中的真实 LLM 调用
- JSON schema 约束输出
- `LLM_CONFIG_MISSING / LLM_REQUEST_ERROR / LLM_TIMEOUT / ANALYSIS_OUTPUT_INVALID` 错误分类

## 3. 真实测试结果

在 **2026-03-24** 真实运行：

- `xiaohongshu search`：成功
- LLM 请求：失败

项目链路结果：

- `REAL_LLM_EXEC_ERROR 502`
- `REAL_LLM_ERROR_CATEGORY = LLM_REQUEST_ERROR`

## 4. 失败根因

真实响应返回了 Cloudflare 403 / Error 1010，摘要如下：

- 目标站点：`tokens.xychatai.com`
- 现象：`Access denied`
- 原因描述：访问被基于浏览器签名拦截

这说明：

### 不是代码逻辑错误

当前失败点不在：

- opencli collector
- 任务状态机
- 数据落盘
- JSON schema 解析逻辑

### 而是在外部 LLM 网关侧

当前环境下，该 custom provider 被 Cloudflare 拦截。

> 更新（2026-03-25）：
>
> 后续再次对 `https://new.xychatai.com/codex/v1/responses` 做了**最小 curl 直连验证**，该 URL 已出现过 **HTTP 200 + SSE** 的成功返回。
>
> 因此，`2026-03-24` 这次失败结论应收敛为：
>
> - 当次端到端失败事实成立
> - 但“网关绝对不可达”这个结论已经**不再成立**
> - 当前更合理的判断是：
>   - 需要继续区分 **请求载荷/客户端兼容性问题**
>   - 与 **外部网关阶段性拦截问题**
>
> 所以截至 `2026-03-25`，真实 LLM 的最新工程状态应表述为：
>
> - **base_url 已被至少一次直连成功验证**
> - **项目代码已改为兼容 JSON / SSE 两种响应形态**
> - **仍需重新做一次带真实 key 的端到端 smoke，才能最终裁决**
>
> 同时在 `2026-03-25` 又做了一次**不带密钥**的探针：
>
> - `POST https://new.xychatai.com/codex/v1/responses`
> - 返回：`HTTP 401`
> - body：`{"error":"Missing Authorization header"}`
>
> 这进一步说明：**当前 base_url 网络层是可达的**，不是 DNS/链路层故障。

## 5. 裁决

截至 **2026-03-24**：

1. **真实 opencli search 已验证可用**
2. **真实 custom LLM 接口代码已接好**
3. **2026-03-24 当次任务失败原因为 Cloudflare 403 / 1010，但该结论不是最终全局结论**

因此当前最准确的工程结论是：

- **采集链路已真实可用**
- **真实 LLM 接口已完成工程接入并已加固 JSON/SSE 解析**
- **端到端真实 LLM 业务链路仍需一次最新 smoke 复核**

## 6. 建议后续动作

1. 保留当前 `User-Agent` 兼容修正，不要回退到默认 `Python-urllib/*`
2. 按平台继续做真实全链路回归
3. 在云部署前单独验证：
   - opencli 浏览器运行面
   - cookie 注入方式
   - 远程网络出口是否触发 Cloudflare 风控

---

## 7. 最新结果（2026-03-25）

在 **2026-03-25** 再次验证后，结论已经更新：

### 7.1 curl 直连（带真实鉴权）

- 请求地址：`https://new.xychatai.com/codex/v1/responses`
- 结果：`HTTP 200`
- 返回：`text/event-stream`
- 最小 prompt 成功返回 `ok`

### 7.2 Python 客户端失败根因

使用项目内 Python 客户端调用时，出现：

- `Cloudflare 403`
- `Error 1010: Access denied`
- `browser_signature_banned`

随后做对照实验确认：

- **curl 成功**
- **Python 默认 urllib 失败**

因此根因收敛为：

- **不是 key 问题**
- **不是 base_url 不通**
- **主要是默认 Python 客户端签名 / User-Agent 被 Cloudflare 拦截**

### 7.3 工程修正

项目已做修正：

- `CustomResponsesLLMClient` 显式发送稳定 `User-Agent`
- 保留 `Accept: text/event-stream, application/json`
- 保留 JSON / SSE 双解析

### 7.4 修正后结果

修正后真实脚本：

- `backend/scripts/smoke_real_llm.py`

在 **2026-03-25** 已成功返回结构化分析结果。

### 7.5 当前裁决

截至 **2026-03-25**：

1. **真实 LLM 已打通**
2. **真实 opencli search 已打通**
3. **真实端到端链路已可继续推进**

当前外部风险不再是“接口不可用”，而是：

- 后续换运行环境时，仍可能再次触发 Cloudflare 风控
- 因此需要把当前请求头兼容策略视为运行契约的一部分
