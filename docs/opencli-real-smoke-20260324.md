# OpenCLI Real Smoke Report

**日期**: 2026-03-24  
**环境**: 本机真实环境（沙箱外）  
**前提**: `opencli doctor` 通过

## 1. doctor 结果

```text
opencli v1.3.3 doctor

[OK] Daemon: running on port 19825
[OK] Extension: connected
[OK] Connectivity: connected in 0.4s

Everything looks good!
```

结论：

- daemon 正常
- extension 已连接
- 浏览器桥接链路正常

## 2. 项目级 real-search pipeline 结果

### xiaohongshu
- 结果：`success done`

### weibo
- 结果：`success done`

### zhihu
- 结果：`success done`

### smzdm
- 结果：`success done`

结论：

- 截至 **2026-03-24**，四个平台在本机真实环境中都已能跑通项目级 `real-search pipeline`
- 当日结论对应的阶段仍是：
  - real collector
  - fake analysis

> 更新（2026-03-25）：
>
> 后续已经补齐真实 LLM，并完成四平台真实全链路闭环验证。
>
> 最新状态请以以下文档为准：
>
> - `docs/llm-real-smoke-20260324.md`
> - `docs/real-pipeline-smoke-20260325.md`
> - `docs/real-pipeline-smoke-20260325-multi-platform.md`

## 3. 真实 JSON 样本摘要

### 3.1 xiaohongshu search

真实样本字段：

- `rank`
- `author`
- `author_url`
- `likes`
- `title`
- `url`

观察：

- `author` 字段里混入了时间信息（如 `创意太上头1天前`）
- `likes` 是字符串
- `url` 指向搜索结果页链接

### 3.2 weibo search

真实样本字段：

- `rank`
- `author`
- `time`
- `title`
- `url`

观察：

- `time` 存在且格式为中文相对时间（如 `今天11:08`）
- `url` 存在

### 3.3 zhihu search

真实样本字段：

- `rank`
- `title`
- `type`
- `author`
- `votes`

观察：

- 当前样本里 **没有 `url`**
- `type` 存在
- `votes` 为整数

### 3.4 smzdm search

真实样本字段：

- `comments`
- `mall`
- `price`
- `rank`
- `title`
- `url`

观察：

- `comments` 为整数
- `price` 为文本，不宜直接当数值
- `mall` 可作为来源/商家字段

## 4. 当前 collector 映射结论

### 已成立

- xiaohongshu：`title/author/likes/url`
- weibo：`title/author/time/url`
- zhihu：`title/type/author/votes`
- smzdm：`title/price/mall/comments/url`

### 当前统一证据级别

全部按：

- `evidence_level = title_only`

这是正确的，先不要自欺欺人。

## 5. 当前仍然存在的边界

1. xiaohongshu 的 `author` 需考虑拆出时间
2. zhihu 当前 search 样本缺 `url`
3. 不同平台没有统一的正文内容
4. 当前分析仍是 fake，真实 LLM 还没接

## 6. 裁决

截至 **2026-03-24**，Opinion Radar 的第一阶段 MVP 可以正式定义为：

**基于 opencli 多平台 search 结果的风险线索扫描与风控报告系统。**

这不是全文级舆情系统，但它已经是一个真实可跑的产品骨架。
