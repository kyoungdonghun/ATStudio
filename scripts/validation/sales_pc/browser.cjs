// Synthetic child only. No command line, profile reuse, traces or URL-bearing diagnostics.
const { randomBytes } = require('node:crypto');
const readline = require('node:readline');
const origin = 'http://127.0.0.1:19413';
const marker = 'PC-TEST ats-pc-15-20261220';
const billing = '/api/payments/billing-agreements/';
const caps = '/api/utils/public-capabilities';
const checkout = '/subscriptions/checkout';
const ensure = value => { if (!value) throw Error(); };
const emit = item => process.stdout.write(JSON.stringify(item) + '\n');
let step = 'init';

async function run() {
  const input = readline.createInterface({input:process.stdin, terminal:false});
  const lines = input[Symbol.asyncIterator]();
  const read = async () => JSON.parse((await lines.next()).value);
  const start = await read();
  ensure(Object.keys(start).length === 1 && start.mode === 'synthetic');
  const { chromium } = require(process.env.PLAYWRIGHT_MODULE);
  step = 'chrome';
  const browser = await chromium.launch({
    channel:'chrome', headless:true, args:[
      '--disable-background-networking','--disable-component-update','--disable-sync',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
    ],
  });
  try {
    const ctx = await browser.newContext({serviceWorkers:'block',viewport:{width:1280,height:900}});
    const seen = new Map();
    let invalid = false, callback = '', prepared;
    await ctx.route('**/*', async route => {
      try {
        const request = route.request();
        const url = new URL(request.url());
        ensure(url.origin === origin && !url.username && !url.password);
        ensure(!await request.headerValue('referer') && !await request.headerValue('cookie'));
        const path = url.pathname;
        const count = (seen.get(path) ?? 0)+1;
        seen.set(path,count);
        if(path.startsWith('/api/')) ensure(await request.headerValue('x-atstudio-app-mode') === marker);
        if(request.method() === 'POST') {
          ensure(count === 1 && ['/api/users','/api/auth/login',billing+'prepare',billing+'consent',billing+'confirm'].includes(path));
          const body = request.postDataJSON();
          if(path === '/api/users') {
            ensure(body.nickname === 'Maildeadbeef' && body.phonePersonal === '010-0000-0015'
              && body.phoneCompany === null && body.job === 'EDITOR' && body.userType === 'INDIVIDUAL'
              && body.adultConfirmed === true && !('ageConfirmed' in body) && body.termsAgreed && body.privacyAgreed && body.marketingAgreed === false);
          }
          if(path === billing+'consent' || path === billing+'confirm')
            ensure(body.quoteId === prepared.purchaseQuote.quoteId && body.orderId === prepared.orderId);
          if(path === billing+'confirm')
            ensure(body.amount === 9900 && body.customerKey === prepared.checkout.customerKey
              && body.authKey === 'mock-pc-141' && seen.get(billing+'consent') === 1);
        } else ensure(request.method() === 'GET');
        if(path === checkout+'/success') {
          ensure(!callback && url.searchParams.get('authKey') === 'mock-pc-141');
          callback = url.href;
        }
        await route.continue();
      } catch {
        invalid = true;
        await route.abort().catch(()=>{});
      }
    });
    await ctx.addInitScript(({origin,checkout}) => {
      if (location.origin !== origin) return;
      let used = false;
      const check = ok => { if (!ok) throw Error(); };
      const factory = key => ({
        payment:({customerKey})=>({
          async requestBillingAuth({method,successUrl,failUrl}) {
            check(!used && key === 'test_ck_offline_stub' && method === 'CARD');
            used = true;
            const success = new URL(successUrl);
            const failure = new URL(failUrl);
            check(success.origin === origin && failure.origin === origin
              && success.pathname === checkout+'/success' && failure.pathname === checkout+'/fail'
              && success.search === failure.search && !success.hash && !failure.hash
              && /^\?orderId=ATS-BILL-\d{8}-[A-F0-9]{8}&amount=9900&purchase=1$/.test(success.search));
            success.searchParams.set('authKey','mock-pc-141');
            success.searchParams.set('customerKey',customerKey);
            location.assign(success.href);
          },
        }),
      });
      Object.defineProperty(window,'TossPayments',{value:factory});
    }, {origin,checkout});
    const page = await ctx.newPage();
    page.setDefaultTimeout(12000);
    const fromApp = async (path, action) => {
      const [response] = await Promise.all([page.waitForResponse(origin+path), action()]);
      ensure(response.ok() && response.headers()['x-atstudio-sales-mode'] === marker);
      return (await response.json()).data;
    };
    const button = name => page.getByRole('button',{name,exact:true});
    const heading = name => page.getByRole('heading',{name,exact:true}).waitFor();
    const email = 'offline.test.141@gmail.com';
    const password = 'Ab!3'+randomBytes(12).toString('hex');
    step = 'signup';
    const scope = await fromApp(caps,()=>page.goto(origin+'/signup'));
    ensure(scope.sales.clientKey === 'test_ck_offline_stub' && scope.sales.ownerId === 3);
    await page.locator('#signup-email').fill(email);
    for(const selector of ['#signup-password','#signup-password-confirm'])
      await page.locator(selector).fill(password);
    for(const id of ['adult-confirmed','terms-agreed','privacy-agreed'])
      await page.locator('#signup-'+id).check();
    ensure(await page.locator('#signup-marketing-agreed').isDisabled());
    step = 'register';
    await button('가입하기').click();
    await page.waitForURL(origin+'/email-verify');
    ensure(!invalid);
    emit({stage:'verify'});
    step = 'verification';
    const item = await read();
    ensure(Object.keys(item).length === 1 && /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(item.token));
    await page.goto(origin+'/email-verify?token='+item.token);
    await button('메일 인증').waitFor();
    await page.waitForURL(origin+'/email-verify');
    ensure(!seen.has('/api/auth/verify-email'));
    await button('메일 인증').click();
    await heading('인증 완료');
    step = 'login';
    await page.getByRole('link',{name:'로그인하러 가기',exact:true}).click();
    await page.locator('#login-email').fill(email);
    await page.locator('#login-password').fill(password);
    await button('로그인').click();
    const link = page.getByRole('link',{name:'개인 STANDARD 월 9,900원 시험',exact:true});
    await link.waitFor();
    step = 'quote';
    prepared = await fromApp(billing+'prepare',()=>link.click());
    ensure(prepared.amount === 9900 && prepared.subscriptionId === 1 && prepared.billingCycle === 'MONTHLY'
      && prepared.purchaseQuote && prepared.checkout.clientKey === 'test_ck_offline_stub');
    const pay = button('결제수단 등록 및 첫 결제하기');
    await pay.waitFor();
    const checks = page.locator('fieldset input[type=checkbox]');
    ensure(prepared && await checks.count() === 6 && await pay.isDisabled());
    for(let i=0;i<6;i++) await checks.nth(i).check();
    step = 'approval';
    await pay.click();
    await heading('TEST 결제 확인 완료');
    ensure(callback && !/[?&](?:customerKey|authKey)=/.test(page.url()));
    step = 'replay';
    // Only in this synthetic browser. A consumed quote must stop even a same-tab replay.
    const replay = callback;
    callback = '';
    await page.goto(replay);
    await page.getByText('자동결제 인증 정보가 올바르지 않습니다.',{exact:true}).waitFor();
    ensure(!invalid && callback === replay && (await ctx.cookies()).length === 0);
    ensure(await page.evaluate(()=>!localStorage.length && Object.keys(sessionStorage)
      .every(k=>k.startsWith('atstudio.pc.ats-pc-15-20261220.'))));
    for(const path of ['/api/users','/api/auth/verify-email','/api/auth/login',billing+'prepare',
      billing+'consent',billing+'confirm',billing+'me','/api/user-subscriptions/me',
      '/api/payments/orders/'+prepared.orderId+'/outcome']) ensure(seen.get(path) === 1);
    await ctx.close();
  } finally {
    input.close();
    await browser.close();
  }
}

run().then(()=>emit({stage:'complete'})).catch(()=>{
  emit({stage:'failed',step});
  process.exitCode=1;
  process.stdin.destroy();
});
