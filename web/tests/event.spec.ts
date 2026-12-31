import AxeBuilder from "@axe-core/playwright";
import { expect, test, type Page } from "@playwright/test";

// Any error in the console fails the test. That includes what the security policy blocks.
test.beforeEach(({ page }) => {
  page.on("pageerror", (error) => { throw error; });
  page.on("console", (message) => { if (message.type() === "error" && !/status of 4\d\d/.test(message.text())) throw new Error(message.text()); });
});

const enter = async (page: Page, role: string) => {
  await page.goto("/staff/");
  await page.getByRole("button", { name: `Enter as ${role}` }).click();
};

for (const path of ["/", "/register/", "/submit/", "/staff/", "/es/", "/es/register/"]) {
  test(`${path} is accessible and fits the screen`, async ({ page }) => {
    await page.goto(path);
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
  });
}

test("the light follows the schedule", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2027-05-15T12:00:00-05:00"));
  await page.goto("/");
  await expect(page.locator(".lit")).toContainText("Submissions close");
  await expect(page.locator(".past")).toHaveCount(3);
  await expect(page.locator(".button.light")).toHaveText("Submit project");
  await page.clock.setFixedTime(new Date("2028-01-01T00:00:00Z"));
  await page.reload();
  await expect(page.locator(".lit")).toContainText("Now");
});

test("a team registers and then submits", async ({ page }, info) => {
  const team = `<b>Équipe</b> ${info.project.name} ${info.retry}`;
  await page.goto("/register/");
  await page.getByLabel("Team name").fill(team);
  await page.getByRole("button", { name: "Add a member" }).click();
  for (const n of [0, 1]) {
    await page.getByLabel("Full name").nth(n).fill(`Person ${n}`);
    await page.getByLabel("Email").nth(n).fill(`e2e-${info.project.name}-${n}@example.com`);
  }
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Register team" }).click();
  await expect(page.getByRole("heading", { name: `${team} is registered` })).toBeVisible();
  const code = await page.locator("output").textContent();
  expect(code).toMatch(/^[A-Z2-9]{4}-[A-Z2-9]{4}$/);

  await page.getByRole("link", { name: "Go to submit" }).click();
  await page.getByLabel("Team name").fill(team);
  await page.getByLabel("Team code").fill("AAAA-AAAA");
  await page.getByLabel("Public GitHub repo").fill("https://gitlab.com/a/b");
  await page.getByRole("button", { name: "Submit project" }).click();
  await expect(page.getByRole("alert")).toContainText("code is wrong");
  await page.getByLabel("Team code").fill(code!);
  await page.getByRole("button", { name: "Submit project" }).click();
  await expect(page.getByRole("alert")).toContainText("https://github.com/owner/repo");
});

test("the jury scores, the admin publishes and everyone sees it", async ({ page }) => {
  await enter(page, "Jury");
  await expect(page.getByRole("button", { name: "Teams" })).toHaveCount(0);
  await page.locator(".finalists button").first().click();
  const dialog = page.getByRole("dialog");
  await expect(dialog.locator(".headline")).toBeVisible();
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  const rows = dialog.locator(".scale");
  await dialog.getByRole("button", { name: "Save scores" }).click();
  await expect(dialog.getByRole("alert")).toContainText("every criterion");
  for (let n = 0; n < await rows.count(); n++) await rows.nth(n).getByRole("radio", { name: "5" }).check({ force: true });
  await dialog.getByRole("button", { name: "Save scores" }).click();
  await expect(dialog).toHaveCount(0);
  await expect(page.locator(".finalists .tag.done")).not.toHaveCount(0);

  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("button", { name: "Enter as Admin" }).click();
  for (const tab of ["Teams", "Ranking", "Judging", "Manage"]) {
    await page.getByRole("button", { name: tab, exact: true }).click();
    expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
    expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
  }
  await page.getByRole("button", { name: /^Publish/ }).click();
  await expect(page.getByRole("status")).toHaveText("Results published");
  const file = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download CSV" }).click();
  expect((await file).suggestedFilename()).toBe("teams.csv");
  await page.goto("/");
  await expect(page.locator("#results li")).toHaveCount(3);
});

test("staff can look but not change", async ({ page }) => {
  await enter(page, "Staff");
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await expect(page.getByRole("button", { name: "Manage" })).toHaveCount(0);
  await page.getByLabel("Search teams").fill("ありが");
  await expect(page.locator("tbody tr")).toHaveCount(1);
});
