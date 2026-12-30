import { expect, test, type Page } from "@playwright/test";
import { readFileSync } from "node:fs";
import { join } from "node:path";

// The Workshop Profile's Inventory in the wrench dialog, and Workshop Sessions with the
// Storekeeper (scripts/e2e_server.py): the Inventory starts with four Items, and a message with
// "resistor" makes the Storekeeper propose a new Inventory with 220R resistors added.

const root = process.env.E2E_ROOT!;
const inventoryFile = () => readFileSync(join(root, "engineering-team", "inventory.csv"), "utf8");

const dialog = (page: Page) => page.getByRole("dialog", { name: "Workshop Profile" });
const rows = (page: Page) => dialog(page).locator("tbody tr");

async function openDialog(page: Page) {
  await page.getByRole("button", { name: "Workshop Profile" }).click();
  await expect(dialog(page)).toBeVisible();
}

async function send(page: Page, text: string) {
  await page.getByRole("textbox").fill(text);
  await page.getByRole("textbox").press("Enter");
}

test("the wrench dialog shows the Inventory as a table, searchable across all three columns", async ({ page }) => {
  await page.goto("/");
  await openDialog(page);

  await expect(dialog(page).getByRole("columnheader")).toHaveText(["Name", "Value", "Notes"]);
  await expect(rows(page)).toHaveCount(4);
  await expect(rows(page).first()).toContainText("Ceramic capacitor");
  await expect(rows(page).first()).toContainText("100nF");
  await expect(rows(page).first()).toContainText("~50, 0805, blue drawer 3"); // a quoted comma survives
  await expect(dialog(page)).toContainText("Read-only");
  await expect(dialog(page)).toContainText("Through-hole where possible"); // the preferences, below

  const search = dialog(page).getByRole("searchbox", { name: "Search the Inventory" });
  await search.fill("DRAWER 3"); // notes, any case
  await expect(rows(page)).toHaveCount(2);
  await expect(rows(page).nth(0)).toContainText("Ceramic capacitor");
  await expect(rows(page).nth(1)).toContainText("Resistor");
  await search.fill("100nf"); // value
  await expect(rows(page)).toHaveCount(1);
  await search.fill("lm358"); // name
  await expect(rows(page)).toHaveText([/LM358 \(DIP-8\)/]);
  await search.fill("flux pen");
  await expect(rows(page)).toHaveCount(0);
  await expect(dialog(page)).toContainText("No Items match");
  await search.fill("");
  await expect(rows(page)).toHaveCount(4);
});

test("an inventory.csv that does not parse shows its error in the dialog, not the empty-Inventory hint", async ({ page }) => {
  const error = "row 2 of the Inventory has 4 fields, not 3 (quote a value or notes that contains a comma)";
  await page.route("/api/workshop", (r) => r.fulfill({ json: { markdown: "# Workshop Profile\n", inventory: [], inventory_error: error } }));
  await page.goto("/");
  await openDialog(page);
  await expect(dialog(page)).toContainText(`inventory.csv could not be read: ${error}`);
  await expect(dialog(page)).not.toContainText("The Inventory is empty");
  await expect(dialog(page).getByRole("button", { name: "Talk to the Storekeeper" })).toBeVisible();
});

test("Talk to the Storekeeper opens a Workshop Session, whose Change Set updates the Inventory", async ({ page }) => {
  await page.goto("/");
  await openDialog(page);
  await dialog(page).getByRole("button", { name: "Talk to the Storekeeper" }).click();

  await expect(dialog(page)).toHaveCount(0);
  await expect(page).toHaveURL(/#\/session\/[0-9a-f]+$/);
  await expect(page.locator(".top-bar")).toContainText("Storekeeper");
  await expect(page.locator(".crew-panel")).toHaveCount(0);
  await expect(page.getByRole("textbox")).toHaveAttribute("placeholder", "Message the Storekeeper");

  await send(page, "I have about thirty 220R resistors in drawer 2");
  await expect(page.locator(".msg.assistant", { hasText: "220R resistors" })).toBeVisible();
  await expect(page.getByText("Approve or reject the Change Set above to continue.")).toBeVisible();
  await expect(page.locator(".cs-path")).toHaveText("@engineering-team/inventory.csv");

  await page.reload(); // the Change Set waits across a refresh, still a Workshop Session
  await expect(page.locator(".top-bar")).toContainText("Storekeeper");
  await expect(page.locator(".crew-panel")).toHaveCount(0);
  await page.getByRole("button", { name: "Approve" }).click();
  await expect(page.getByText("Applied to the Workshop Profile")).toBeVisible();
  await expect(page.getByText("Uncommitted in git")).toHaveCount(0);
  expect(inventoryFile()).toContain("Resistor,220R");

  // The table shows the new Item; the Session stays open behind the dialog.
  await openDialog(page);
  await dialog(page).getByRole("searchbox", { name: "Search the Inventory" }).fill("220R");
  await expect(rows(page)).toHaveCount(1);
  await page.keyboard.press("Escape");
  await expect(page.locator(".msg.user", { hasText: "220R" })).toBeVisible();
});

test("the home page starts Workshop Sessions and lists past ones to resume or delete", async ({ page }) => {
  await page.goto("/");
  await page.locator(".project-card.workshop-session").click();
  await expect(page).toHaveURL(/#\/session\/[0-9a-f]+$/);
  const id = page.url().split("/").pop()!;
  await send(page, "What op-amps do I have?");
  await expect(page.locator(".msg.assistant", { hasText: "LM358" })).toBeVisible();

  await page.goBack(); // a Workshop Session is kept, unlike a Draft
  const group = page.getByRole("region", { name: "Workshop" });
  const entry = group.getByRole("listitem").filter({ hasText: "What op-amps do I have?" });
  await expect(entry).toHaveCount(1);
  expect((await page.request.get(`/api/sessions/${id}`)).status()).toBe(200);

  await entry.getByRole("button", { name: /What op-amps/ }).click(); // resume it
  await expect(page).toHaveURL(new RegExp(`#/session/${id}$`));
  await expect(page.locator(".msg.user", { hasText: "What op-amps do I have?" })).toBeVisible();
  await expect(page.locator(".crew-panel")).toHaveCount(0);

  await page.goBack();
  page.once("dialog", (d) => d.accept());
  await entry.getByRole("button", { name: "Delete" }).click();
  await expect(entry).toHaveCount(0);
  expect((await page.request.get(`/api/sessions/${id}`)).status()).toBe(404);
});

test("the Storekeeper's Question card ends its reply, and the answer resumes it", async ({ page }) => {
  await page.goto("/");
  await page.locator(".project-card.workshop-session").click();
  await send(page, "A SOT-23 part, the top is unreadable");
  const card = page.locator(".questions");
  await expect(card).toContainText("What is printed on the underside?");
  await expect(card).toContainText("Asked by Storekeeper");
  await expect(page.locator(".msg.assistant", { hasText: "underside marking" })).toBeVisible();
  await expect(page.locator(".msg.assistant strong").first()).toHaveText("Storekeeper");

  await send(page, "1. J3Y");
  await expect(page.locator(".msg.assistant", { hasText: "S8050" })).toBeVisible();
  await expect(page.locator(".questions.answered")).toHaveCount(1);
});

test("a Workshop Session shows no CAD or KiCad banner, as the Storekeeper has no such tools", async ({ page }) => {
  await page.goto("/");
  await page.locator(".project-card.workshop-session").click();
  await expect(page.getByRole("textbox")).toBeEnabled();
  await expect(page.getByText("FreeCAD not connected")).toHaveCount(0);
  await expect(page.getByText("KiCad not available")).toHaveCount(0);
});
