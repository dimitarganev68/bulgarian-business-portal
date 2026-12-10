// @vitest-environment node
import { describe, expect, it } from "vitest";

function config() {
  const url = process.env["VITE_SUPABASE_URL"];
  const publicKey = process.env["VITE_SUPABASE_PUBLISHABLE_KEY"];
  const serviceKey = process.env["SUPABASE_SERVICE_ROLE_KEY"];
  if (!url || !publicKey || !serviceKey) throw new Error("Supabase test configuration is required");
  return { url, publicKey, serviceKey };
}

describe("Administrator account security", () => {
  it("stores the requested account's administrator role", async () => {
    const { url, serviceKey } = config();
    const headers: Record<string, string> = { apikey: serviceKey };
    if (!serviceKey.startsWith("sb_")) headers["Authorization"] = `Bearer ${serviceKey}`;
    const response = await fetch(`${url}/rest/v1/user_roles?user_id=eq.a61592f9-6e2c-4f6b-a124-f115116ac9ae&select=role`, { headers });
    expect(response.status).toBe(200);
    expect(await response.json()).toContainEqual({ role: "admin" });
  });

  it("does not allow unsigned users to assign administrator privileges", async () => {
    const { url, publicKey } = config();
    const response = await fetch(`${url}/rest/v1/user_roles`, {
      method: "POST",
      headers: { apikey: publicKey, "Content-Type": "application/json" },
      body: JSON.stringify({ user_id: "00000000-0000-0000-0000-000000000000", role: "admin" }),
    });
    expect([401, 403]).toContain(response.status);
    const error: { code: string } = await response.json();
    expect(error.code).toBe("42501");
  });
});