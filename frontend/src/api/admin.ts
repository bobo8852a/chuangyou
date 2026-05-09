import client from "./client";

export async function generateApiKey(name: string): Promise<{ key: string }> {
  const response = await client.post("/admin/keys", { name });
  return response.data;
}

export async function reloadRules(): Promise<void> {
  await client.get("/admin/rules/reload");
}
