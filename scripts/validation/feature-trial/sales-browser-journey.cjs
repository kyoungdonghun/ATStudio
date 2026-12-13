// Run against the local SalesBrowserFixtureTest and the selling preview edge.
const assert = require("node:assert/strict");
const fs = require("node:fs/promises");
const path = require("node:path");
const crypto = require("node:crypto");
const { setTimeout: delay } = require("node:timers/promises");
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const origin = "http://127.0.0.1:19413";
const sdk = "https://js.tosspayments.com/v2/standard";
const b2Run = process.env.ATSTUDIO_B2_QA_RUN;
if (b2Run !== undefined) assert.match(b2Run, /^b2-[0-9]{14}$/);
const lifecycle = process.env.ATSTUDIO_TRIAL_LIFECYCLE === "yes";
const root = b2Run ? path.resolve(lifecycle ? "build/WI-20261212-ATS-014" : "build/WI-20261212-ATS-004", b2Run) : null;
if (lifecycle) assert.ok(root);
const swapCycles = process.env.ATSTUDIO_B2_SWAP_CYCLES === "yes";
if (swapCycles) assert.ok(root);
const run = root ? path.join(root, "run") : path.resolve("build/WI-20261124-ATS-012/run");
const view = process.argv[2];
assert.ok(["desktop", "mobile"].includes(view));
const out = path.resolve(root || "build/WI-20261124-ATS-014", view);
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
  if (root) assert.equal(await waitMarker("marker"), "enabled");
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
  const b2 = {};
  let userRequests = 0;
  page.on("request", (request) => {
    if (new URL(request.url()).pathname.startsWith("/api/users")) userRequests++;
  });
  async function capture(name) {
    const overflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
    await page.screenshot({ path: path.join(out, name + ".png"), fullPage: name !== "home" });
    assert.ok(overflow <= 1, name + " overflows by " + overflow);
  }
  const licenseNotice = "가오픈 체험용 라이선스입니다. 정식 판매용 라이선스로 전환되지 않습니다.";
  const usageNotice = "가오픈 음원은 시험 제작과 내부 확인에만 사용할 수 있습니다. 외부 게시·납품·광고에는 정식 이용권이 필요합니다.";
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
    if (root) await page.getByText(licenseNotice).filter({ hasText: usageNotice }).waitFor();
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
      if (root) {
        stage = "home";
        await visit("/");
        await page.getByText("가오픈 기간에 구독을 체험해 보세요.", { exact: false }).waitFor();
        await page.getByText("실제 청구 없이 구독과 라이선스 발급을 체험할 수 있습니다.").waitFor();
        await page.getByText(usageNotice).waitFor();
        await page.waitForLoadState("networkidle");
        if (process.env.ATSTUDIO_B2_CATALOG === "yes") {
          b2.catalog = JSON.parse(await waitMarker("catalog.json"));
          await page.getByText("신규 앨범", { exact: false }).first().waitFor();
          await page.getByText("인기 앨범", { exact: false }).first().waitFor();
          assert.equal(api.filter((r) => r.path === "/api/albums" && r.status === 200).length, 2);
          assert.equal(await page.locator('a[href^="/tracks/"]').count(), 6);
          const tags = page.locator("#home-tag-panel button[aria-pressed]");
          assert.equal(await tags.count(), 8);
          await button("더보기 (2)").click();
          assert.equal(await tags.count(), 10);
          await button("접기").click();
          await page.evaluate(() => window.scrollTo(0, 0));
        }
        await capture("home");
        await button("지금 시작하기").click();
        await page.waitForURL(origin + "/subscriptions");
        await page.getByText("모든 플랜은 시험 제작·내부 확인 전용입니다.").waitFor();
        const faq = page.locator('section[class*="faqSection"]');
        const usageQuestion = faq.getByText("가오픈에서 받은 음원을 어디에 쓸 수 있나요?");
        await faq.getByText(usageNotice).waitFor();
        await usageQuestion.click();
        await faq.getByText(usageNotice).waitFor({ state: "hidden" });
        await usageQuestion.click();
        await faq.getByText(usageNotice).waitFor();
        b2.usageFaq = true;
        b2.homePlans = true;
        stage = "signup";
      }
      await visit("/signup");
      if (root) {
        await page.getByText(lifecycle ? "탈퇴와 가오픈 종료 중 먼저 도래한 때에 시험 개인정보를 파기합니다." : "가오픈 종료 후 시험 계정과 구독, 다운로드 기록, 라이선스가 초기화됩니다.", { exact: false }).waitFor();
        await page.getByText("개인정보 수집·이용 동의 원문").waitFor();
        await page.locator("#signup-nickname").waitFor();
        await capture("signup");
      }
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
      const submit = page.locator("form button[type=submit]");
      if (root) {
        const age = page.locator("#signup-age-confirmed");
        assert.equal(await age.isChecked(), false);
        await page.getByText("개인정보 수집·이용 동의 (필수)").waitFor();
        const requests = userRequests;
        await submit.click();
        await page.getByText("만 14세 이상인지 확인해 주세요.").waitFor();
        assert.equal(userRequests, requests);
        await age.check();
        const [registration] = await Promise.all([
          page.waitForRequest((r) => new URL(r.url()).pathname === "/api/users" && r.method() === "POST"),
          submit.click(),
        ]);
        const data = registration.postDataJSON();
        assert.equal(data.ageConfirmed, true);
        assert.equal(data.marketingAgreed, mobile);
        Object.assign(b2, { ageRequired: true, marketing: mobile });
      } else await submit.click();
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
    if (lifecycle && checkpoint === "signup") {
      stage = "review";
      await fs.writeFile(path.join(run, "review-" + view), "review", { flag: "wx" });
      await waitMarker("reviewing-" + view);
      await visit("/licenses");
      await page.getByRole("heading", {name: "가오픈 이용 조건 확인"}).waitFor();
      await page.getByText("별도 보존 근거가 있는 기록만 분리 보관합니다.", {exact:false}).waitFor();
      const accept = button("동의하고 계속하기");
      assert.equal(await page.getByLabel("마케팅 정보 수신 동의 (선택)").isChecked(),false);
      for (const label of ["만 14세 이상입니다 (필수)", "이용약관 동의 (필수)", "개인정보 수집·이용 동의 (필수)"]) {
        assert.equal(await accept.isDisabled(),true);
        await page.getByLabel(label,{exact:true}).check();
      }
      await capture("review");
      const [approval] = await Promise.all([page.waitForResponse(r => new URL(r.url()).pathname === "/api/users/me/trial-consent"),accept.click()]);
      assert.equal(approval.status(),200);
      assert.equal(approval.request().postDataJSON().marketingAgreed,false);
      await page.waitForURL(origin + "/tracks");
      b2.review = true;
    }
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
      const yearly = root && (swapCycles ? !mobile : mobile);
      if (!yearly) await button("연간 결제 선택됨").click();
      await page.locator('button[class*="btnPlan"]').first().click();
      await page.waitForURL(
        (url) =>
          url.pathname === "/subscriptions/checkout" &&
          url.searchParams.get("planId") === String(ready.planId),
      );
      const acknowledgments = page.getByRole("checkbox");
      await acknowledgments.first().waitFor();
      assert.equal(await acknowledgments.count(), 5);
      if (root) {
        await page.getByText("결제 전 필수 확인 (정식 판매 조건 미리보기)").waitFor();
        await page.getByText("내 구독 → 구독 취소 → 취소 확정").waitFor();
        await page.getByText("실제 청구는 없습니다.", { exact: false }).waitFor();
        await page.getByText(licenseNotice, { exact: false }).waitFor();
        await page.getByText("정식 판매 조건의 기존 게시물 유지 조항은 가오픈에 적용되지 않습니다.").waitFor();
        await page.getByText(yearly ? "연간" : "월간", { exact: true }).waitFor();
        const amount = await page.locator('span[class*="total"]').innerText();
        assert.match(amount, yearly ? /^₩100\b/ : /^₩10$/);
        const date = await page.locator("time[datetime]").getAttribute("datetime");
        assert.match(date, /^\d{4}-\d{2}-\d{2}$/);
        await capture("checkout");
        Object.assign(b2, { cycle: yearly ? "YEARLY" : "MONTHLY", amount, date });
      }
      assert.equal(await button("결제수단 등록 및 첫 결제하기").isEnabled(), false);
      for (const acknowledgment of await acknowledgments.all()) {
        if (root) {
          assert.equal(sdkLoads, 0);
          assert.equal(await button("결제수단 등록 및 첫 결제하기").isEnabled(), false);
        }
        assert.equal(await acknowledgment.isChecked(), false);
        await acknowledgment.check();
      }
      if (root) assert.equal(await button("결제수단 등록 및 첫 결제하기").isEnabled(), true);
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
      if (root) {
        const [channelList] = await Promise.all([
          page.waitForResponse((r) => new URL(r.url()).pathname === "/api/whitelist-channels"),
          visit("/whitelist-channels"),
        ]);
        assert.equal(channelList.status(), 200);
        assert.equal(channelList.request().method(), "GET");
        await page.getByText("가오픈 중에는 채널 ID와 영상 주소를 내부에서만 확인합니다.").waitFor();
        await page.getByText("외부 Content ID 업체에 보내거나 등록하지 않습니다.").waitFor();
        await capture("channels");
        b2.internalChannelNotice = true;
      }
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
    if (root) {
      const channels = api.filter((entry) => entry.path.includes("/whitelist-channels"));
      assert.ok(channels.every((entry) => entry.method === "GET"));
    }
    if (lifecycle) {
      stage = "withdraw";
      await visit("/profile");
      await page.getByText("가오픈 회원 탈퇴", {exact:true}).click();
      await page.getByLabel("현재 비밀번호", {exact:true}).fill(password);
      assert.equal(await button("탈퇴 확정").isDisabled(),true);
      await page.getByLabel("가오픈 회원 탈퇴와 시험 정보 삭제를 확인했습니다.").check();
      const [withdrawal] = await Promise.all([page.waitForResponse(r => new URL(r.url()).pathname === "/api/users/me" && r.request().method() === "DELETE"),button("탈퇴 확정").click()]);
      assert.equal(withdrawal.ok(),true,"withdrawal status "+withdrawal.status());
      await page.waitForURL(origin+"/tracks");
      await fs.writeFile(path.join(run,"withdrawn-"+view),"withdrawn",{flag:"wx"});
      await waitMarker("erased-"+view);
      stage = "rejoin";
      await visit("/signup");
      await page.locator("#signup-nickname").fill(mobile?"MobileMember":"DesktopMember");
      await page.locator("#signup-email").fill(email);
      await page.locator("#signup-password").fill(password);
      await page.locator("#signup-password-confirm").fill(password);
      await page.locator("#signup-phone").fill(mobile?"01000000002":"01000000001");
      await page.locator("#signup-job").selectOption("ARTIST");
      for (const field of ["age-confirmed","terms-agreed","privacy-agreed"]) await page.locator("#signup-"+field).check();
      await page.locator("form button[type=submit]").click();
      await page.waitForURL(origin+"/email-verify");
      const freshLink = (await waitMarker("verify-"+view+".txt")).trim();
      assert.match(freshLink,/^\/email-verify\?token=[\da-f-]+$/i);
      await visit(freshLink);
      await page.getByRole("heading",{name:"인증 완료"}).waitFor();
      await visit("/login?returnTo=%2Ftracks");
      await page.locator("#login-email").fill(email);
      await page.locator("#login-password").fill(password);
      await page.locator("form button[type=submit]").click();
      await page.waitForURL(origin+"/tracks");
      const [empty] = await Promise.all([page.waitForResponse(r => new URL(r.url()).pathname === "/api/licenses/me"),visit("/licenses")]);
      assert.equal(empty.status(),200);
      assert.ok(!JSON.stringify(await empty.json()).includes(initial.uuid));
      b2.withdrawn = true;
      b2.rejoined = true;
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
          ...(root ? { b2 } : {}),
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
