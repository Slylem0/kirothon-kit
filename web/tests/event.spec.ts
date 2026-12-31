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

const healthy = async (page: Page) => {
  expect((await new AxeBuilder({ page }).analyze()).violations).toEqual([]);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
};

for (const colorScheme of ["light", "dark"] as const) {
  for (const path of ["/", "/register/", "/submit/", "/staff/", "/es/", "/es/register/"]) {
    test(`${path} is accessible and fits the screen in ${colorScheme}`, async ({ page }) => {
      await page.emulateMedia({ colorScheme, reducedMotion: "reduce" });
      await page.goto(path);
      await healthy(page);
    });
  }
}

test("the button changes the theme and the browser remembers it", async ({ page }) => {
  await page.emulateMedia({ colorScheme: "light" });
  await page.goto("/");
  const ground = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  const light = await ground();
  await page.getByRole("button", { name: "Dark mode" }).click();
  await expect.poll(ground).not.toBe(light);
  await page.goto("/register/");
  await expect(page.getByRole("button", { name: "Dark mode" })).toHaveAttribute("aria-pressed", "true");
  expect(await ground()).not.toBe(light);
});

test("the mascot follows the schedule", async ({ page }) => {
  await page.clock.setFixedTime(new Date("2027-05-15T12:00:00-05:00"));
  await page.goto("/");
  await expect(page.locator(".lit")).toContainText("Submissions close");
  await expect(page.locator(".moments img")).toHaveCount(1);
  await expect(page.locator(".lit .stop img")).toBeVisible();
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
  await page.emulateMedia({ reducedMotion: "reduce" });
  await enter(page, "Jury");
  await expect(page.getByRole("button", { name: "Teams" })).toHaveCount(0);
  await page.locator(".finalists button").first().click();
  const dialog = page.getByRole("dialog"), total = dialog.locator("output strong");
  await expect(dialog.locator(".headline")).toBeVisible();
  await healthy(page);
  await expect(total).toHaveText("0");
  await dialog.getByRole("button", { name: "Save scores" }).click();
  await expect(dialog.getByRole("alert")).toContainText("every criterion");

  const groups = dialog.getByRole("radiogroup");
  await groups.first().getByRole("radio", { name: /^5/ }).check({ force: true });
  await expect(total).toHaveText("25"); // The first criterion is worth 25 points.
  await page.keyboard.press("ArrowDown");
  await expect(total).toHaveText("20");
  await page.keyboard.press("5");

  // Closing by accident keeps the scores.
  await dialog.getByRole("button", { name: "Close" }).click();
  await page.locator(".finalists button").first().click();
  await expect(total).toHaveText("25");

  for (let n = 1; n < await groups.count(); n++) await groups.nth(n).getByRole("radio", { name: /^5/ }).check({ force: true });
  await expect(total).toHaveText("100");
  await dialog.getByRole("button", { name: "Save scores" }).click();
  await expect(dialog.locator(".thanks")).toContainText("100");
  await healthy(page);
  await dialog.getByRole("button", { name: /^Next/ }).click();
  await expect(total).toHaveText("0");
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(page.locator(".finalists .tag.done")).toHaveCount(1);

  await page.getByRole("button", { name: "Sign out" }).click();
  await page.getByRole("button", { name: "Enter as Admin" }).click();
  for (const colorScheme of ["dark", "light"] as const) {
    await page.emulateMedia({ colorScheme });
    for (const tab of ["Overview", "Teams", "Ranking", "Judging", "Manage"]) {
      await page.getByRole("button", { name: tab, exact: true }).click();
      await healthy(page);
    }
  }
  await page.getByRole("button", { name: /^Publish/ }).click();
  await expect(page.getByRole("status")).toHaveText("Results published");
  const file = page.waitForEvent("download");
  await page.getByRole("button", { name: "Download CSV" }).click();
  expect((await file).suggestedFilename()).toBe("teams.csv");
  await page.goto("/");
  await expect(page.locator("#results li")).toHaveCount(3);
});

test("the overview leads to what needs attention and explains the chart", async ({ page }) => {
  await enter(page, "Staff");
  await expect(page.locator(".funnel li").first()).toContainText("Registered");
  const chart = page.getByRole("slider");
  const last = await chart.getAttribute("aria-valuetext");
  await chart.press("Home");
  expect(await chart.getAttribute("aria-valuetext")).not.toBe(last);
  await page.getByRole("button", { name: /manipulate the review/ }).click();
  await expect(page.getByRole("button", { name: /^Alerts/ })).toHaveAttribute("aria-pressed", "true");
  await expect(page.locator("tbody .tag.failed")).not.toHaveCount(0);
});

test("the panel refreshes by itself", async ({ page }) => {
  await page.clock.install();
  await enter(page, "Staff");
  await expect(page.locator(".funnel")).toBeVisible();
  await page.route("**/api/staff/dashboard", async (route) => {
    const board = await (await route.fetch()).json();
    await route.fulfill({ json: { ...board, teams: {}, ranking: [], finalists: [], final: [], scores: [] } });
  });
  await page.clock.runFor(31_000);
  await expect(page.locator(".funnel strong").first()).toHaveText("0");
  await page.unroute("**/api/staff/dashboard");
});

test("staff can look but not change", async ({ page }) => {
  await enter(page, "Staff");
  await expect(page.getByRole("button", { name: "Manage" })).toHaveCount(0);
  await page.getByRole("button", { name: "Teams" }).click();
  await expect(page.locator("tbody tr").first()).toBeVisible();
  await page.getByLabel("Search teams").fill("ありが");
  await expect(page.locator("tbody tr")).toHaveCount(1);
});

test("the mascot runs to the panel, except for people who prefer less motion", async ({ page }) => {
  await enter(page, "Admin");
  await expect(page.locator(".run .runner img")).toBeVisible();
  await expect(page.locator(".run")).toHaveCount(0);
  await expect(page.locator(".funnel")).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.getByRole("button", { name: "Enter as Admin" }).click();
  await expect(page.locator(".funnel")).toBeVisible();
  await expect(page.locator(".run")).toHaveCount(0);
});

test.describe("with a real account", () => {
  // The demo's security policy does not allow Cognito, which is a stand-in here.
  test.use({ bypassCSP: true });
  const GOOD = "Chosen12345678";
  type Call = { action: string; body: Record<string, any> };

  const cognito = async (page: Page, answer: (call: Call) => object | string) => {
    const calls: Call[] = [];
    await page.route("**/config.json", (route) => route.fulfill({ json: { region: "us-east-1", client_id: "test" } }));
    await page.route("https://cognito-idp.us-east-1.amazonaws.com/", async (route) => {
      const call = { action: route.request().headers()["x-amz-target"]!.split(".")[1]!, body: route.request().postDataJSON() };
      calls.push(call);
      const result = answer(call), headers = { "access-control-allow-origin": "*" };
      await route.fulfill(typeof result === "string" ? { status: 400, headers, json: { __type: result } } : { headers, json: result });
    });
    return calls;
  };
  const signedIn = { AuthenticationResult: { IdToken: "demo-admin" } };

  test("the button of the invitation leads to choosing a password", async ({ page }) => {
    const calls = await cognito(page, ({ action }) => action === "InitiateAuth" ? { ChallengeName: "NEW_PASSWORD_REQUIRED", Session: "s" } : signedIn);
    await page.goto("/staff/#invite=Temporary234&email=judge+one@example.com");
    await expect(page.getByRole("heading", { name: "Choose your password" })).toBeVisible();
    expect(page.url()).not.toContain("Temporary234");
    expect(calls[0]!.body.AuthParameters).toEqual({ USERNAME: "judge+one@example.com", PASSWORD: "Temporary234" });
    await healthy(page);

    await page.locator("#choose").getByLabel("Password", { exact: true }).fill("short");
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.locator("#choose").getByRole("alert")).not.toBeEmpty();
    expect(calls).toHaveLength(1);
    await page.locator("#choose").getByLabel("Password", { exact: true }).fill(GOOD);
    await expect(page.locator(".rules .ok")).toHaveCount(4);
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.locator(".funnel")).toBeVisible();
    expect(calls.at(-1)!.body.ChallengeResponses).toEqual({ USERNAME: "judge+one@example.com", NEW_PASSWORD: GOOD });
  });

  test("an invitation that was already used explains what to do", async ({ page }) => {
    await cognito(page, () => "NotAuthorizedException");
    await page.goto("/staff/#invite=Temporary234&email=judge@example.com");
    await expect(page.locator("#sign-in .note")).toContainText("already used");
    await expect(page.locator("#sign-in").getByLabel("Email")).toHaveValue("judge@example.com");
  });

  test("a forgotten password is replaced with a code", async ({ page }) => {
    const calls = await cognito(page, ({ action, body }) => action === "ConfirmForgotPassword" && body.ConfirmationCode !== "123456"
      ? "CodeMismatchException" : action === "InitiateAuth" ? signedIn : {});
    await page.goto("/staff/");
    await healthy(page);
    await page.locator("#sign-in").getByLabel("Email").fill("Judge@example.com");
    await page.getByRole("button", { name: "I forgot my password" }).click();
    await page.getByRole("button", { name: "Send" }).click();
    await page.getByLabel("Code").fill("000000");
    await page.locator("#choose").getByLabel("Password", { exact: true }).fill(GOOD);
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.locator("#choose").getByRole("alert")).toContainText("code");
    await page.getByLabel("Code").fill("123456");
    await page.getByRole("button", { name: "Save" }).click();
    await expect(page.locator(".funnel")).toBeVisible();
    expect(calls.map((call) => call.action)).toEqual(["ForgotPassword", "ConfirmForgotPassword", "ConfirmForgotPassword", "InitiateAuth"]);
    expect(calls[0]!.body.Username).toBe("judge@example.com");
  });
});
