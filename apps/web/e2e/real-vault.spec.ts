import { expect, test } from "@playwright/test";

test("real owner session searches retained evidence and rejects supported knowledge", async ({ page }) => {
  test.skip(process.env.LI_REAL_WEB_GATE !== "1", "Run through the isolated real-vault gate");
  const account = process.env.LI_WEB_GATE_ACCOUNT!;
  const claim = process.env.LI_WEB_GATE_CLAIM!;
  await page.goto("/");
  await page.getByLabel("Owner passphrase").fill(process.env.LI_WEB_GATE_PASSWORD!);
  await page.getByRole("button", { name: "Sign in", exact: true }).click();
  await expect(page.getByLabel("Source account")).toHaveValue(account);
  await page.getByLabel("Words or phrase").fill("watercolor");
  await page.getByLabel("Words or phrase").press("Enter");
  await page.getByRole("button", { name: /Synthetic preference/ }).click();
  await expect(page.getByRole("region", { name: "Original evidence" })).toContainText("I prefer tea.");
  await expect(page.getByRole("region", { name: "Original evidence" })).toContainText("जलरंग");
  await page.getByLabel("Search mode").selectOption("lexical");
  await page.getByLabel("Words or phrase").fill("watercolor");
  await page.getByLabel("Words or phrase").press("Enter");
  await expect(page.getByRole("button", { name: /Synthetic preference/ })).toBeVisible();
  await page.getByRole("button", { name: "Browse knowledge" }).click();
  await expect(page.getByText("preference · Interpretation · tentative")).toBeVisible();
  await page.getByRole("button", { name: "Open supporting evidence" }).click();
  await expect(page.getByRole("region", { name: "Original evidence" })).toContainText("I prefer tea.");
  // A real cookie alone cannot mutate knowledge: the UI must supply its CSRF token.
  const forbidden = await page.request.post(`/api/v1/knowledge/${claim}/reject?account_id=${account}`);
  expect(forbidden.status()).toBe(403);
  await page.getByRole("button", { name: "Reject interpretation" }).click();
  await expect(page.getByText(/No current knowledge records/)).toBeVisible();
  await page.getByRole("button", { name: "Refresh", exact: true }).click();
  await expect(page.getByRole("region", { name: "Original evidence" })).toContainText("I prefer tea.");
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0]);
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(page.getByLabel("Owner passphrase")).toBeVisible();
  expect((await page.request.get(`/api/v1/knowledge?account_id=${account}`)).status()).toBe(401);
});
