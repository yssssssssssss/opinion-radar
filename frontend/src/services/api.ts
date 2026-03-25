import type { ReportListItem, Task, TaskCreatePayload, TaskLog, TaskReport, TaskSnapshots } from "../types/api";

const API_BASE = `${import.meta.env.VITE_API_BASE_URL ?? ""}/api`;

function buildApiPath(path: string): string {
  return `${API_BASE}${path}`;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(buildApiPath(path), {
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    ...init
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }

  return (await response.json()) as T;
}

export const api = {
  listTasks() {
    return request<Task[]>("/tasks");
  },
  listReports() {
    return request<ReportListItem[]>("/reports");
  },
  createTask(payload: TaskCreatePayload) {
    return request<Task>("/tasks", {
      method: "POST",
      body: JSON.stringify(payload)
    });
  },
  getTask(taskId: string) {
    return request<Task>(`/tasks/${taskId}`);
  },
  listTaskLogs(taskId: string) {
    return request<TaskLog[]>(`/tasks/${taskId}/logs`);
  },
  getLatestSnapshots(taskId: string) {
    return request<TaskSnapshots>(`/tasks/${taskId}/snapshots/latest`);
  },
  executeFake(taskId: string) {
    return request<Task>(`/tasks/${taskId}/execute-fake`, { method: "POST" });
  },
  executeReal(taskId: string) {
    return request<Task>(`/tasks/${taskId}/execute-real`, { method: "POST" });
  },
  getLatestReport(taskId: string) {
    return request<TaskReport>(`/tasks/${taskId}/report/latest`);
  },
  getLatestReportDownloadUrl(taskId: string, format: "markdown" | "html") {
    return buildApiPath(`/tasks/${taskId}/report/latest/download?format=${format}`);
  },
  getLatestSnapshotDownloadUrl(taskId: string, kind: "raw" | "analysis") {
    return buildApiPath(`/tasks/${taskId}/snapshots/${kind}/latest/download`);
  }
};
