import { create } from "zustand";
import type { Platform, ContentType, Industry } from "@/types/common";

interface AppState {
  platform: Platform;
  contentType: ContentType;
  industry: Industry | undefined;
  setPlatform: (p: Platform) => void;
  setContentType: (t: ContentType) => void;
  setIndustry: (i: Industry | undefined) => void;
}

export const useAppStore = create<AppState>((set) => ({
  platform: "douyin",
  contentType: "copywriting",
  industry: undefined,
  setPlatform: (platform) => set({ platform }),
  setContentType: (contentType) => set({ contentType }),
  setIndustry: (industry) => set({ industry }),
}));
