# Real Multi-Platform Pipeline Smoke Report

**日期**: 2026-03-25  
**环境**: 本机真实环境（沙箱外）  
**链路**: `opencli search -> normalize -> custom responses LLM -> report`

## 1. 执行平台

本次对以下平台执行真实全链路 smoke：

- `weibo`
- `zhihu`
- `smzdm`

此前同日已验证：

- `xiaohongshu`

## 2. 结果

### weibo

```json
{
  "ok": true,
  "task_id": "task_ee69d14b89eb",
  "status": "success",
  "stage": "done",
  "progress": 100
}
```

### zhihu

```json
{
  "ok": true,
  "task_id": "task_2ccb596173c5",
  "status": "success",
  "stage": "done",
  "progress": 100
}
```

### smzdm

```json
{
  "ok": true,
  "task_id": "task_b731040a50e7",
  "status": "success",
  "stage": "done",
  "progress": 100
}
```

## 3. 产物

### weibo

- `backend/data/raw/task_ee69d14b89eb/raw_bc4f30ef6b20.json`
- `backend/data/analysis/task_ee69d14b89eb/analysis_427214040b78.json`
- `backend/data/reports/task_ee69d14b89eb/report_2f0b6008d370.md`
- `backend/data/reports/task_ee69d14b89eb/report_2f0b6008d370.html`

### zhihu

- `backend/data/raw/task_2ccb596173c5/raw_20f2e7f7b476.json`
- `backend/data/analysis/task_2ccb596173c5/analysis_feeb64a3ff4d.json`
- `backend/data/reports/task_2ccb596173c5/report_9c724931e587.md`
- `backend/data/reports/task_2ccb596173c5/report_9c724931e587.html`

### smzdm

- `backend/data/raw/task_b731040a50e7/raw_67fb9ea2749e.json`
- `backend/data/analysis/task_b731040a50e7/analysis_09ca14ca0eb8.json`
- `backend/data/reports/task_b731040a50e7/report_8d81c4b1bca3.md`
- `backend/data/reports/task_b731040a50e7/report_8d81c4b1bca3.html`

## 4. 平台差异

### weibo

- 结果可带来源链接
- 时间字段是中文文本，尚未统一标准化

### zhihu

- 当前样本缺少 `url`
- 因此报告“原始来源链接”部分可能为空
- 但不影响任务、分析、报告闭环成立

### smzdm

- 部分来源链接为协议相对地址 `//...`
- 已在项目内标准化为 `https://...`

## 5. 裁决

截至 **2026-03-25**，Opinion Radar 已在本机真实环境中完成：

- `xiaohongshu`
- `weibo`
- `zhihu`
- `smzdm`

四个平台的真实全链路闭环验证。

当前工程结论可以正式更新为：

- **四平台本地真实闭环 MVP 已成立**
