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
  await page.getByRole("combobox", { name: "Filtrar por fonte" }).click();
  await page.getByRole("option", { name: "Fonte de Teste EN" }).click();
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
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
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


test("ED-01/02/03: compact source dropdown, editorial rows, mosaic and sidebar", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("button", { name: "Atualizar notícias" })).toHaveCount(0);
  await expect(page.getByText("Também em destaque")).toHaveCount(0);
  await expect(page.getByRole("region", {name: "Lista de notícias"}).getByTestId("article-card")).toHaveCount(4);
  await expect(page.getByRole("region", {name: "Mosaico de notícias"}).getByTestId("article-card")).toHaveCount(20);
  await expect(page.locator(".editorial-copy p").first()).toBeVisible();
  const copy = await page.locator(".editorial-copy").first().boundingBox();
  const image = await page.locator(".editorial-image").first().boundingBox();
  expect(image!.x).toBeLessThan(copy!.x);
  await expect(page.getByRole("region", {name: "Espaço reservado para publicidade"})).toBeVisible();
  const side = await page.locator(".feed-sidebar").boundingBox();
  const main = await page.locator(".feed-primary").boundingBox();
  expect(side!.x).toBeGreaterThan(main!.x);
  await expect(page.locator(".sources-section .source-link").first()).toHaveAttribute("target", "_blank");
  const links = await page.getByTestId("article-card").evaluateAll((els) => els.map((el) => el.getAttribute("href")));
  expect(new Set(links).size).toBe(links.length);
});

test("FG-03/PREVIEW-01/02/03: simplified navigation, six offers, failure fallback and mobile", async ({ page }) => {
  await page.goto("/");
  const nav = page.getByRole("navigation", {name: "Navegação principal"});
  await expect(nav.getByRole("link")).toHaveText(["Últimas notícias", "Jogos grátis"]);
  await expect(page.getByRole("combobox", {name: "Filtrar por fonte"})).toBeVisible();
  await expect(page.getByRole("heading", {name: "Fontes do Playfeed"})).toBeVisible();
  const panel = page.getByRole("region", {name: "Jogos grátis"});
  const games = panel.getByTestId("free-game");
  await expect(games).toHaveCount(6);
  await expect(games.locator(".offer-copy strong")).toHaveText(Array.from({length:6}, (_, i) => `JOGO SINTÉTICO ${i+1}`));
  await expect(games.first()).toHaveAttribute("target", "_blank");
  await expect(games.first()).toHaveAttribute("href", /https:\/\/www.gamerpower.com\/test-/);
  await expect(page.getByRole("button", {name: /Ver todas as|Mostrar menos/})).toHaveCount(0);
  await expect(panel.getByRole("combobox")).toHaveCount(0);
  await expect(panel.locator(".sidebar-heading a, .sidebar-heading button")).toHaveCount(0);
  const more = panel.getByRole("link", {name: "Ver mais jogos grátis"});
  await expect(more).toHaveText("Ver mais");
  await expect(more).toHaveAttribute("href", "/jogos-gratis");
  expect((await more.boundingBox())!.y).toBeGreaterThan((await games.last().boundingBox())!.y);
  // Wait for hydration before exercising the independent refresh.
  await expect(page.getByTestId("highlight-current").locator(".progressive-image")).toHaveClass(/image-ready/);
  await page.route("**/api/giveaways", (route) => route.fulfill({status:503, body:"{}"}));
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect(page.getByText(/Exibindo ofertas da última coleta/)).toBeVisible();
  await expect(games).toHaveCount(6);
  await page.setViewportSize({width: 390, height: 844});
  const side = await page.locator(".feed-sidebar").boundingBox();
  const main = await page.locator(".feed-primary").boundingBox();
  const mosaic = await page.locator(".feed-mosaic").boundingBox();
  expect(side!.y).toBeGreaterThan(main!.y);
  expect(mosaic!.y).toBeGreaterThan(side!.y);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await expect(nav.getByRole("link")).toHaveText(["Últimas notícias", "Jogos grátis"]);
});


test("NAV-02/PREVIEW-04: sticky sidebar fits the viewport without nested scroll and responsive flow", async ({ page }) => {
  await page.setViewportSize({width: 1440, height: 960});
  await page.emulateMedia({reducedMotion: "reduce"});
  await page.goto("/");
  const sidebar = page.locator(".feed-sidebar");
  const ad = sidebar.getByRole("region", {name: "Espaço reservado para publicidade"});
  const panel = sidebar.getByRole("region", {name: "Jogos grátis"});
  expect((await ad.boundingBox())!.y).toBeLessThan((await panel.boundingBox())!.y);
  await expect(sidebar).toHaveCSS("position", "sticky");
  await page.evaluate(() => window.scrollTo(0, 800));
  await expect.poll(async () => Math.round((await sidebar.boundingBox())!.y)).toBe(90);
  await page.evaluate(() => window.scrollTo(0, 1150));
  await expect.poll(async () => Math.round((await sidebar.boundingBox())!.y)).toBe(90);
  await expect(sidebar).toHaveCSS("overflow-y", "visible");
  expect(await sidebar.evaluate((el) => el.scrollHeight <= el.clientHeight + 1)).toBeTruthy();
  expect((await sidebar.boundingBox())!.y + (await sidebar.boundingBox())!.height).toBeLessThan(960);
  const link = sidebar.getByRole("link", {name: "Ver mais jogos grátis"});
  expect((await link.boundingBox())!.y).toBeGreaterThan((await panel.getByTestId("free-game").last().boundingBox())!.y);
  await expect(panel.getByText("Explorar jogos grátis")).toHaveCount(0);
  // The wider desktop still loses sticky positioning when the complete card cannot fit.
  const height = (await sidebar.boundingBox())!.height;
  const shortHeight = Math.max(720, Math.floor(height + 90));
  await page.setViewportSize({width: 1440, height: shortHeight});
  await expect(sidebar).toHaveCSS("position", "static");
  await link.scrollIntoViewIfNeeded();
  await expect(link).toBeInViewport();
  await page.setViewportSize({width: 1280, height: 650});
  await expect(sidebar).toHaveCSS("position", "static");
  await expect(sidebar).toHaveCSS("overflow-y", "visible");
  await page.setViewportSize({width: 390, height: 844});
  await expect(sidebar).toHaveCSS("position", "static");
  await expect(sidebar).toHaveCSS("overflow-y", "visible");
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await link.scrollIntoViewIfNeeded();
  await expect(link).toBeInViewport();
  const image = await page.locator(".editorial-image").first().boundingBox();
  const copy = await page.locator(".editorial-copy").first().boundingBox();
  expect(image!.x).toBeLessThan(copy!.x);
});

test("NAV-05/06: navigate to dedicated games page from header and panel; filter, search, retain offers", async ({ page }) => {
  await page.goto("/");
  const nav = page.getByRole("navigation", {name: "Navegação principal"});
  await nav.getByRole("link", {name: "Jogos grátis", exact:true}).click();
  await expect(page).toHaveURL(/\/jogos-gratis$/);
  await expect(page.getByRole("heading", {name: "Jogos grátis", exact:true})).toBeVisible();
  await expect(nav.getByRole("link", {name: "Jogos grátis", exact:true})).toHaveAttribute("aria-current", "page");
  await expect(nav.getByRole("link")).toHaveText(["Últimas notícias", "Jogos grátis"]);
  const offers = page.getByTestId("free-game");
  await expect(offers).toHaveCount(8);
  await expect(offers.first()).toHaveAttribute("target", "_blank");
  await expect(offers.first()).toHaveAttribute("rel", "noopener noreferrer");
  await page.getByRole("combobox", {name: "Filtrar jogos por loja"}).click();
  await page.getByRole("option", {name: "Steam", exact: true}).click();
  await expect(offers).toHaveCount(3);
  await page.getByRole("textbox", {name: "Buscar jogos grátis"}).fill("jogo sintético 4");
  await expect(offers).toHaveCount(1);
  await page.getByRole("textbox", {name: "Buscar jogos grátis"}).fill("sem ofertas correspondentes");
  await expect(page.getByRole("heading", {name: "Nenhuma oferta encontrada"})).toBeVisible();
  await page.getByRole("button", {name: "Limpar filtros"}).click();
  await expect(offers).toHaveCount(8);
  await page.route("**/api/giveaways", (route) => route.fulfill({status:503, body:"{}"}));
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect(page.getByText(/Exibindo ofertas da última coleta/)).toBeVisible();
  await expect(offers).toHaveCount(8);
  await page.unroute("**/api/giveaways");
  await page.route("**/api/giveaways", (route) => route.fulfill({json:{
    items: [{id: 100, title: "Expirado", platforms:["Steam"], url:"https://www.gamerpower.com/test-expired",
      published_at:new Date(Date.now()-60000).toISOString(), ends_at:new Date(Date.now()-1000).toISOString()}],
    last_success_at:new Date().toISOString(), last_error:null, stale:false,
  }}));
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect(page.getByRole("heading", {name:"Nenhuma oferta ativa"})).toBeVisible();
  await expect(offers).toHaveCount(0);
  await page.unroute("**/api/giveaways");
  await nav.getByRole("link", {name: "Últimas notícias"}).click();
  await expect(page).toHaveURL(/\/#noticias$/);
  await expect(page.getByTestId("highlight-current")).toBeVisible();
  await page.getByRole("link", {name:"Ver mais jogos grátis"}).click();
  await expect(page).toHaveURL(/\/jogos-gratis$/);
  await expect(offers).toHaveCount(8);
  await expect.poll(() => page.evaluate(() => window.scrollY)).toBeLessThan(3);
  await page.setViewportSize({width: 390, height: 844});
  await expect(nav.getByRole("link", {name: "Últimas notícias"})).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test("NAV-03/04: source and search filters affect only news; global highlights refresh through SSE", async ({ page }) => {
  await page.emulateMedia({reducedMotion:"reduce"});
  await page.goto("/");
  const current = page.getByTestId("highlight-current");
  const heroHref = await current.getAttribute("href");
  const cards = page.getByTestId("article-card");
  await page.getByRole("combobox", {name:"Filtrar por fonte"}).click();
  await page.getByRole("option", {name:"Fonte de Teste EN"}).click();
  await expect(cards).toHaveCount(14);
  await expect(current).toHaveAttribute("href", heroHref || "");
  const title = page.getByRole("heading", {name:"Resultados", exact:true});
  const clear = page.getByRole("button", {name:"Limpar filtros", exact:true});
  await expect(clear).toBeVisible();
  expect(Math.abs((await title.boundingBox())!.y - (await clear.boundingBox())!.y)).toBeLessThan(8);
  await page.getByRole("textbox", {name:"Buscar notícias"}).fill("nenhum resultado");
  await expect(page.getByRole("heading", {name:"Nenhuma notícia encontrada"})).toBeVisible();
  await expect(clear).toHaveCount(1);
  await expect(current).toHaveAttribute("href", heroHref || "");
  // SSE must request the global highlights even though the selected source excludes this new article.
  execFileSync("python", ["-m", "tests.seed_e2e", "--append-highlight"], {cwd:path.resolve(__dirname, "../../api")});
  await expect(current).toContainText("destaque independente", {timeout:15000});
  await expect(cards).toHaveCount(0);
  await clear.click();
  await expect(cards).toHaveCount(24);
  await expect(current).toContainText("destaque independente");
});


test("PREVIEW-02/03: fewer offers, empty state and keyboard access to Ver mais", async ({ page }) => {
  await page.goto("/");
  const panel = page.getByRole("region", {name: "Jogos grátis"});
  await expect(page.getByTestId("highlight-current").locator(".progressive-image")).toHaveClass(/image-ready/);
  const now = new Date().toISOString();
  await page.route("**/api/giveaways", (route) => route.fulfill({json:{
    items: [
      {id: 101, title:"Oferta sintética disponível", platforms:["Steam"], url:"https://www.gamerpower.com/test-active", published_at:now, ends_at:null},
      {id: 102, title:"Oferta sintética expirada", platforms:["GOG"], url:"https://www.gamerpower.com/test-expired", published_at:now, ends_at:new Date(Date.now()-60000).toISOString()},
    ], last_success_at:now, last_error:null, stale:false,
  }}));
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect(panel.getByTestId("free-game")).toHaveCount(1);
  await expect(panel.getByText("Oferta sintética disponível")).toBeVisible();
  await expect(panel.getByText("Oferta sintética expirada")).toHaveCount(0);
  const more = panel.getByRole("link", {name:"Ver mais jogos grátis"});
  await expect(more).toBeVisible();
  await page.unroute("**/api/giveaways");
  await page.route("**/api/giveaways", (route) => route.fulfill({json:{
    items: [], last_success_at:new Date().toISOString(), last_error:null, stale:false,
  }}));
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect(panel.getByText(/Nenhuma oferta gratuita ativa/)).toBeVisible();
  await expect(panel.getByTestId("free-game")).toHaveCount(0);
  await page.unroute("**/api/giveaways");
  await page.route("**/api/giveaways", (route) => route.fulfill({status:503, body:"{}"}));
  await page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await expect(panel.getByText("Ofertas temporariamente indisponíveis.")).toBeVisible();
  await expect(more).toBeVisible();
  await more.focus();
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(/\/jogos-gratis$/);
});

test("LEGAL-01/02/04: legal links, direct routes and responsive navigation", async ({ page, request }) => {
  for (const route of ["/", "/jogos-gratis"]) {
    await page.goto(route);
    const footer = page.getByRole("contentinfo");
    await expect(footer.getByRole("link", { name: "Política de Privacidade", exact: true })).toHaveAttribute("href", "/politica-de-privacidade");
    await expect(footer.getByRole("link", { name: "Termos de Uso", exact: true })).toHaveAttribute("href", "/termos");
  }
  await page.getByRole("contentinfo").getByRole("link", { name: "Política de Privacidade", exact: true }).click();
  await expect(page).toHaveURL(/\/politica-de-privacidade$/);
  await expect(page.getByRole("heading", { level: 1, name: "Política de Privacidade" })).toBeVisible();
  await expect(page).toHaveTitle("Política de Privacidade — Playfeed");
  await expect(page.getByRole("heading", { name: "7. Direitos dos titulares" })).toBeVisible();
  await expect(page.getByRole("link", { name: "privacidade@example.test" }).first()).toHaveAttribute("href", "mailto:privacidade@example.test");
  await expect(page.getByText(/Operador de Teste/)).toBeVisible();
  await page.getByRole("link", { name: "Leia também os Termos de Uso" }).click();
  await expect(page).toHaveURL(/\/termos$/);
  await expect(page.getByRole("heading", { level: 1, name: "Termos de Uso" })).toBeVisible();
  await expect(page).toHaveTitle("Termos de Uso — Playfeed");
  await expect(page.getByRole("heading", { name: "3. Correções, créditos e remoção de conteúdo" })).toBeVisible();
  await page.setViewportSize({ width: 390, height: 844 });
  for (const [route, heading] of [["/termos", "Termos de Uso"], ["/politica-de-privacidade", "Política de Privacidade"]]) {
    const apiCalls: string[] = [];
    const listener = (req: import("@playwright/test").Request) => { if (new URL(req.url()).pathname.startsWith("/api/")) apiCalls.push(req.url()); };
    page.on("request", listener);
    await page.goto(route);
    await expect(page.getByRole("navigation", {name:"Navegação principal"}).getByRole("link")).toHaveText(["Últimas notícias", "Jogos grátis"]);
    await expect(page.getByRole("heading", { level: 1, name: heading })).toBeVisible();
    await expect(page.getByRole("contentinfo").getByRole("navigation", { name: "Informações legais" })).toBeVisible();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    expect(apiCalls).toEqual([]);
    page.off("request", listener);
    expect((await request.get(route)).ok()).toBeTruthy();
  }
  await page.getByRole("link", { name: "Voltar às notícias" }).click();
  await expect(page).toHaveURL(/\/$/);
});
