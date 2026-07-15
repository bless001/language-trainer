import { expect, test } from "@playwright/test";
import { createServer, type ViteDevServer } from "vite";

let server: ViteDevServer;

test.beforeAll(async () => {
  server = await createServer({
    configFile: "./vite.config.ts",
    logLevel: "silent",
    server: { host: "127.0.0.1", port: 4173 },
  });
  await server.listen();
});

test.afterAll(async () => {
  await server.close();
});

test("all page assets remain local when external requests are blocked", async ({
  context,
  page,
}) => {
  const externalRequests: string[] = [];
  await context.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.hostname !== "127.0.0.1" && url.hostname !== "localhost") {
      externalRequests.push(url.href);
      await route.abort("blockedbyclient");
      return;
    }
    await route.continue();
  });

  await page.goto("/");
  await expect(page.getByRole("heading", { name: "DeutschFlow Local" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Hold to speak" })).toBeVisible();
  expect(externalRequests).toEqual([]);
});

test("an unavailable local backend leaves the text fallback recoverable", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("What would you like to practise?").fill("Hallo");
  await page.getByRole("button", { name: "Ask tutor" }).click();

  await expect(page.getByText("The tutor is not available yet.")).toBeVisible();
  await expect(page.getByLabel("What would you like to practise?")).toBeEnabled();
});
