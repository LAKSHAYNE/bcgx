// Catalogue lookup end to end over Graftcode:
//   sign in (AuthService.login) -> open catalogue -> ProductService.listProducts() over
//   ws://<gateway>/ws -> known seeded product rendered in the React table.
//
// The JWT and WebSocket payloads are never logged or shown: frames are only scanned
// for method names, and the on-screen panel shows counts, not contents.
import { test, expect } from "@playwright/test";

const GATEWAY_WS = process.env.VITE_GRAFT_HOST || "ws://localhost:8080/ws";
const GATEWAY_HTTP = GATEWAY_WS.replace(/^ws/, "http").replace(/\/ws$/, "");
const EMAIL = process.env.DEMO_EMAIL || "demo@shelfprice.test"; // local seed (app/scripts/seed_demo.py)
const PASSWORD = process.env.DEMO_PASSWORD || "demo-password-123";
const KNOWN_PRODUCT = "Graftcode Demo Widget";
const RECORD = !!process.env.RECORD;

// On-screen caption + evidence panel (recording only). Survives SPA navigation.
const overlayScript = () => {
  const ensure = () => {
    if (document.getElementById("__e2e")) return;
    const box = document.createElement("div");
    box.id = "__e2e";
    box.innerHTML = `
      <div id="__e2e_cap" style="position:fixed;top:0;left:0;right:0;z-index:2147483647;pointer-events:none;padding:10px 16px;
        background:#0b3d2e;color:#fff;font:600 16px/1.35 system-ui,sans-serif;box-shadow:0 2px 8px #0006"></div>
      <div id="__e2e_panel" style="position:fixed;right:12px;bottom:12px;z-index:2147483647;pointer-events:none;width:390px;padding:12px 14px;
        background:#111c;color:#e6fff4;border:1px solid #2ecc71;border-radius:10px;font:13px/1.5 ui-monospace,Consolas,monospace;
        backdrop-filter:blur(2px)"></div>`;
    document.documentElement.appendChild(box);
  };
  window.__e2e = {
    caption(text) { ensure(); document.getElementById("__e2e_cap").textContent = text; },
    panel(html) { ensure(); document.getElementById("__e2e_panel").innerHTML = html; },
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", ensure);
  else ensure();
};

test("catalogue lookup goes React -> Graft -> Gateway -> ProductService.list_products", async ({ page }) => {
  const net = { wsUrls: new Set(), sent: 0, received: 0, methods: new Set(), restCalls: [] };
  const METHOD_NAMES = ["login", "list_products"];

  page.on("websocket", (ws) => {
    if (!ws.url().startsWith(GATEWAY_WS)) return; // ignore Vite's hot-reload socket
    net.wsUrls.add(ws.url());
    ws.on("framesent", ({ payload }) => {
      net.sent++;
      const text = Buffer.isBuffer(payload) ? payload.toString("latin1") : String(payload);
      for (const m of METHOD_NAMES) if (text.includes(m)) net.methods.add(m); // names only, never payload
    });
    ws.on("framereceived", () => net.received++);
  });
  page.on("request", (req) => {
    const u = new URL(req.url());
    // The old REST API: FastAPI on :8000, or its endpoints on any host other than the Vite dev server.
    const apiPath = /^\/(login|users|products|permissions)(\/|$)/.test(u.pathname);
    if (u.port === "8000" || (apiPath && u.host !== "localhost:5173")) {
      net.restCalls.push(`${req.method()} ${u.origin}${u.pathname}`);
    }
  });

  if (RECORD) await page.addInitScript(overlayScript);
  const caption = (t) => (RECORD ? page.evaluate((x) => window.__e2e.caption(x), t) : null);
  const pause = (ms) => (RECORD ? page.waitForTimeout(ms) : null);
  const panel = async (extra = "") => {
    if (!RECORD) return;
    const ok = (b) => (b ? "✅" : "⏳");
    const wsOk = [...net.wsUrls].some((u) => u.startsWith(GATEWAY_WS));
    await page.evaluate((html) => window.__e2e.panel(html), `
      <b>Network evidence (live)</b><br>
      ${ok(wsOk)} WebSocket → ${GATEWAY_WS}<br>
      ${ok(net.methods.has("login"))} AuthService.login sent over WS<br>
      ${ok(net.methods.has("list_products"))} ProductService.list_products sent over WS<br>
      frames sent/received: ${net.sent} / ${net.received}<br>
      REST/HTTP API calls: <b>${net.restCalls.length}</b> (FastAPI :8000 not running)<br>
      <span style="opacity:.7">JWT & payloads hidden</span>${extra}`);
  };

  // 1. Gateway is up and exposes the module (Graftcode Vision).
  if (RECORD) {
    await page.goto(`${GATEWAY_HTTP}/GV`);
    await caption("1/5  Graftcode Gateway is running locally (docker compose) — Vision shows the hosted shelfprice-services module");
    await panel();
    const reject = page.getByRole("button", { name: "REJECT ALL" }); // decline non-essential cookies
    if (await reject.isVisible().catch(() => false)) await reject.click();
    const vision = page.locator("body"); // the caption overlay lives outside <body>
    await vision.locator("text=shelfprice-services").nth(1).click();
    await vision.getByText("shelfprice_services", { exact: true }).nth(1).click();
    await pause(1500);
    await vision.getByText("ProductService", { exact: true }).last().click();
    const method = vision.getByText("list_products", { exact: true }).last();
    await method.evaluate((el) => {
      el.style.outline = "3px solid #2ecc71";
      el.style.outlineOffset = "3px";
    });
    await caption("1/5  Gateway exposes shelfprice_services.ProductService — list_products(token) is the method the catalogue will call");
    await pause(4500);
  }
  const status = await page.request.get(`${GATEWAY_HTTP}/status`);
  expect(status.ok()).toBeTruthy();

  // 2. Sign in with the seeded test account -> AuthService.login over the Gateway.
  await page.goto("/");
  await caption("2/5  Sign in with a local test account — the React app calls AuthService.login() through the generated Graft package");
  await panel();
  await page.getByPlaceholder("Enter your email").fill(EMAIL);
  await page.getByPlaceholder("Enter your password").fill(PASSWORD);
  await page.getByRole("button", { name: "Login" }).click();
  await expect(page).toHaveURL(/\/home$/);
  expect(net.methods.has("login")).toBeTruthy();
  await panel();
  await caption("3/5  Signed in — JWT returned by the Python AuthService over the Gateway (kept in the browser, never shown)");
  await pause(3000);

  // 3. Open the catalogue -> ProductService.listProducts(token).
  await caption("4/5  Open the catalogue — the page calls ProductService.listProducts(token) → Gateway → Python → Postgres");
  await page.getByText("Create and Manage Product & Pricing Optimization").click();
  await expect(page).toHaveURL(/\/products$/);

  // 4. Known product comes back and is rendered.
  const row = page.locator("tr", { hasText: KNOWN_PRODUCT });
  await expect(row).toBeVisible({ timeout: 20_000 });
  await expect(row).toContainText("49.99");
  expect(net.methods.has("list_products")).toBeTruthy();
  expect([...net.wsUrls].some((u) => u.startsWith(GATEWAY_WS))).toBeTruthy();
  expect(net.restCalls).toEqual([]);

  if (RECORD) {
    await row.evaluate((el) => {
      el.style.outline = "3px solid #2ecc71";
      el.style.outlineOffset = "-3px";
      el.scrollIntoView({ block: "center" });
    });
    await panel(`<br><b>✅ "${KNOWN_PRODUCT}" ($49.99) returned by list_products</b>`);
    await caption(`5/5  ✅ Known product "${KNOWN_PRODUCT}" returned by ProductService.list_products over the Gateway and rendered — 0 REST calls`);
    await pause(6000);
  }

  console.log(
    `PASS: websocket=${[...net.wsUrls].join(",")} methods=${[...net.methods].join(",")} ` +
      `frames=${net.sent}/${net.received} restCalls=${net.restCalls.length}`
  );
});
