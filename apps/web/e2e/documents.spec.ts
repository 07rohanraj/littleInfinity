import { expect, test } from "@playwright/test";

test("owner opens retained evidence and exclusion removes it on refresh", async ({ page }) => {
  let authenticated = false;
  let excluded = false;
  let logoutCsrf = "";
  await page.route("**/api/v1/**", async (route) => {
    const req = route.request(), path = new URL(req.url()).pathname;
    let status = 200;
    let body: unknown = {};
    if (path === "/api/v1/session" && req.method() === "POST") { authenticated = true; body = { csrf_token: "synthetic-browser-csrf" }; }
    else if (path === "/api/v1/session" && req.method() === "DELETE") { logoutCsrf = req.headers()["x-li-csrf"]; authenticated = false; body = { status: "logged_out" }; }
    else if (path === "/api/v1/session") { status = authenticated ? 200 : 401; body = { csrf_token: "synthetic-browser-csrf" }; }
    else if (!authenticated) status = 401;
    else if (path === "/api/v1/accounts") body = { items: [{ id: "synthetic-account", provider: "notion", display_name: "Synthetic notes" }] };
    else if (path === "/api/v1/documents/search") body = { mode: "literal", items: [{ id: "synthetic-record", evidence_id: "synthetic-evidence", title: "Watercolor plan", excerpt: "A synthetic retained note", corpus_epoch: 1 }] };
    else if (path === "/api/v1/documents/synthetic-evidence") {
      if (excluded) status = 404;
      else body = { id: "synthetic-record", evidence_id: "synthetic-evidence", title: "Watercolor plan", text: "# My note\n<script>window.leaked=true</script>\nA synthetic original.", selector: "synthetic/page.md", checksum: "a".repeat(64), revision: 1, author_role: "unknown" };
    } else status = 404;
    await route.fulfill({ status, contentType: "application/json", headers: { "Cache-Control": "no-store" }, body: JSON.stringify(body) });
  });
  await page.goto("/");
  await page.getByLabel("Owner passphrase").fill("synthetic passphrase");
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByLabel("Source account")).toHaveValue("synthetic-account");
  await page.getByLabel("Words or phrase").fill("watercolor");
  await page.getByLabel("Words or phrase").press("Enter");
  await page.getByRole("button", { name: /Watercolor plan/ }).click();
  await expect(page.getByRole("region", { name: "Original evidence" })).toContainText("A synthetic original.");
  await expect(page.getByRole("heading", { name: "Original evidence" })).toBeFocused();
  expect(await page.evaluate(() => (window as Window & { leaked?: boolean }).leaked)).toBeUndefined();
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  excluded = true;
  await page.getByRole("button", { name: "Refresh" }).click();
  await expect(page.getByRole("alert")).toContainText("no longer available");
  await expect(page.getByText("A synthetic original.")).toHaveCount(0);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Owner passphrase")).toBeVisible();
  expect(logoutCsrf).toBe("synthetic-browser-csrf");
});

test("mobile library stays within the viewport and session expiry clears source information", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 780 });
  let expired = false;
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    const status = expired ? 401 : 200;
    const body = path === "/api/v1/session" ? { csrf_token: "synthetic-csrf" }
      : path === "/api/v1/accounts" ? { items: [{ id: "synthetic-account", provider: "notion", display_name: "Synthetic notes" }] }
      : { items: [], mode: "literal" };
    await route.fulfill({ status, contentType: "application/json", body: JSON.stringify(body) });
  });
  await page.goto("/");
  await expect(page.getByLabel("Source account")).toHaveValue("synthetic-account");
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
  expired = true;
  await page.getByLabel("Words or phrase").fill("private query");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  await expect(page.getByLabel("Owner passphrase")).toBeVisible();
  await expect(page.getByLabel("Words or phrase")).toHaveCount(0);
  await expect(page.getByText("Synthetic notes", { exact: false })).toHaveCount(0);
});
