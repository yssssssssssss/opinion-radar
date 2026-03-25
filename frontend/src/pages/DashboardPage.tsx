import { useEffect, useMemo, useState, type FormEvent } from "react";
import type { ReactNode } from "react";

import { api } from "../services/api";
import type { Platform, ReportListItem, Task, TaskCreatePayload, TaskLog, TaskReport, TaskSnapshots } from "../types/api";

type TaskFormState = Omit<TaskCreatePayload, "platform">;

const defaultForm: TaskFormState = {
  keyword: "瑞幸咖啡",
  limit: 5,
  time_range: "7d",
  with_detail: true,
  auto_report: true
};

const platforms: Platform[] = ["xiaohongshu", "weibo", "zhihu", "smzdm"];
const historyStatuses = ["all", "pending", "running", "success", "failed"] as const;
type HistoryStatus = (typeof historyStatuses)[number];
type ViewMode = "new-task" | "history";

interface ParsedSection {
  title: string;
  lines: string[];
}

interface ParsedReport {
  title: string;
  meta: Array<{ label: string; value: string }>;
  sections: ParsedSection[];
}

function renderInlineMarkdown(text: string): ReactNode {
  const parts = text.split(/(\*\*.*?\*\*)/g).filter(Boolean);
  return parts.map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={`${part}-${index}`}>{part.slice(2, -2)}</strong>;
    }
    return part;
  });
}

function renderMarkdown(markdown: string): ReactNode {
  const lines = markdown.split("\n");
  const nodes: ReactNode[] = [];
  let listItems: string[] = [];
  let paragraphLines: string[] = [];

  const flushList = () => {
    if (listItems.length === 0) return;
    nodes.push(
      <ul key={`list-${nodes.length}`} className="markdown-list">
        {listItems.map((item, index) => (
          <li key={`${item}-${index}`}>{renderInlineMarkdown(item)}</li>
        ))}
      </ul>
    );
    listItems = [];
  };

  const flushParagraph = () => {
    if (paragraphLines.length === 0) return;
    nodes.push(
      <p key={`paragraph-${nodes.length}`} className="markdown-paragraph">
        {renderInlineMarkdown(paragraphLines.join(" "))}
      </p>
    );
    paragraphLines = [];
  };

  for (const rawLine of lines) {
    const line = rawLine.trim();

    if (!line) {
      flushList();
      flushParagraph();
      continue;
    }

    if (line.startsWith("### ")) {
      flushList();
      flushParagraph();
      nodes.push(
        <h3 key={`h3-${nodes.length}`} className="markdown-h3">
          {renderInlineMarkdown(line.slice(4))}
        </h3>
      );
      continue;
    }

    if (line.startsWith("## ")) {
      flushList();
      flushParagraph();
      nodes.push(
        <h2 key={`h2-${nodes.length}`} className="markdown-h2">
          {renderInlineMarkdown(line.slice(3))}
        </h2>
      );
      continue;
    }

    if (line.startsWith("# ")) {
      flushList();
      flushParagraph();
      nodes.push(
        <h1 key={`h1-${nodes.length}`} className="markdown-h1">
          {renderInlineMarkdown(line.slice(2))}
        </h1>
      );
      continue;
    }

    if (line.startsWith("- ")) {
      flushParagraph();
      listItems.push(line.slice(2));
      continue;
    }

    paragraphLines.push(line);
  }

  flushList();
  flushParagraph();
  return nodes;
}

function parseReport(markdown: string): ParsedReport {
  const lines = markdown.split("\n");
  let title = "报告";
  const meta: Array<{ label: string; value: string }> = [];
  const sections: ParsedSection[] = [];
  let currentSection: ParsedSection | null = null;

  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line) continue;

    if (line.startsWith("# ")) {
      title = line.slice(2).trim();
      continue;
    }

    if (line.startsWith("## ")) {
      currentSection = {
        title: line.slice(3).trim(),
        lines: []
      };
      sections.push(currentSection);
      continue;
    }

    if (!currentSection && line.startsWith("- ")) {
      const content = line.slice(2);
      const separatorIndex = content.indexOf("：");
      if (separatorIndex > 0) {
        meta.push({
          label: content.slice(0, separatorIndex),
          value: content.slice(separatorIndex + 1).trim()
        });
      }
      continue;
    }

    if (currentSection) {
      currentSection.lines.push(line);
    }
  }

  return { title, meta, sections };
}

function parseLabelValue(line: string): { label: string; value: string } | null {
  if (!line.startsWith("- ")) return null;
  const content = line.slice(2);
  const separatorIndex = content.indexOf("：");
  if (separatorIndex < 0) return null;
  return {
    label: content.slice(0, separatorIndex).trim(),
    value: content.slice(separatorIndex + 1).trim()
  };
}

function parseRiskLine(line: string): { level: string; label: string; reason: string } | null {
  const match = line.match(/^- \[(low|medium|high)\]\s*(.+?)：(.*)$/);
  if (!match) return null;
  return {
    level: match[1],
    label: match[2].trim(),
    reason: match[3].trim()
  };
}

function renderStructuredReport(markdown: string): ReactNode {
  const parsed = parseReport(markdown);

  return (
    <div className="structured-report">
      <section className="structured-hero">
        <div>
          <p className="eyebrow">Report Overview</p>
          <h2 className="structured-title">{parsed.title}</h2>
        </div>
        <div className="meta-chip-list">
          {parsed.meta.map((item) => (
            <div className="meta-chip" key={`${item.label}-${item.value}`}>
              <span>{item.label}</span>
              <strong>{item.value}</strong>
            </div>
          ))}
        </div>
      </section>

      {parsed.sections.map((section) => {
        if (section.title === "执行摘要") {
          return (
            <section className="structured-section" key={section.title}>
              <h3>{section.title}</h3>
              <p className="structured-summary">{section.lines.join(" ")}</p>
            </section>
          );
        }

        if (section.title === "情感分布") {
          const items = section.lines.map(parseLabelValue).filter(Boolean) as Array<{ label: string; value: string }>;
          return (
            <section className="structured-section" key={section.title}>
              <h3>{section.title}</h3>
              <div className="stats-grid">
                {items.map((item) => (
                  <div className="stat-card" key={item.label}>
                    <span>{item.label}</span>
                    <strong>{item.value}</strong>
                  </div>
                ))}
              </div>
            </section>
          );
        }

        if (section.title === "热点主题") {
          const items = section.lines.map((line) => line.replace(/^- /, "").trim()).filter(Boolean);
          return (
            <section className="structured-section" key={section.title}>
              <h3>{section.title}</h3>
              <div className="topics-grid">
                {items.map((item) => (
                  <div className="topic-card" key={item}>
                    {item}
                  </div>
                ))}
              </div>
            </section>
          );
        }

        if (section.title === "风险点") {
          const items = section.lines.map(parseRiskLine).filter(Boolean) as Array<{
            level: string;
            label: string;
            reason: string;
          }>;
          return (
            <section className="structured-section" key={section.title}>
              <h3>{section.title}</h3>
              <div className="risk-grid">
                {items.map((item) => (
                  <div className="risk-card" key={`${item.level}-${item.label}`}>
                    <div className="task-title-row">
                      <span className={`risk-badge risk-${item.level}`}>{item.level}</span>
                      <strong>{item.label}</strong>
                    </div>
                    <p>{item.reason}</p>
                  </div>
                ))}
              </div>
            </section>
          );
        }

        if (section.title === "原始来源链接") {
          const links = section.lines.map((line) => line.replace(/^- /, "").trim()).filter(Boolean);
          return (
            <section className="structured-section" key={section.title}>
              <h3>{section.title}</h3>
              <div className="source-list">
                {links.map((link) => (
                  <a className="source-link" href={link} key={link} rel="noreferrer" target="_blank">
                    {link}
                  </a>
                ))}
              </div>
            </section>
          );
        }

        return (
          <section className="structured-section" key={section.title}>
            <h3>{section.title}</h3>
            <div className="report-markdown-rendered">{renderMarkdown(`## ${section.title}\n${section.lines.join("\n")}`)}</div>
          </section>
        );
      })}
    </div>
  );
}

export function DashboardPage() {
  const [viewMode, setViewMode] = useState<ViewMode>("new-task");
  const [form, setForm] = useState<TaskFormState>(defaultForm);
  const [selectedPlatforms, setSelectedPlatforms] = useState<Platform[]>(["xiaohongshu"]);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [logs, setLogs] = useState<TaskLog[]>([]);
  const [report, setReport] = useState<TaskReport | null>(null);
  const [snapshots, setSnapshots] = useState<TaskSnapshots | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [taskKeywordFilter, setTaskKeywordFilter] = useState("");
  const [taskPlatformFilter, setTaskPlatformFilter] = useState<Platform | "all">("all");
  const [taskStatusFilter, setTaskStatusFilter] = useState<HistoryStatus>("all");

  const selectedTask = useMemo(
    () => tasks.find((task) => task.id === selectedTaskId) ?? null,
    [selectedTaskId, tasks]
  );

  const filteredTasks = useMemo(() => {
    return tasks.filter((task) => {
      if (taskPlatformFilter !== "all" && task.platform !== taskPlatformFilter) {
        return false;
      }
      if (taskStatusFilter !== "all" && task.status !== taskStatusFilter) {
        return false;
      }
      if (taskKeywordFilter.trim()) {
        return task.keyword.toLowerCase().includes(taskKeywordFilter.trim().toLowerCase());
      }
      return true;
    });
  }, [taskKeywordFilter, taskPlatformFilter, taskStatusFilter, tasks]);

  async function refreshTasks(preferredTaskId?: string): Promise<{ taskId: string | null; task: Task | null }> {
    const [nextTasks, nextReports] = await Promise.all([api.listTasks(), api.listReports()]);
    setTasks(nextTasks);
    setReports(nextReports);

    const candidateId = preferredTaskId ?? selectedTaskId;
    if (candidateId && nextTasks.some((task) => task.id === candidateId)) {
      setSelectedTaskId(candidateId);
      return {
        taskId: candidateId,
        task: nextTasks.find((task) => task.id === candidateId) ?? null
      };
    }

    const firstId = nextTasks[0]?.id ?? null;
    setSelectedTaskId(firstId);
    return {
      taskId: firstId,
      task: nextTasks.find((task) => task.id === firstId) ?? null
    };
  }

  async function refreshTaskArtifacts(taskId: string | null, taskHint?: Task | null) {
    if (!taskId) {
      setLogs([]);
      setReport(null);
      setSnapshots(null);
      return;
    }

    const task = taskHint ?? tasks.find((item) => item.id === taskId) ?? null;
    const shouldReadReport = task?.status === "success";
    const shouldReadSnapshots = task?.status !== "pending";

    const [nextLogs, nextReport, nextSnapshots] = await Promise.all([
      api.listTaskLogs(taskId),
      shouldReadReport ? api.getLatestReport(taskId).catch(() => null) : Promise.resolve(null),
      shouldReadSnapshots ? api.getLatestSnapshots(taskId).catch(() => null) : Promise.resolve(null)
    ]);
    setLogs(nextLogs);
    setReport(nextReport);
    setSnapshots(nextSnapshots);
  }

  useEffect(() => {
    refreshTasks()
      .then(({ taskId, task }) => refreshTaskArtifacts(taskId, task))
      .catch((err: Error) => setError(err.message));
  }, []);

  useEffect(() => {
    const timer = window.setInterval(() => {
      if (!selectedTaskId) return;
      refreshTasks(selectedTaskId)
        .then(({ taskId, task }) => refreshTaskArtifacts(taskId, task))
        .catch(() => undefined);
    }, 5000);
    return () => window.clearInterval(timer);
  }, [selectedTaskId]);

  async function handleCreateTask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy("create");
    setError(null);
    setNotice(null);
    try {
      if (selectedPlatforms.length === 0) {
        throw new Error("请至少选择一个平台");
      }

      const createdTasks = await Promise.all(
        selectedPlatforms.map((platform) =>
          api.createTask({
            ...form,
            platform
          })
        )
      );

      const { taskId, task } = await refreshTasks(createdTasks[0]?.id);
      setSelectedTaskId(taskId);
      setViewMode("history");
      setNotice(`已成功创建 ${createdTasks.length} 个任务，并已切换到“历史任务”。`);
      await refreshTaskArtifacts(taskId, task);
    } catch (err) {
      setError(err instanceof Error ? err.message : "创建任务失败");
    } finally {
      setBusy(null);
    }
  }

  async function handleExecute() {
    if (!selectedTaskId) return;
    setBusy("real");
    setError(null);
    try {
      await api.executeReal(selectedTaskId);
      const { taskId, task } = await refreshTasks(selectedTaskId);
      await refreshTaskArtifacts(taskId, task);
    } catch (err) {
      setError(err instanceof Error ? err.message : "任务执行失败");
      const { taskId, task } = await refreshTasks(selectedTaskId);
      await refreshTaskArtifacts(taskId, task);
    } finally {
      setBusy(null);
    }
  }

  async function handleSelectTask(taskId: string) {
    setSelectedTaskId(taskId);
    setError(null);
    setNotice(null);
    try {
      const task = tasks.find((item) => item.id === taskId) ?? null;
      await refreshTaskArtifacts(taskId, task);
    } catch (err) {
      setError(err instanceof Error ? err.message : "读取任务详情失败");
    }
  }

  function togglePlatform(platform: Platform) {
    setSelectedPlatforms((current) =>
      current.includes(platform) ? current.filter((item) => item !== platform) : [...current, platform]
    );
  }

  function renderTaskCards(taskItems: Task[]) {
    if (taskItems.length === 0) {
      return <p className="empty-state">暂无任务。</p>;
    }

    return taskItems.map((task) => (
      <button
        className={`task-item ${task.id === selectedTaskId ? "active" : ""}`}
        key={task.id}
        onClick={() => handleSelectTask(task.id)}
      >
        <div className="task-title-row">
          <strong>{task.keyword}</strong>
          <span className={`status-badge status-${task.status}`}>{task.status}</span>
        </div>
        <div className="task-meta">
          <span>{task.platform}</span>
          <span>{task.current_stage}</span>
          <span>{task.progress}%</span>
        </div>
      </button>
    ));
  }

  function renderTaskOverview() {
    if (!selectedTask) {
      return <p className="empty-state">请先创建或选择一个任务。</p>;
    }

    return (
      <>
        <div className="detail-grid">
          <div className="detail-card">
            <span className="detail-label">任务 ID</span>
            <code>{selectedTask.id}</code>
          </div>
          <div className="detail-card">
            <span className="detail-label">平台</span>
            <strong>{selectedTask.platform}</strong>
          </div>
          <div className="detail-card">
            <span className="detail-label">状态 / 阶段</span>
            <strong>
              {selectedTask.status} / {selectedTask.current_stage}
            </strong>
          </div>
          <div className="detail-card">
            <span className="detail-label">错误分类</span>
            <strong>{selectedTask.error_category ?? "-"}</strong>
          </div>
        </div>
      </>
    );
  }

  function renderLogs() {
    if (logs.length === 0) {
      return <p className="empty-state">暂无日志。</p>;
    }

    return (
      <div className="log-list">
        {logs.map((log) => (
          <div className="log-item" key={log.id}>
            <span className={`log-level log-${log.level.toLowerCase()}`}>{log.level}</span>
            <div>
              <div>{log.message}</div>
              <small>
                {log.stage ?? "unknown"} / {log.category ?? "-"} / {new Date(log.created_at).toLocaleString()}
              </small>
            </div>
          </div>
        ))}
      </div>
    );
  }

  function renderReportPanel() {
    if (!report || !selectedTaskId) {
      return <p className="empty-state">当前任务还没有报告。</p>;
    }

    return (
      <>
        <div className="panel-header compact">
          <h3>最新报告</h3>
          <div className="button-row">
            <a
              className="secondary-button link-button"
              href={api.getLatestReportDownloadUrl(selectedTaskId, "markdown")}
              target="_blank"
              rel="noreferrer"
            >
              下载 Markdown
            </a>
            <a
              className="secondary-button link-button"
              href={api.getLatestReportDownloadUrl(selectedTaskId, "html")}
              target="_blank"
              rel="noreferrer"
            >
              下载 HTML
            </a>
            <span className="version-tag">v{report.version_no}</span>
          </div>
        </div>

        <p className="section-description">{report.summary}</p>
        <div className="detail-grid">
          <div className="detail-card">
            <span className="detail-label">Markdown 路径</span>
            <code>{report.markdown_path ?? "-"}</code>
          </div>
          <div className="detail-card">
            <span className="detail-label">HTML 路径</span>
            <code>{report.html_path ?? "-"}</code>
          </div>
        </div>
        <div className="report-tabs">
          <section className="structured-section">
            <h3>结构化视图</h3>
            {renderStructuredReport(report.markdown)}
          </section>
          <details open>
            <summary>Markdown 原文</summary>
            <article className="report-markdown-rendered">{renderMarkdown(report.markdown)}</article>
          </details>
          <details>
            <summary>HTML 预览</summary>
            <iframe className="report-frame" srcDoc={report.html} title="report preview" />
          </details>
        </div>
      </>
    );
  }

  function renderSnapshotPanel() {
    if (!selectedTaskId || !snapshots || (!snapshots.raw && !snapshots.analysis)) {
      return <p className="empty-state">当前任务还没有可查看的快照。</p>;
    }

    return (
      <div className="snapshot-stack">
        {snapshots.raw ? (
          <section className="structured-section">
            <div className="panel-header compact">
              <h3>Raw 快照</h3>
              <a
                className="secondary-button link-button"
                href={api.getLatestSnapshotDownloadUrl(selectedTaskId, "raw")}
                rel="noreferrer"
                target="_blank"
              >
                下载 Raw
              </a>
            </div>
            <div className="detail-card">
              <span className="detail-label">文件路径</span>
              <code>{snapshots.raw.file_path}</code>
            </div>
            <pre className="snapshot-json">{snapshots.raw.content}</pre>
          </section>
        ) : null}

        {snapshots.analysis ? (
          <section className="structured-section">
            <div className="panel-header compact">
              <h3>Analysis 快照</h3>
              <a
                className="secondary-button link-button"
                href={api.getLatestSnapshotDownloadUrl(selectedTaskId, "analysis")}
                rel="noreferrer"
                target="_blank"
              >
                下载 Analysis
              </a>
            </div>
            <div className="detail-card">
              <span className="detail-label">文件路径</span>
              <code>{snapshots.analysis.file_path}</code>
            </div>
            <pre className="snapshot-json">{snapshots.analysis.content}</pre>
          </section>
        ) : null}
      </div>
    );
  }

  function renderNewTaskView() {
    return (
      <div className="content-stack">
        <section className="panel hero-panel">
          <div className="panel-header">
            <div>
              <span className="eyebrow">Opinion Radar</span>
              <h1>新建任务</h1>
              <p className="section-description">创建新的舆情扫描任务。创建成功后会自动跳转到“历史任务”查看详情与执行。</p>
            </div>
            <button
              className="secondary-button"
              onClick={() => refreshTasks().then(({ taskId, task }) => refreshTaskArtifacts(taskId, task))}
            >
              刷新
            </button>
          </div>

          <form className="task-form" onSubmit={handleCreateTask}>
            <label className="platform-field">
              平台（多选）
              <div className="platform-multi-select">
                {platforms.map((platform) => {
                  const checked = selectedPlatforms.includes(platform);
                  return (
                    <label className={`platform-chip ${checked ? "active" : ""}`} key={platform}>
                      <input
                        checked={checked}
                        onChange={() => togglePlatform(platform)}
                        type="checkbox"
                      />
                      <span>{platform}</span>
                    </label>
                  );
                })}
              </div>
            </label>

            <label>
              关键词
              <input
                value={form.keyword}
                onChange={(event) => setForm((current) => ({ ...current, keyword: event.target.value }))}
              />
            </label>

            <label>
              条数
              <input
                type="number"
                min={1}
                max={50}
                value={form.limit}
                onChange={(event) => setForm((current) => ({ ...current, limit: Number(event.target.value) }))}
              />
            </label>

            <button className="primary-button" disabled={busy === "create"} type="submit">
              {busy === "create" ? "创建中..." : "创建任务"}
            </button>
          </form>

          {error ? <div className="error-banner">{error}</div> : null}
          {notice ? <div className="notice-banner">{notice}</div> : null}
        </section>
      </div>
    );
  }

  function renderHistoryView() {
    return (
      <div className="content-stack">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h1>历史任务</h1>
              <p className="section-description">统一查看任务历史、报告摘要和报告下载入口。</p>
            </div>
            <button
              className="secondary-button"
              onClick={() => refreshTasks().then(({ taskId, task }) => refreshTaskArtifacts(taskId, task))}
            >
              刷新
            </button>
          </div>

          {error ? <div className="error-banner">{error}</div> : null}
          {notice ? <div className="notice-banner">{notice}</div> : null}

          <div className="task-filters">
            <input
              placeholder="按关键词过滤"
              value={taskKeywordFilter}
              onChange={(event) => setTaskKeywordFilter(event.target.value)}
            />
            <select
              value={taskPlatformFilter}
              onChange={(event) => setTaskPlatformFilter(event.target.value as Platform | "all")}
            >
              <option value="all">全部平台</option>
              {platforms.map((platform) => (
                <option key={platform} value={platform}>
                  {platform}
                </option>
              ))}
            </select>
            <select value={taskStatusFilter} onChange={(event) => setTaskStatusFilter(event.target.value as HistoryStatus)}>
              {historyStatuses.map((status) => (
                <option key={status} value={status}>
                  {status === "all" ? "全部状态" : status}
                </option>
              ))}
            </select>
          </div>
        </section>

        <section className="history-grid">
          <section className="panel">
            <div className="panel-header compact">
              <h2>任务列表</h2>
              <span>
                {filteredTasks.length} / {tasks.length}
              </span>
            </div>
            <div className="task-list">
              {filteredTasks.length > 0 ? renderTaskCards(filteredTasks) : <p className="empty-state">没有匹配任务。</p>}
            </div>
          </section>

          <section className="content-stack">
            <section className="panel">
              <div className="panel-header compact">
                <h2>任务详情</h2>
                <div className="button-row">
                  <button
                    className="primary-button"
                    disabled={!selectedTaskId || busy === "real"}
                    onClick={() => handleExecute()}
                  >
                    {busy === "real" ? "执行中..." : "执行任务"}
                  </button>
                </div>
              </div>
              {renderTaskOverview()}
            </section>

            <section className="panel">{renderReportPanel()}</section>

            <section className="panel">
              <div className="panel-header compact">
                <h2>任务快照</h2>
              </div>
              {renderSnapshotPanel()}
            </section>

            <section className="panel">
              <div className="panel-header compact">
                <h2>日志</h2>
              </div>
              {renderLogs()}
            </section>
          </section>
        </section>

        <section className="panel">
          <div className="panel-header compact">
            <h2>报告中心</h2>
            <span>{reports.length} 份</span>
          </div>
          <div className="report-center-list">
            {reports.map((item) => (
              <div className="report-center-item" key={item.report_id}>
                <div className="task-title-row">
                  <strong>{item.task_keyword}</strong>
                  <span className="version-tag">v{item.version_no}</span>
                </div>
                <div className="task-meta">
                  <span>{item.platform}</span>
                  <span>{new Date(item.updated_at).toLocaleString()}</span>
                  <span>{item.report_type}</span>
                </div>
                <p className="section-description">{item.summary ?? "暂无摘要"}</p>
                <div className="button-row">
                  <button className="secondary-button" onClick={() => handleSelectTask(item.task_id)}>
                    定位任务
                  </button>
                  <a
                    className="secondary-button link-button"
                    href={api.getLatestReportDownloadUrl(item.task_id, "markdown")}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Markdown
                  </a>
                  <a
                    className="secondary-button link-button"
                    href={api.getLatestReportDownloadUrl(item.task_id, "html")}
                    target="_blank"
                    rel="noreferrer"
                  >
                    HTML
                  </a>
                </div>
              </div>
            ))}
            {reports.length === 0 ? <p className="empty-state">还没有报告。</p> : null}
          </div>
        </section>
      </div>
    );
  }

  return (
    <main className="app-layout">
      <aside className="sidebar">
        <div className="brand-block">
          <span className="brand-mark">OR</span>
          <div>
            <strong>Radar Console</strong>
            <p>任务工作台</p>
          </div>
        </div>

        <nav className="sidebar-nav">
          <button
            className={`nav-item ${viewMode === "new-task" ? "active" : ""}`}
            onClick={() => setViewMode("new-task")}
          >
            新建任务
          </button>
          <button
            className={`nav-item ${viewMode === "history" ? "active" : ""}`}
            onClick={() => setViewMode("history")}
          >
            历史任务
          </button>
        </nav>
      </aside>

      <section className="content-area">{viewMode === "new-task" ? renderNewTaskView() : renderHistoryView()}</section>
    </main>
  );
}
