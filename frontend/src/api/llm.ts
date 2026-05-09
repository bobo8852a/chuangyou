import api from "./client";

export interface LLMConfigRequest {
  provider?: string;
  model?: string;
  api_key?: string;
  base_url?: string;
  max_tokens?: number;
}

export interface LLMConfigResponse {
  provider: string;
  model: string;
  base_url: string;
  has_api_key: boolean;
  max_tokens: number;
}

export interface LLMTestRequest {
  api_key?: string;
  test_prompt?: string;
}

export interface LLMTestResponse {
  success: boolean;
  message: string;
  model: string;
  response_preview: string;
  tokens_used: number;
}

export async function getLLMConfig(): Promise<LLMConfigResponse> {
  const res = await api.get<LLMConfigResponse>("/llm/config");
  return res.data;
}

export async function updateLLMConfig(data: LLMConfigRequest): Promise<LLMConfigResponse> {
  const res = await api.post<LLMConfigResponse>("/llm/config", data);
  return res.data;
}

export async function testLLMConnection(data: LLMTestRequest): Promise<LLMTestResponse> {
  const res = await api.post<LLMTestResponse>("/llm/test", data);
  return res.data;
}
