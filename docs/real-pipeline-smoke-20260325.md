# Real Pipeline Smoke Report

**日期**: 2026-03-25  
**环境**: 本机真实环境（沙箱外）  
**平台**: `xiaohongshu`  
**链路**: `opencli search -> normalize -> custom responses LLM -> report`

## 1. 执行方式

执行脚本：

```bash
cd backend
PYTHONPATH=. .venv/bin/python scripts/smoke_real_pipeline.py
```

默认参数：

- platform: `xiaohongshu`
- keyword: `瑞幸咖啡`
- limit: `5`

## 2. 结果

执行结果：

```json
{
  "ok": true,
  "task_id": "task_2b8d401a8b48",
  "status": "success",
  "stage": "done",
  "progress": 100
}
```

## 3. 落盘产物

本次成功生成：

- `backend/data/raw/task_2b8d401a8b48/raw_f7fb0d3a869c.json`
- `backend/data/analysis/task_2b8d401a8b48/analysis_9b95710c93cd.json`
- `backend/data/reports/task_2b8d401a8b48/report_089b3e74b5f9.md`
- `backend/data/reports/task_2b8d401a8b48/report_089b3e74b5f9.html`

## 4. 样例结论

报告摘要显示：

- 当前以日常消费讨论为主
- 整体声量偏正向
- 存在轻中度负面情绪传播风险

这与标题级证据输入范围一致，没有出现明显“臆造正文”的失控现象。

## 5. 工程裁决

截至 **2026-03-25**，以下闭环已在真实环境下成立：

1. `opencli` 真实采集可用
2. 标准化与落盘可用
3. 自定义 LLM Responses 接口可用
4. 报告渲染与快照落盘可用

因此当前项目已经具备：

- **本地真实闭环 MVP 可运行性**

下一步更合理的重点是：

- 对 `weibo / zhihu / smzdm` 逐个平台补真实全链路 smoke
- 补前端联调
- 收口云部署前的运行约束
