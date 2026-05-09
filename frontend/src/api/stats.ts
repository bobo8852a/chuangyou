import client from "./client";
import type { StatsOverview } from "@/types/stats";

export async function fetchStatsOverview(): Promise<StatsOverview> {
  const response = await client.get<StatsOverview>("/stats/overview");
  return response.data;
}
