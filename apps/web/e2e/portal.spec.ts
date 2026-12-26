import { expect, test } from "@playwright/test";
import { execFileSync } from "node:child_process";
import path from "node:path";

test("PF-01/03: mosaic, external links, pagination, search and filters", async ({ page }) => {
  await page.goto("/");
  const cards = page.getByTestId("article-card");
  await expect(cards).toHaveCount(24);
  await expect(cards.first()).toHaveAttribute("target", "_blank");
  await expect(cards.first()).toHaveAttribute("rel", "noopener noreferrer");
  await expect(cards.first()).toHaveAttribute("href", /https:\/\/example\.com\/test-/);
  await page.getByRole("button", { name: "Carregar mais" }).click();
  await expect(cards).toHaveCount(28);
  await page.getByRole("button", { name: "Fonte de Teste EN" }).click();
  await expect(cards).toHaveCount(14);
  await page.getByRole("textbox", { name: "Buscar notícias" }).fill("manchete de teste 20");
  await expect(cards).toHaveCount(1);
  await page.getByRole("textbox", { name: "Buscar notícias" }).fill("sem correspondência");
  await expect(page.getByRole("heading", { name: "Nenhuma notícia encontrada" })).toBeVisible();
  await page.getByRole("button", { name: "Limpar filtros" }).first().click();
  await expect(cards).toHaveCount(24);
});

test("PF-06: mobile layout fits the viewport", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("heading", { name: "Seu próximo play." })).toBeVisible();
  await expect(page.getByTestId("article-card").first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("PF-04: new article appears in the same page via SSE", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText("Atualização ao vivo", { exact: true })).toBeVisible();
  await page.evaluate(() => { document.documentElement.dataset.testSession = "unchanged"; });
  execFileSync("python", ["-m", "tests.seed_e2e", "--append"], { cwd: path.resolve(__dirname, "../../api") });
  await expect(page.getByRole("heading", { name: "NOTÍCIA SINTÉTICA: atualização ao vivo" })).toBeVisible({ timeout: 15_000 });
  expect(await page.evaluate(() => document.documentElement.dataset.testSession)).toBe("unchanged");
});

test("PF-02: preserves current items on temporary API failure", async ({ page }) => {
  await page.goto("/");
  const cards = page.getByTestId("article-card");
  await expect(cards.first()).toBeVisible();
  await page.route("**/api/feed?**", (route) => route.fulfill({ status: 503, body: "{}" }));
  await page.getByRole("button", { name: "Atualizar notícias" }).click();
  await expect(page.getByText(/Não foi possível atualizar as notícias/)).toBeVisible();
  await expect(cards.first()).toBeVisible();
});
