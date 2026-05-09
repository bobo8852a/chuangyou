export interface StatsOverview {
  totalAudits: number;
  aGradeAndAbove: number;
  avgScore: number;
  todayAudits: number;
}

export interface PlatformStats {
  platform: string;
  count: number;
  passRate: number;
  avgScore: number;
}

export interface TokenStats {
  date: string;
  tokensIn: number;
  tokensOut: number;
  costEstimate: number;
}
