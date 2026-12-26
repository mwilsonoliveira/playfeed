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
  await expect(page.getByTestId("highlight-current")).toBeVisible();
  await expect(page.getByTestId("article-card").first()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("PF-04: new article appears in the same page via SSE", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByText(/Última atualização/)).toBeVisible();
  await page.evaluate(() => { document.documentElement.dataset.testSession = "unchanged"; });
  execFileSync("python", ["-m", "tests.seed_e2e", "--append"], { cwd: path.resolve(__dirname, "../../api") });
  await expect(page.getByTestId("article-card").filter({ hasText: "NOTÍCIA SINTÉTICA: atualização ao vivo" })).toBeVisible({ timeout: 15_000 });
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

test("BR-03/05/06: carousel navigation, cached progressive images, favicon and return to top", async ({ page, request }) => {
  await page.goto("/");
  const current = page.getByTestId("highlight-current");
  await expect(current).toBeVisible();
  const first = await current.getAttribute("href");
  await expect(current.locator(".progressive-image")).toHaveClass(/image-ready/);
  const cached = await request.get(await current.locator("img.progressive-full").getAttribute("src") || "");
  expect(cached.ok()).toBeTruthy();
  expect(cached.headers()["content-type"]).toBe("image/webp");
  expect(cached.headers()["cache-control"]).toContain("max-age=86400");
  await page.getByRole("button", { name: "Próximo destaque" }).click();
  await expect(current).not.toHaveAttribute("href", first || "");
  await page.getByRole("button", { name: "Destaque anterior" }).click();
  await expect(current).toHaveAttribute("href", first || "");
  await page.getByRole("button", { name: "Pausar destaques" }).click();
  await expect(page.getByRole("button", { name: "Reproduzir destaques" })).toBeVisible();
  const returnButton = page.getByRole("button", { name: "Voltar ao topo", exact: true });
  await expect(returnButton).not.toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 650));
  await expect(returnButton).toBeVisible();
  await returnButton.click();
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeLessThan(41);
  expect((await request.get("/favicon.ico")).ok()).toBeTruthy();
});

test("BR-03: carousel rotates automatically and respects reduced motion", async ({ page }) => {
  await page.clock.install();
  await page.goto("/");
  const hero = page.getByTestId("highlight-current");
  await expect(hero.locator(".progressive-image")).toHaveClass(/image-ready/);
  const before = await hero.getAttribute("href");
  await page.clock.fastForward(8000);
  await expect(hero).not.toHaveAttribute("href", before || "");
  const after = await hero.getAttribute("href");
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.clock.fastForward(8000);
  await expect(hero).toHaveAttribute("href", after || "");
});
