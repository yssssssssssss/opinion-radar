# OpenCLI Capability Audit

**日期**: 2026-03-24  
**来源**: 本机 `opencli` 实测  
**状态**: Local capability snapshot

## 1. 结论

本机 `opencli` 的真实定位是：

- 能力运行时
- 本地工具/网站命令注册层
- Agent 可发现、可调用的 CLI 平台

因此在 Opinion Radar 里，`opencli` 应被视为：

**capability runtime + platform command entry**

不是“稳定统一的数据 SDK”。

## 2. 已确认的项目相关平台

### xiaohongshu
- 命令：`search / user / feed / notifications / download`
- `search` 参数：`<query> --limit -f`
- 输出列：`rank, title, author, likes, url`
- 策略：`cookie`
- 浏览器：`yes`

### weibo
- 命令：`hot / search`
- `search` 参数：`<keyword> --limit -f`
- 输出列：`rank, title, author, time, url`
- 策略：`cookie`
- 浏览器：`yes`

### zhihu
- 命令：`search / hot / question / download`
- `search` 参数：`<query> --limit -f`
- 输出列：`rank, title, type, author, votes`
- 策略：`cookie`
- 浏览器：`yes`

### smzdm
- 命令：`search`
- `search` 参数：`<query> --limit -f`
- 输出列：`rank, title, price, mall, comments, url`
- 策略：`cookie`
- 浏览器：`yes`

## 3. 已确认的现实约束

1. 参数名不完全统一：`query` 与 `keyword` 并存
2. 输出字段不统一：四个平台 search 输出列不同
3. 浏览器与 cookie 是硬依赖
4. 真实 search 依赖 daemon / browser bridge

## 4. 本机实测记录

在 **2026-03-24** 本机执行：

```bash
opencli xiaohongshu search "瑞幸咖啡" --limit 1 -f json -v
```

15 秒超时，只捕获到 stderr：

```text
[opencli] Starting daemon (js)...
```

说明至少当前环境下，真实 search 不是“瞬时命令”，必须把 daemon/browser 健康检查纳入方案。

## 5. 对项目的影响

当前最现实的 MVP 是：

**基于 search 结果的舆情线索扫描与风控报告**

而不是直接承诺：

- 四平台全文级舆情分析
- 统一完整正文字段
- 稳定秒级返回

## 6. 真实 smoke 补充结论（2026-03-24）

在 **沙箱外本机真实环境** 进一步验证后：

- `opencli doctor` 通过
- `xiaohongshu / weibo / zhihu / smzdm` 均已跑通项目级 `real-search pipeline`

补充说明：

- 之前在沙箱内看到的 daemon not running，属于环境隔离导致的假失败
- 真正可信的结果以沙箱外测试为准

