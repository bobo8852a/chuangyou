import client from "./client";
import type {
  AuditRequest,
  AuditResponse,
  AuditListResponse,
  AuditRecord,
  RewriteRequest,
  RewriteResponse,
  KeywordSuggestRequest,
  KeywordSuggestResponse,
  StatsOverview,
} from "@/types/audit";

export async function submitAudit(data: AuditRequest): Promise<AuditResponse> {
  const response = await client.post<AuditResponse>("/audit", data);
  return response.data;
}

export async function getAudit(id: string): Promise<AuditRecord> {
  const response = await client.get<AuditRecord>(`/audit/${id}`);
  return response.data;
}

export async function listAudits(params: {
  platform?: string;
  content_type?: string;
  industry?: string;
  grade?: string;
  passed?: boolean;
  page?: number;
  page_size?: number;
}): Promise<AuditListResponse> {
  const response = await client.get<AuditListResponse>("/audits", { params });
  return response.data;
}

export async function deleteAudit(id: string): Promise<void> {
  await client.delete(`/audit/${id}`);
}

export async function rewriteContent(data: RewriteRequest): Promise<RewriteResponse> {
  const response = await client.post<RewriteResponse>("/rewrite", data);
  return response.data;
}

export async function suggestKeywords(data: KeywordSuggestRequest): Promise<KeywordSuggestResponse> {
  const response = await client.post<KeywordSuggestResponse>("/keywords/suggest", data);
  return response.data;
}

export async function getStats(): Promise<StatsOverview> {
  const response = await client.get<StatsOverview>("/stats");
  return response.data;
}

export async function exportAudits(ids: string[], format: string = "json"): Promise<unknown> {
  const response = await client.post("/export", { ids, format });
  return response.data;
}
