// Run against the local SalesBrowserFixtureTest and the selling preview edge.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const crypto = require("node:crypto");
const { setTimeout: delay } = require("node:timers/promises");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const origin = "http://127.0.0.1:19413";
const sdk = "https://js.tosspayments.com/v2/standard";
const run = path.resolve("build/WI-20261124-ATS-012/run");
const view = process.argv[2];
assert.ok(["desktop", "mobile"].includes(view));
const out = path.resolve("build/WI-20261124-ATS-014", view);
const email = view + "@example.invalid";
const checkpoint = process.argv[3] || "signup";
const stages = [
  "signup",
  "verify",
  "login",
  "before",
  "purchase",
  "first",
  "cancel",
  "remaining",
  "expire",
  "after",
];
assert.ok(stages.includes(checkpoint));
let stage = "init";
const api = [];

async function waitMarker(name) {
  for (let i = 0; i < 150; i++) {
    try {
      return await fs.readFile(path.join(run, name), "utf8");
    } catch (e) {
      if (e.code !== "ENOENT") throw e;
      await delay(200);
    }
  }
  throw new Error("Fixture marker timed out: " + name);
}

function step(name) {
  stage = name;
  return stages.indexOf(name) >= stages.indexOf(checkpoint);
}

async function main() {
  const ready = JSON.parse(await waitMarker("ready.json"));
  await fs.mkdir(out, { recursive: true });
  const credential = path.join(out, "local-password");
  if (
    checkpoint === "signup" &&
    !(await fs.stat(credential).catch(() => null))
  ) {
    await fs.writeFile(
      credential,
      crypto.randomBytes(16).toString("hex") + "Q!",
      { flag: "wx" },
    );
  }
  const password = await fs.readFile(credential, "utf8");
  const mobile = view === "mobile";
  const viewport = mobile
    ? { width: 390, height: 844 }
    : { width: 1440, height: 900 };
  const browser = await chromium.launch({
    executablePath: process.env.CHROME_PATH,
    headless: true,
    args: ["--disable-background-networking", "--disable-component-update"],
  });
  const context = await browser.newContext({
    viewport,
    isMobile: mobile,
    hasTouch: mobile,
    serviceWorkers: "block",
  });
  const refused = new Set();
  let sdkLoads = 0;
  await context.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin === origin) return route.continue();
    if (url.href === sdk) {
      sdkLoads++;
      return route.fulfill({
        contentType: "text/javascript",
        body:
          "window.TossPayments = key => ({payment: ({customerKey}) => ({requestBillingAuth: async ({method,successUrl}) => {" +
          'const callback = new URL(successUrl); if(key !== "test_ck_fixture" || method !== "CARD" || callback.origin !== location.origin) throw Error("unexpected provider config");' +
          'callback.searchParams.set("authKey","synthetic-browser-auth"); callback.searchParams.set("customerKey",customerKey); location.assign(callback.href);}})});',
      });
    }
    refused.add(url.hostname);
    return route.abort();
  });
  const page = await context.newPage();
  page.setDefaultTimeout(10000);
  page.on("response", (response) => {
    const url = new URL(response.url());
    if (url.origin === origin && url.pathname.startsWith("/api/")) {
      api.push({
        stage,
        method: response.request().method(),
        path: url.pathname,
        status: response.status(),
      });
    }
  });
  const button = (name) => page.getByRole("button", { name, exact: true });
  const visit = (route) => page.goto(origin + route);
  const downloadResponse = (r) =>
    new URL(r.url()).pathname === "/api/tracks/" + ready.trackId + "/download";
  async function readUUID() {
    await visit("/licenses");
    await button("상세").click();
    const uuid =
      /[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}/i;
    await page.getByText(uuid).first().waitFor();
    return (await page.locator("body").innerText()).match(uuid)[0];
  }
  async function getFile() {
    await visit("/tracks/" + ready.trackId);
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      button("다운로드").click(),
    ]);
    assert.equal(await download.failure(), null);
    const bytes = await fs.readFile(await download.path());
    assert.equal(
      crypto.createHash("sha256").update(bytes).digest("hex"),
      ready.sha256,
    );
    return bytes.length;
  }
  try {
    if (step("signup")) {
      await visit("/signup");
      await page
        .locator("#signup-nickname")
        .fill(mobile ? "MobileMember" : "DesktopMember");
      await page.locator("#signup-email").fill(email);
      await page.locator("#signup-password").fill(password);
      await page.locator("#signup-password-confirm").fill(password);
      await page
        .locator("#signup-phone")
        .fill(mobile ? "01000000002" : "01000000001");
      await page.locator("#signup-job").selectOption("ARTIST");
      for (const [i, expected] of [
        "Local terms fixture",
        "Local privacy fixture",
        "Local marketing fixture",
      ].entries()) {
        const details = page.locator("details").nth(i);
        await details.locator("summary").click();
        assert.equal(await details.locator("p").innerText(), expected);
      }
      await page.locator("#signup-terms-agreed").check();
      await page.locator("#signup-privacy-agreed").check();
      if (mobile) await page.locator("#signup-marketing-agreed").check();
      await page.locator("form button[type=submit]").click();
      await page.waitForURL(origin + "/email-verify");
    }
    if (step("verify")) {
      const link = (await waitMarker("verify-" + view + ".txt")).trim();
      assert.match(link, /^\/email-verify\?token=[\da-f-]+$/i);
      await visit(link);
      await page.getByRole("heading", { name: "인증 완료" }).waitFor();
    }
    stage = "login";
    await visit("/login?returnTo=%2Ftracks");
    await page.locator("#login-email").fill(email);
    await page.locator("#login-password").fill(password);
    await page.locator("form button[type=submit]").click();
    await page.waitForURL((url) => url.pathname === "/tracks");
    if (step("before")) {
      await visit("/tracks/" + ready.trackId);
      const [r] = await Promise.all([
        page.waitForResponse(downloadResponse),
        button("다운로드").click(),
      ]);
      assert.equal(r.status(), 403);
      assert.equal((await r.json()).errorCode, "NO_ACTIVE_SUBSCRIPTION");
    }
    if (step("purchase")) {
      await visit("/subscriptions");
      await button("연간 결제 선택됨").click();
      await page.locator('button[class*="btnPlan"]').first().click();
      await page.waitForURL(
        (url) =>
          url.pathname === "/subscriptions/checkout" &&
          url.searchParams.get("planId") === String(ready.planId),
      );
      const acknowledgments = page.getByRole("checkbox");
      await acknowledgments.first().waitFor();
      assert.equal(await acknowledgments.count(), 5);
      assert.equal(await button("결제수단 등록 및 첫 결제하기").isEnabled(), false);
      for (const acknowledgment of await acknowledgments.all()) {
        assert.equal(await acknowledgment.isChecked(), false);
        await acknowledgment.check();
      }
      const [r] = await Promise.all([
        page.waitForResponse(
          (r) =>
            new URL(r.url()).pathname ===
            "/api/payments/billing-agreements/confirm",
        ),
        button("결제수단 등록 및 첫 결제하기").click(),
      ]);
      assert.ok(r.ok());
      assert.equal(sdkLoads, 1);
    }
    if (step("first")) {
      const bytes = await getFile();
      const uuid = await readUUID();
      await fs.writeFile(
        path.join(out, "license.json"),
        JSON.stringify({ uuid, bytes }),
      );
    }
    if (step("cancel")) {
      await visit("/subscriptions/manage");
      await button("구독 취소").click();
      const [r] = await Promise.all([
        page.waitForResponse(
          (r) =>
            r.request().method() === "DELETE" &&
            new URL(r.url()).pathname === "/api/user-subscriptions/me",
        ),
        button("취소 확정").click(),
      ]);
      assert.ok(r.ok());
    }
    const initial = JSON.parse(
      await fs.readFile(path.join(out, "license.json"), "utf8"),
    );
    if (step("remaining")) {
      assert.equal(await getFile(), initial.bytes);
      assert.equal(await readUUID(), initial.uuid);
    }
    if (step("expire")) {
      await fs.writeFile(path.join(run, "expire-" + view), "expire");
      await waitMarker("expired-" + view);
    }
    if (step("after")) {
      await visit("/licenses");
      const [r] = await Promise.all([
        page.waitForResponse(downloadResponse),
        page.getByTitle("다시 다운로드").click(),
      ]);
      assert.equal(r.status(), 403);
      assert.equal((await r.json()).errorCode, "NO_ACTIVE_SUBSCRIPTION");
      assert.equal(await readUUID(), initial.uuid);
    }
    await fs.writeFile(
      path.join(out, "browser-receipt.json"),
      JSON.stringify(
        {
          view,
          viewport,
          checkpoint,
          api,
          bytes: initial.bytes,
          licenseFingerprint: crypto
            .createHash("sha256")
            .update(initial.uuid)
            .digest("hex"),
          sdkLoads,
          refusedHosts: [...refused],
        },
        null,
        2,
      ),
    );
    await fs.unlink(credential);
    console.log(view, "PASS");
  } catch (e) {
    const safe = String(e.message)
      .split("\n")[0]
      .replace(/https?:\/\/\S+/g, "[url]");
    console.error(view, stage, safe, JSON.stringify(api.slice(-12)));
    await fs.writeFile(
      path.join(out, "failed-" + Date.now() + ".json"),
      JSON.stringify({ stage, api }),
    );
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
}
main().catch((e) => {
  console.error(e.message);
  process.exitCode = 1;
});
