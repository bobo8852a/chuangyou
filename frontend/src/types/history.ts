export interface HistoryItem {
  id: number;
  platform: string;
  contentType: string;
  industry: string | null;
  scoreTotal: number | null;
  grade: string | null;
  keywords: string[];
  createdAt: string;
}

export interface HistoryQuery {
  platform?: string;
  grade?: string;
  startDate?: string;
  endDate?: string;
  page?: number;
  pageSize?: number;
}

export type ExportFormat = "csv" | "json" | "markdown";
