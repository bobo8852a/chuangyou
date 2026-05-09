import { create } from "zustand";
import type { AuditResponse } from "@/types/audit";

interface AuditState {
  loading: boolean;
  result: AuditResponse | null;
  error: string | null;
  setLoading: (v: boolean) => void;
  setResult: (r: AuditResponse) => void;
  setError: (e: string | null) => void;
}

export const useAuditStore = create<AuditState>((set) => ({
  loading: false,
  result: null,
  error: null,
  setLoading: (loading) => set({ loading }),
  setResult: (result) => set({ result, error: null }),
  setError: (error) => set({ error }),
}));
