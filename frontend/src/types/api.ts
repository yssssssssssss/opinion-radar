export type Platform = "xiaohongshu" | "weibo" | "zhihu" | "smzdm";

export interface Task {
  id: string;
  platform: Platform;
  keyword: string;
  status: string;
  current_stage: string;
  progress: number;
  retry_count: number;
  max_retries: number;
  error_category: string | null;
  error_code: string | null;
  error_message: string | null;
  cancel_requested: boolean;
  created_at: string;
  updated_at: string;
}

export interface TaskLog {
  id: number;
  task_id: string;
  stage: string | null;
  level: string;
  category: string | null;
  message: string;
  details_json: string | null;
  created_at: string;
}

export interface SnapshotFile {
  id: string;
  kind: "raw" | "analysis";
  file_path: string;
  content: string;
  created_at: string;
}

export interface TaskSnapshots {
  raw: SnapshotFile | null;
  analysis: SnapshotFile | null;
}

export interface TaskReport {
  report_id: string;
  report_version_id: string;
  version_no: number;
  summary: string | null;
  markdown_path: string | null;
  html_path: string | null;
  markdown: string;
  html: string;
  created_at: string;
}

export interface ReportListItem {
  report_id: string;
  task_id: string;
  task_keyword: string;
  platform: Platform;
  report_type: string;
  version_no: number;
  summary: string | null;
  markdown_path: string | null;
  html_path: string | null;
  created_at: string;
  updated_at: string;
}

export interface TaskCreatePayload {
  platform: Platform;
  keyword: string;
  limit: number;
  time_range: string;
  with_detail: boolean;
  auto_report: boolean;
}
