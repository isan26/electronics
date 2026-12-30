import { expect, test, type Page } from "@playwright/test";

// The Session page's layout as the conversation grows: it follows new messages, and the Crew
// panel stays in full view below the top bar. The "notes" Project (scripts/e2e_server.py):
// a message with "long" gets a reply long enough to scroll the page.

async function send(page: Page, text: string) {
  await page.getByRole("textbox").fill(text);
  await page.getByRole("textbox").press("Enter");
  await expect(page.getByRole("button", { name: "Send" })).toBeVisible(); // the reply is in
}

const bottomGap = (page: Page) =>
  page.evaluate(() => document.documentElement.scrollHeight - (window.scrollY + window.innerHeight));

test.beforeEach(async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 720 });
  await page.goto("/");
  await page.locator(".project-card", { hasText: "notes" }).click();
  await expect(page.getByRole("textbox")).toBeEnabled();
});

test("the page follows new messages down, and sending from higher up returns to the bottom", async ({ page }) => {
  await send(page, "A long answer, please");
  await send(page, "Another long one");
  await expect.poll(() => bottomGap(page)).toBeLessThan(2);
  await expect(page.locator(".msg.assistant").last()).toBeInViewport();

  // Scrolled up to read, then sending: the page goes to the bottom, to the new message.
  await page.mouse.wheel(0, -1500);
  await expect.poll(() => bottomGap(page)).toBeGreaterThan(1000);
  await send(page, "long, a third time");
  await expect.poll(() => bottomGap(page)).toBeLessThan(2);
});

test("reopening a long Session shows its latest message", async ({ page }) => {
  await send(page, "long, once more");
  await page.reload();
  await expect(page.locator(".msg.assistant").last()).toBeVisible();
  await expect.poll(() => bottomGap(page)).toBeLessThan(2);
});

test("the Crew panel stays in full view below the top bar when the page scrolls", async ({ page }) => {
  await send(page, "long, for the Crew panel");
  for (const y of [0, 400, 100000]) {
    await page.evaluate((top) => window.scrollTo(0, top), y);
    await page.waitForTimeout(100);
    const [bar, panel] = await Promise.all([
      page.locator(".top-bar").boundingBox(), page.locator(".crew-panel").boundingBox()]);
    expect(panel!.y, `scrolled to ${y}`).toBeGreaterThanOrEqual(bar!.y + bar!.height);
    expect(panel!.y + panel!.height, `scrolled to ${y}`).toBeLessThanOrEqual(720);
  }
  await expect(page.locator(".crew-panel h2")).toBeInViewport({ ratio: 1 });
});
