import client from "./client";
import type { HistoryItem, HistoryQuery } from "@/types/history";

export async function fetchHistory(query: HistoryQuery): Promise<{ items: HistoryItem[]; total: number }> {
  const response = await client.get("/history", { params: query });
  return response.data;
}
