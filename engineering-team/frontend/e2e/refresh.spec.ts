import { expect, test, type Page } from "@playwright/test";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

// A refresh never loses the work done: the reply that was running, its Change Set, what was
// applied, and a Draft before its scaffold is approved. The Crew is scripted (scripts/e2e_server.py):
// a "blink" message goes to Firmware, which takes 4 s to propose firmware/blink.ino.

const root = process.env.E2E_ROOT!;
const BLINK = "Make the LED blink faster";
const BLINK_REPLY = /Firmware wrote firmware\/blink\.ino/;

async function openProject(page: Page, name: string) {
  await page.goto("/");
  await page.locator(".project-card", { hasText: name }).click();
  await expect(page).toHaveURL(/#\/session\/[0-9a-f]+$/);
  await expect(page.getByRole("textbox")).toBeEnabled();
}

async function send(page: Page, text: string) {
  await page.getByRole("textbox").fill(text);
  await page.getByRole("textbox").press("Enter");
  await expect(page.getByRole("button", { name: "Stop" })).toBeVisible();
}

const firmware = (page: Page) =>
  page.locator(".crew-panel .member").filter({ has: page.locator("header strong", { hasText: /^Firmware$/ }) });
const changeSet = (page: Page) => page.getByRole("button", { name: "Approve" });

test("(a) a refresh mid-reply keeps the message, the running Assignment and then the reply", async ({ page }) => {
  await openProject(page, "blink-a");
  await send(page, BLINK);
  await expect(firmware(page)).toHaveAttribute("data-state", "working");

  await page.reload();

  // The same Session reopens: the message, Firmware still working, and Stop.
  await expect(page.locator(".msg.user", { hasText: BLINK })).toBeVisible();
  await expect(firmware(page)).toHaveAttribute("data-state", "working");
  await expect(page.locator(".crew-panel")).toContainText("Make the LED blink every 250 ms.");
  await expect(page.getByRole("button", { name: "Stop" })).toBeVisible();

  // Once the reply is saved it shows, with its Change Set.
  await expect(page.locator(".msg.assistant", { hasText: BLINK_REPLY })).toBeVisible();
  await expect(changeSet(page)).toBeVisible();
  await expect(page.getByRole("button", { name: "Stop" })).toHaveCount(0);
  await expect(page.getByText("Approve or reject the Change Set above to continue.")).toBeVisible();
});

test("(b) a refresh keeps the Change Set waiting for approval, and it can still be approved", async ({ page }) => {
  await openProject(page, "blink-b");
  await send(page, BLINK);
  await expect(changeSet(page)).toBeVisible();

  await page.reload();

  await expect(page.locator(".msg.user", { hasText: BLINK })).toBeVisible();
  await expect(page.locator(".msg.assistant", { hasText: BLINK_REPLY })).toBeVisible();
  await expect(page.getByText("firmware/blink.ino").first()).toBeVisible();
  await changeSet(page).click();
  await expect(page.getByText("Applied to the Project")).toBeVisible();
  expect(readFileSync(join(root, "blink-b", "firmware", "blink.ino"), "utf8")).toContain("delay(250)");
});

test("(c) a refresh after approving keeps the conversation, the applied files and the History", async ({ page }) => {
  await openProject(page, "blink-c");
  await send(page, BLINK);
  await changeSet(page).click();
  await expect(page.getByText("Applied to the Project")).toBeVisible();

  await page.reload();

  await expect(page.locator(".msg.user", { hasText: BLINK })).toBeVisible();
  await expect(page.locator(".msg.assistant", { hasText: BLINK_REPLY })).toBeVisible();
  await expect(changeSet(page)).toHaveCount(0); // nothing waits for approval any more
  await expect(page.getByRole("textbox")).toBeEnabled();
  expect(readFileSync(join(root, "blink-c", "firmware", "blink.ino"), "utf8")).toContain("delay(250)");
  const history = join(root, "blink-c", ".crew", "history");
  const saved = readdirSync(history).map((f) => readFileSync(join(history, f), "utf8")).join("\n");
  expect(saved).toContain(BLINK);
  expect(saved).toMatch(BLINK_REPLY);
});

test("(d) a refresh keeps a Draft, mid-reply and with its scaffold waiting; approving creates the Project", async ({ page }) => {
  const LAMP = "A USB-C desk lamp with a dimmer";
  await page.goto("/");
  await page.locator(".project-card.new-project").click();
  await expect(page).toHaveURL(/#\/session\/[0-9a-f]+$/);
  const draft = page.url();
  await send(page, LAMP);

  await page.reload(); // mid-reply

  expect(page.url()).toBe(draft);
  await expect(page.locator(".msg.user", { hasText: LAMP })).toBeVisible();
  await expect(page.getByRole("button", { name: "Stop" })).toBeVisible();
  await expect(changeSet(page)).toBeVisible(); // the scaffold, once the reply is saved

  await page.reload(); // with the scaffold waiting

  await expect(page.locator(".msg.user", { hasText: LAMP })).toBeVisible();
  await expect(page.locator(".msg.assistant", { hasText: "desk-lamp" })).toBeVisible();
  await changeSet(page).click();
  await expect(page.getByText("Applied to the Project")).toBeVisible();
  expect(existsSync(join(root, "desk-lamp", "README.md"))).toBe(true);

  await page.reload(); // now a Session of the new Project

  expect(page.url()).toBe(draft);
  await expect(page.locator(".top-bar")).toContainText("Desk Lamp");
  await expect(page.locator(".msg.user", { hasText: LAMP })).toBeVisible();
});

test("going back to the picker still ends a Draft", async ({ page }) => {
  await page.goto("/");
  await page.locator(".project-card.new-project").click();
  await expect(page).toHaveURL(/#\/session\/[0-9a-f]+$/);
  const id = page.url().split("/").pop()!;
  await page.goBack();
  await expect(page.locator(".project-card.new-project")).toBeVisible();
  await expect.poll(async () => (await page.request.get(`/api/sessions/${id}`)).status()).toBe(404);
});
