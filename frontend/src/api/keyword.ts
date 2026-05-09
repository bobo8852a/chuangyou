import client from "./client";

export async function suggestKeywords(seed: string): Promise<string[]> {
  const response = await client.post<{ keywords: string[] }>("/keyword/suggest", { seed });
  return response.data.keywords;
}
