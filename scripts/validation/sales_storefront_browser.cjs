// Child of the isolated storefront runner. No user data or secrets on stdout.
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const readline = require('node:readline');
const crypto = require('node:crypto');
const fs = require('node:fs/promises');
const origin = 'http://127.0.0.1:18084';

const billing = '/api/payments/billing-agreements/';
const outcomePath = /^\/api\/payments\/orders\/[A-Za-z0-9_-]{1,128}\/outcome$/;
const email = 'buyer@example.invalid';
let stage = 'init';
const step = name => { stage = name; console.log('STEP ' + name); };
class CheckFailure extends Error {}
const ensure = value => { if (!value) throw new CheckFailure(); };
async function main() {
  const input = readline.createInterface({input:process.stdin,terminal:false});
  const lines = input[Symbol.asyncIterator]();
  const read = async () => JSON.parse((await lines.next()).value);
  const [password, seeded, sha, scenario, legacy, pricing] = await read();
  const repriced = ['annual-reprice','monthly-reprice'].includes(scenario);
  const cancelled = scenario==='annual-cancelled';
  const retry = ['monthly-retry','annual-retry'].includes(scenario);
  let retryExpired=false;
  const revision = ['monthly-revision','annual-revision'].includes(scenario);
  const decision = revision || ['monthly-decision','annual-decision'].includes(scenario);
  const renewal = ['monthly-renew','annual-renew'].includes(scenario);
  const control = ['monthly-resume','annual-resume'].includes(scenario);
  const withdrawal = scenario==='monthly-withdrawal' && pricing && !legacy;
  const self = '/api/user-subscriptions/me';
  const writes = [];
  ensure(!(decision||retry||renewal||control) || pricing && !legacy);
  let decisionPath, decisionWrites = 0;
  const decisionHistory = [];
  const versioned = decision || cancelled || ['annual-version','monthly-version'].includes(scenario);
  const annual = scenario==='annual-resume' || scenario==='annual-renew' || scenario==='annual-retry' || scenario==='annual-revision' || scenario==='annual-decision' || cancelled || ['annual','annual-mobile','annual-race','annual-provider','annual-reprice','annual-version'].includes(scenario);
  const estimateAnnual = scenario==='annual' || scenario==='annual-reprice' || scenario==='annual-version';
  const provider = ['provider','annual-provider'].includes(scenario);
  const race = ['race','annual-race'].includes(scenario);
  const amount = annual ? 99000 : 9900;
  const mode = pricing ? 'STOREFRONT ats-local-18-20261220' : legacy ? 'STOREFRONT ats-local-15r-20261220' : 'STOREFRONT ats-local-16-20261220';
  ensure(withdrawal || ((annual || repriced || versioned || retry || renewal || control) && !legacy) || ['mail','lost','race','provider','mobile'].includes(scenario));
  const mobile = scenario==='mobile' || scenario==='annual-mobile';
  const browserLoss = scenario==='lost'||race;
  const upstream=[];
  const browser = await chromium.launch({channel:'chrome', headless:true,
    args:['--disable-background-networking','--disable-sync','--disable-component-update']});
  let invalid = 0, verified = 0, commits = 0, receipts = 0, orders = 0, consents = 0;
  const errorChecks = [];
  const session = async () => {
    const ctx = await browser.newContext({serviceWorkers:'block',isMobile:mobile,hasTouch:mobile,
      viewport:mobile?{width:390,height:844}:{width:1440,height:960}});
    await ctx.route('**/*', async route => {
      const request = route.request();
      const url = new URL(request.url());
      if (url.origin !== origin || url.username || url.password ||
          (await request.headerValue('referer'))?.includes('token=')) {
        invalid++;
        return route.abort();
      }
      const path = url.pathname;
      if (request.method()==='POST' && path.startsWith('/api/user-subscriptions/me/price-changes/')) {
        if (path!==decisionPath || ++decisionWrites>(retry?2:3)) {
          invalid++;
          return route.abort();
        }
      }
      if ((path===self && request.method()==='DELETE') || (path===self+'/reactivate' && request.method()==='POST')) {
        writes.push(request.method());
        if (!control || writes.length>2) return route.abort();
      }
      if (path === '/api/auth/verify-email') verified++;
      if (path === '/api/payments/billing-agreements/confirm') {
        commits++;
        if (!legacy && ['annual','mail'].includes(scenario)) {
          const payload=request.postDataJSON();
          ensure(payload.amount===amount && payload.quoteId && consents===1 && commits===1);
          const rejected=await route.fetch({postData:{...payload,amount:annual?9900:99000},
            maxRedirects:0,maxRetries:0});
          try {
            console.log('STATUS cross-cycle '+rejected.status());
            ensure(rejected.status()===400 && rejected.headers()['x-atstudio-sales-mode']===mode);
          } finally { await rejected.dispose(); }
        }
        if (browserLoss) {
          if (commits !== 1) return route.abort();
          try {
            const results=await Promise.all(Array.from({length:race?2:1},
              ()=>route.fetch({maxRedirects:0,maxRetries:0})));
            for (const result of results) {
              ensure(result.headers()['x-atstudio-sales-mode']===mode);
              upstream.push(result.status());
              await result.dispose();
            }
          } catch { invalid++; }
          return route.abort('failed');
        }
      }
      if (path === '/api/payments/billing-agreements/prepare') orders++;
      if (path === '/api/payments/billing-agreements/consent') consents++;
      if (path === '/api/tracks/1/download') receipts++;
      return route.continue();
    });
    const page = await ctx.newPage();
    page.setDefaultTimeout(13000);
    page.on('pageerror', () => { invalid++; console.log('STATUS pageerror'); });
    page.on('response', r => {
      const path = new URL(r.url()).pathname;
      if (r.status() >= 400) {
        const safe = path==='/api/user-subscriptions/me' ? 'subscription'
          : path===billing+'confirm' ? 'confirmation'
          : /^\/api\/licenses\/\d+$/.test(path) ? 'license' : 'resource';
        console.log('STATUS ' + r.status() + ' ' + safe);
        if (path === '/api/user-subscriptions/me' && r.status() === 403) {
          if (retryExpired) {
            errorChecks.push(r.body().then(body=>body.length===0 && r.headers()['x-atstudio-sales-mode']===mode,
              ()=>false));
            return;
          }
          const at=stage;
          errorChecks.push(r.json().then(body=>{
            const ok=body.errorCode==='NO_ACTIVE_SUBSCRIPTION';
            if (!ok) console.log('STATUS wrong-subscription-code '+at);
            return ok;
          }).catch(()=>{
            console.log('STATUS unreadable-subscription '+at);
            return false;
          }));
        } else if (provider && path===billing+'confirm' && r.status()===400) {
          if (r.headers()['x-atstudio-sales-mode']!==mode) invalid++;
        } else if (!(stage==='ownership-direct' && /^\/api\/licenses\/\d+$/.test(path) && r.status()===404)) invalid++;
      }
    });
    return page;
  };
  let page;
  const visit = path => page.goto(origin+path);
  const menu = async (path, destination=path) => {
    const before = await page.evaluate(()=>performance.timeOrigin);
    let root=page;
    if (mobile && !['/tracks/1','/signup'].includes(path)) {
      await button('메뉴 열기').click();
      root=page.locator('#header-mobile-menu');
    }
    await root.locator('a[href="'+path+'"]:visible').first().click();
    await page.waitForURL(url=>url.origin===origin && url.pathname===destination);
    await page.waitForLoadState('networkidle');
    ensure(await page.evaluate(()=>performance.timeOrigin)===before);
  };
  const button = name => page.getByRole('button',{name,exact:true});
  // Replay only bounded local checks, with the session used by this page.
  // A relay-only denial lacks the version header and must never pass as an application denial.
  let authorization;
  const api = async (path, expected, data) => {
    ensure(/^\/api\/[a-zA-Z0-9_/-]+$/.test(path) && /^Bearer \S+$/.test(authorization));
    const headers={'X-ATStudio-App-Mode':mode, Authorization:authorization};
    if (data) {
      ensure(((decision||retry) && decisionPath && path===decisionPath) || [billing+'prepare',billing+'confirm',billing+'consent'].includes(path) ||
        (estimateAnnual && /^\/api\/admin\/payments\/refund-preview\/[1-9]\d*\/annual$/.test(path)));
      headers.Origin = origin;
      if (path===billing+'prepare') headers['Idempotency-Key']=crypto.randomUUID();
    }
    const response=await page.request.fetch(origin+path,{
      method:data?'POST':'GET',headers,data,maxRedirects:0,maxRetries:0,timeout:13000,
    });
    try {
      if (response.status()!==expected) console.log('STATUS expected '+expected+' received '+response.status());
      ensure(response.status()===expected && response.headers()['x-atstudio-sales-mode']===mode);
      if (expected===200) return await response.json();
    } finally { await response.dispose(); }
  };
  const login = async (address,pass,sameTab=false) => {
    if (sameTab) await menu('/login');
    else await visit('/login?returnTo=%2Ftracks');
    await page.locator('#login-email').fill(address);
    await page.locator('#login-password').fill(pass);
    const [me]=await Promise.all([
      page.waitForResponse(r=>new URL(r.url()).pathname==='/api/users/me' && r.status()===200),
      page.locator('form button[type=submit]').click(),
    ]);
    authorization=await me.request().headerValue('authorization');
    ensure(/^Bearer \S+$/.test(authorization));
    await page.waitForURL(url=>url.pathname === (sameTab?'/':'/tracks'));
    await page.waitForLoadState('networkidle');
  };
  const memberStatus = cancelled ? /자동 갱신 해지 · 만료일/ : /이용 중 · 만료일/;
  const profileManagement = async () => {
    step('profile-management');
    await menu('/profile');
    await button('구독 관리').click();
    await page.waitForURL(u=>u.pathname==='/profile' && u.searchParams.get('tab')==='subscription');
    await button('구독 관리').nth(1).click();
    await page.waitForURL(u=>u.pathname==='/subscriptions/manage');
    await page.getByText(memberStatus).waitFor();
  };
  const plan={subscriptionId:1,billingCycle:annual?'YEARLY':'MONTHLY',purpose:'SUBSCRIBE'};
  const nonBuyer = async () => {
    step('nonbuyer-download');
    await api('/api/tracks/1/download',403);
    step('nonbuyer-prepare');
    await api(billing+'prepare',403,plan);
  };
  const emptyHistory = async () => {
    for (const [name,path] of [['empty-history','/api/downloads/history'],
      ['empty-ids','/api/downloads/history/track-ids'],['empty-licenses','/api/licenses/me']]) {
      step(name);
      const body=await api(path,200);
      ensure(Array.isArray(body.dataList) && body.dataList.length===0);
    }
  };
  const download = async label => {
    const [file] = await Promise.all([page.waitForEvent('download'),button(label).click()]);
    try {
      const bytes = await fs.readFile(await file.path());
      ensure(crypto.createHash('sha256').update(bytes).digest('hex') === sha);
    } finally { await file.delete(); }
  };
  try {
    page = await session();
    step('signup');
    if (mobile) {
      await visit('/login');
      await menu('/signup');
    } else await visit('/signup');
    for(const [id,value] of Object.entries({nickname:'Buyer14',email,password,'password-confirm':password,phone:'01000000014'})){
      await page.locator('#signup-'+id).fill(value);
    }
    await page.locator('#signup-job').selectOption('EDITOR');
    for(const id of ['terms-agreed','privacy-agreed','adult-confirmed']) await page.locator('#signup-'+id).check();
    await page.locator('form button[type=submit]').click();
    await page.waitForURL(origin+'/email-verify');
    step('verify');
    console.log('TOKEN');
    const token = await read();
    await visit('/email-verify?token='+encodeURIComponent(token));
    await button('메일 인증').waitFor();
    ensure(verified===0 && !page.url().includes(token));
    await button('메일 인증').click();
    await page.getByRole('heading',{name:'인증 완료'}).waitFor();
    ensure(verified===1);
    step('login');
    await login(email,password);
    if (provider) {
      step('plan-boundary');
      for (const change of [{subscriptionId:2},...(legacy?[{billingCycle:'YEARLY'}]:[]),{purpose:'BILLING_AGREEMENT'}]) {
        await api(billing+'prepare',403,{...plan,...change});
      }
    }
    step('plan');
    await menu('/subscriptions');
    await button('연간 결제 선택됨').waitFor();
    if (!annual) {
      await button('연간 결제 선택됨').click();
      await button('월간 결제 선택됨').waitFor();
    }
    const [prepared]=await Promise.all([
      page.waitForResponse(r=>new URL(r.url()).pathname===billing+'prepare'),
      button('시작하기').first().click(),
    ]);
    ensure(prepared.status()===201);
    const offer=(await prepared.json()).data;
    ensure(offer.subscriptionId===1 && offer.billingCycle===plan.billingCycle && offer.amount===amount &&
      offer.purchaseQuote.nextAmount===amount && offer.purchaseQuote.monthlyListPrice===9900);
    await page.waitForURL(u=>u.pathname==='/subscriptions/checkout' && u.searchParams.get('planId')==='1');
    step('consent');
    const boxes = page.getByRole('checkbox');
    await boxes.nth(5).waitFor();
    const pay = button('결제수단 등록 및 첫 결제하기');
    ensure(await boxes.count()===6);
    if (provider) {
      step('pre-consent-boundary');
      const quote={orderId:offer.orderId,quoteId:offer.purchaseQuote.quoteId};
      const confirm={...quote,authKey:'mock-journey-14',customerKey:offer.checkout.customerKey,amount:offer.amount};
      for (const change of [{amount:1},{authKey:'invalid'},{quoteId:undefined}]) {
        await api(billing+'confirm',403,{...confirm,...change});
      }
      await api(billing+'consent',400,{...quote,confirmations:[true,true,true,true,false],renewalAccepted:true});
      await api(billing+'confirm',400,confirm);
      console.log('PRECHECK');
      ensure((await read())===true);
    }
    for (const box of await boxes.all()) {
      ensure(await pay.isDisabled() && !await box.isChecked() && !commits && !consents);
      await box.check();
    }
    step('approval');
    if (provider) {
      const waitOutcome = () => page.waitForResponse(r=>new URL(r.url()).pathname==='/api/payments/orders/'+offer.orderId+'/outcome');
      const pending = async response => {
        ensure(response.status()===200 && (await response.json()).data.orderStatus==='PENDING_PROVIDER_CONFIRMATION');
        await page.getByRole('alert').filter({hasText:/작업을 다시 실행하지 말고/}).waitFor();
        await button('상태 다시 확인').waitFor();
      };
      const [failure,outcome] = await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname===billing+'confirm'),
        waitOutcome(),pay.click(),
      ]);
      ensure(failure.status()===400);
      await pending(outcome);
      step('pending-provider');
      const [again]=await Promise.all([waitOutcome(),button('상태 다시 확인').click()]);
      await pending(again);
      await page.waitForLoadState('networkidle');
      await api('/api/tracks/1/download',403);
      await emptyHistory();
      ensure((await Promise.all(errorChecks)).every(Boolean));
      ensure(!invalid && commits===1 && orders===1 && consents===1 && !receipts && verified===1);
      await page.context().close();
      return;
    }
    if (browserLoss) {
      const [outcome]=await Promise.all([page.waitForResponse(r=>
        outcomePath.test(new URL(r.url()).pathname)),pay.click()]);
      console.log('STATUS upstream '+upstream.join(' '));
      ensure(outcome.status()===200 && (await outcome.json()).data.orderStatus==='DONE'
        && new URL(outcome.url()).pathname==='/api/payments/orders/'+offer.orderId+'/outcome'
        && upstream.length===(race?2:1)
        && upstream.includes(200) && upstream.every(n=>[200,400,409].includes(n)));
      step('recovered');
      await page.waitForURL(u=>u.pathname==='/subscriptions/manage');
      await page.getByText(/이용 중 · 만료일/).waitFor();
      if (scenario==='lost') await profileManagement();
      await page.waitForLoadState('networkidle');
      ensure((await Promise.all(errorChecks)).every(Boolean));
      ensure(!invalid && commits===1 && orders===1 && consents===1 && !receipts && verified===1);
      await page.context().close();
      return;
    }
    const [response] = await Promise.all([page.waitForResponse(r=>new URL(r.url()).pathname==='/api/payments/billing-agreements/confirm'),pay.click()]);
    ensure(response.status()===200);
    const order=(await response.json()).data;
    ensure(order.orderId===offer.orderId && order.orderStatus==='DONE' && order.agreementStatus==='ACTIVE');
    await page.waitForURL(u=>['/subscriptions/manage','/subscriptions'].includes(u.pathname));
    step('subscription');
    await page.getByText(/이용 중 · 만료일/).waitFor();
    await page.waitForLoadState('networkidle');
    await page.getByText(annual?/· 연간$/:/· 월간$/).first().waitFor();
    if (retry) {
      step('retry-offer');
      console.log('RETRY_OFFER');
      ensure((await read())===true);
      const changes='/api/user-subscriptions/me/price-changes';
      const panel=page.getByRole('region',{name:'구독 요금 변경'});
      const readOffer=async()=>{
        const rows=(await api(changes,200)).dataList;
        ensure(rows.length===1 && Number.isSafeInteger(rows[0].id) && rows[0].id>0 &&
          rows[0].cycle===plan.billingCycle && rows[0].previousAmount===amount &&
          rows[0].newAmount===(annual?119000:11900) && rows[0].plan==='STANDARD');
        return rows[0];
      };
      const choose=async(name,choice,version)=>{
        const [res]=await Promise.all([
          page.waitForResponse(r=>new URL(r.url()).pathname===decisionPath && r.request().method()==='POST'),
          panel.getByRole('button',{name,exact:true}).click()
        ]);
        const sent=res.request().postDataJSON();
        ensure(res.status()===200 && res.headers()['x-atstudio-sales-mode']===mode &&
          sent.choice===choice && sent.decisionVersion===version && Object.keys(sent).length===2);
        const saved=(await res.json()).data;
        ensure(saved.id===target.id && saved.decision===choice && saved.cycle===target.cycle &&
          Number.isSafeInteger(saved.decisionVersion) && saved.decisionVersion>version);
        decisionHistory.push([saved.id,saved.decisionVersion,choice]);
        return saved.decisionVersion;
      };
      await visit('/subscriptions/manage');
      await panel.getByText('나의 선택 · 미동의',{exact:true}).waitFor();
      const target=await readOffer();
      ensure(target.canAccept && target.decisionVersion===0 && target.decision===null);
      decisionPath=changes+'/'+target.id+'/decision';
      step('retry-accept-before-expiry');
      const accepted=await choose('변경 요금에 동의','ACCEPT',0);
      await panel.getByText('나의 선택 · 동의함',{exact:true}).waitFor();
      await page.waitForLoadState('networkidle');
      console.log('RETRY_DUE');
      const due=await read();
      retryExpired=true;
      const afterExpiry=async(label,choice,version)=>{
        const [me]=await Promise.all([
          page.waitForResponse(r=>new URL(r.url()).pathname==='/api/user-subscriptions/me'),
          page.reload({waitUntil:'networkidle'})
        ]);
        ensure(me.status()===403 && me.headers()['x-atstudio-sales-mode']===mode);
        await page.getByText('현재 유효한 이용권을 확인할 수 없습니다.',{exact:true}).waitFor();
        await panel.getByText('나의 선택 · '+label,{exact:true}).waitFor();
        const current=await readOffer();
        ensure(current.id===target.id && current.effectiveOn===due && current.canAccept===false &&
          current.decision===choice && current.decisionVersion===version &&
          (await panel.innerText()).includes('재시도 기간에는 기존 동의만 철회할 수 있습니다.') &&
          await panel.getByRole('button').count()===(choice==='ACCEPT'?1:0));
        await api('/api/tracks/1/download',403);
      };
      step('retry-expired-withdraw-only');
      await afterExpiry('동의함','ACCEPT',accepted);
      const withdrawn=await choose('동의 철회','WITHDRAW',accepted);
      await panel.getByText('나의 선택 · 철회함',{exact:true}).waitFor();
      step('retry-withdraw-persisted');
      await afterExpiry('철회함','WITHDRAW',withdrawn);
      await api(decisionPath,400,{choice:'ACCEPT',decisionVersion:withdrawn});
      await api(decisionPath,400,{choice:'DECLINE',decisionVersion:withdrawn});
      await emptyHistory();
      console.log('RETRY_HISTORY');
      ensure(JSON.stringify(await read())===JSON.stringify(decisionHistory.map(row=>row.map(String))));
      await page.context().close();
      ensure((await Promise.all(errorChecks)).every(Boolean));
      ensure(!invalid && commits===1 && orders===1 && consents===1 && receipts===0 &&
        verified===1 && decisionWrites===2);
      return;
    }
    const checkQuota = async () => {
      const quota=(await api('/api/utils/download-count',200)).data;
      ensure(quota.todayDownloads===1 && quota.remaining===4);
    };
    if (versioned) {
      step('delivery-before-version');
      await menu('/tracks');
      await menu('/tracks/1');
      await download('다운로드');
      await checkQuota();
      await visit('/subscriptions/manage');
      await page.getByText(/이용 중 · 만료일/).waitFor();
      await page.waitForLoadState('networkidle');
    }
    if (repriced || versioned) {
      step('member-reprice');
      console.log(versioned?'MEMBER_VERSION':'MEMBER_REPRICE');
      ensure((await read())===true);
      step('member-reload');
      const [subscription]=await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname==='/api/user-subscriptions/me' && r.status()===200),
        page.reload({waitUntil:'networkidle'}),
      ]);
      const current=(await subscription.json()).data;
      ensure(current.billingCycle===plan.billingCycle && current.status===(cancelled?'CANCELLED':'ACTIVE') &&
        current.expiresAt===offer.expectedNextBillingDate && current.subscription.id===1);
      const sub=current.subscription;
      if (decision) {
        step('pricing-offer');
        ensure(sub.priceMonthly===(revision&&!annual?11900:9900) && sub.priceYearly===(revision&&annual?119000:99000));
        const changes='/api/user-subscriptions/me/price-changes';
        const offers=(await api(changes,200)).dataList;
        ensure(offers.length===(revision?2:1));
        const offer=offers.at(-1), prior=revision?offers[0]:null;
        const firstAmount=annual?119000:11900;
        const date=days=>new Date(Date.now()+9*3600_000+days*86400_000).toISOString().slice(0,10);
        const regions=page.getByRole('region',{name:'구독 요금 변경'});
        const dated=row=>regions.filter({hasText:row.effectiveOn});
        const priorIntact=async rows=>{
          ensure(rows.length===offers.length);
          if (prior) {
            const old=rows[0];
            ensure(old.id===prior.id && old.decisionVersion===prior.decisionVersion && old.decision==='ACCEPT' &&
              old.effectiveOn===date(0) && !old.canAccept && old.cycle===plan.billingCycle &&
              old.previousAmount===amount && old.newAmount===firstAmount && old.plan==='STANDARD');
            await dated(old).getByText('나의 선택 · 동의함',{exact:true}).waitFor();
          }
        };
        if (prior) {
          ensure(Number.isSafeInteger(prior.id) && prior.id>0 && prior.id!==offer.id &&
            Number.isSafeInteger(prior.decisionVersion) && prior.decisionVersion>0);
          decisionHistory.push([prior.id,prior.decisionVersion,'ACCEPT']);
        }
        await priorIntact(offers);
        ensure(Number.isSafeInteger(offer.id) && offer.id>0 && offer.canAccept && !offer.decision &&
          offer.effectiveOn===date(1) && offer.decisionVersion===0 &&
          offer.cycle===plan.billingCycle && offer.previousAmount===(revision?firstAmount:amount) &&
          offer.newAmount===(revision?(annual?139000:13900):firstAmount) && offer.plan==='STANDARD');
        decisionPath=changes+'/'+offer.id+'/decision';
        const panel=dated(offer);
        const status=label=>panel.getByText('나의 선택 · '+label,{exact:true}).waitFor();
        await status('미동의');
        const displayed=(await panel.innerText()).replace(/,/g,'');
        ensure(await regions.count()===offers.length && displayed.includes(offer.previousAmount+'원') &&
          displayed.includes(offer.newAmount+'원'));
        let version=offer.decisionVersion;
        for (const [name,choice,label] of [['동의하지 않음','DECLINE','거절함'],
          ['변경 요금에 동의','ACCEPT','동의함'],['동의 철회','WITHDRAW','철회함']]) {
          step('pricing-'+choice);
          const [res]=await Promise.all([
            page.waitForResponse(r=>new URL(r.url()).pathname===decisionPath && r.request().method()==='POST'),
            panel.getByRole('button',{name,exact:true}).click()
          ]);
          const sent=res.request().postDataJSON();
          ensure(res.status()===200 && res.headers()['x-atstudio-sales-mode']===mode &&
            sent.choice===choice && sent.decisionVersion===version && Object.keys(sent).length===2);
          const saved=(await res.json()).data;
          ensure(saved.id===offer.id && saved.decision===choice && saved.cycle===offer.cycle &&
            Number.isSafeInteger(saved.decisionVersion) && saved.decisionVersion>version &&
            saved.newAmount===offer.newAmount && saved.effectiveOn===offer.effectiveOn);
          version=saved.decisionVersion;
          decisionHistory.push([offer.id,version,choice]);
          await status(label);
          await page.reload({waitUntil:'networkidle'});
          await status(label);
          const rows=(await api(changes,200)).dataList;
          await priorIntact(rows);
          const latest=rows.at(-1);
          ensure(latest.id===offer.id && latest.decisionVersion===version && latest.decision===choice);
          await checkQuota();
        }
        step('pricing-stale-decision');
        await api(decisionPath,400,{choice:'ACCEPT',decisionVersion:0});
        const after=(await api(changes,200)).dataList;
        await priorIntact(after);
        ensure(after.at(-1).decision==='WITHDRAW' && after.at(-1).decisionVersion===version && decisionWrites===3);
      } else if (versioned) {
        const version=annual?sub.yearlyPriceVersion:sub.monthlyPriceVersion;
        ensure(Number.isSafeInteger(version) && version>0 &&
          sub.priceMonthly===(annual?9900:11900) && sub.priceYearly===(annual?119000:99000));
        await checkQuota();
      } else {
        ensure(sub.priceMonthly===12900 && sub.priceYearly===129000);
      }
      await page.getByText(memberStatus).waitFor();
      await page.getByText(annual?/· 연간$/:/· 월간$/).first().waitFor();
      await profileManagement();
      step('member-new-order-denied');
      await api(billing+'prepare',403,plan);
    }
    if (mobile) await profileManagement();
    if (!versioned) {
      step('download');
      await menu('/tracks');
      await menu('/tracks/1');
      await download('다운로드');
    }
    step('history');
    await menu('/downloads');
    await download('Demo 재다운로드');
    if (versioned) await checkQuota();
    step('license');
    console.log('PROOF');
    if (decision) {
      const db=await read();
      ensure(JSON.stringify(db)===JSON.stringify(decisionHistory.map(row=>row.map(String))));
    }
    const [orderId,code,licenseId,userId,paymentId,starts,ends]=await read();
    ensure(orderId===order.orderId && code && licenseId && userId && /^[1-9]\d*$/.test(paymentId)
      && starts && ends===offer.expectedNextBillingDate);
    await menu('/licenses');
    await page.getByRole('link',{name:'상세',exact:true}).click();
    step('license-code');
    await page.getByText(code,{exact:true}).first().waitFor();
    step('license-period');
    const period = page.locator('details').filter({hasText:orderId});
    await period.locator('summary').waitFor();
    ensure((await period.locator('summary').innerText()).includes(starts+' ~ '+ends));
    if (!(await period.evaluate(d=>d.open))) await period.locator('summary').click();
    step('license-evidence');
    await page.getByText('주문 번호 · '+orderId).waitFor();
    await page.getByText('SHA-256 · '+sha).waitFor();
    const questions='/api/questions';
    const message='회원 탈퇴를 요청합니다. 미사용 기간과 환불 가능 여부를 확인한 뒤 처리해 주세요.';
    const reply='WI127 review pending';
    let ticket;
    if (withdrawal) {
      for (const duplicate of [false,true]) {
        step(duplicate?'withdrawal-repeat':'withdrawal-request');
        await menu('/profile');
        await page.locator('summary').filter({hasText:'회원 탈퇴 요청'}).click();
        await page.getByRole('checkbox',{name:'탈퇴 요청을 비공개로 접수하는 데 동의합니다.'}).check();
        const [created]=await Promise.all([
          page.waitForResponse(r=>new URL(r.url()).pathname===questions && r.request().method()==='POST'),
          button('탈퇴 요청 접수').click(),
        ]);
        ensure(created.status()===201 && created.headers()['x-atstudio-sales-mode']===mode);
        const data=(await created.json()).data;
        ensure(Number.isSafeInteger(data.id) && data.id>0 && data.status==='OPEN' &&
          data.isPublic===false && data.category==='PRIVACY_DELETION' && data.content===message &&
          data.title==='회원 탈퇴 요청' && (!duplicate || data.id===ticket));
        ticket=data.id;
        await page.getByRole('link',{name:'비공개 접수 내역 #'+ticket,exact:true}).click();
        await page.waitForURL(origin+'/questions/'+ticket);
        await page.getByText(message,{exact:true}).waitFor();
      }
      ensure((await api(questions,200)).dataList.filter(q=>q.id===ticket).length===1);
      ensure((await api('/api/payments/orders/'+orderId+'/outcome',200)).data.orderStatus==='DONE');
    }
    if (control) {
      const before=(await api(self,200)).data;
      for (const resume of [false,true]) {
        step(resume?'reactivate':'self-cancel');
        await visit('/subscriptions/manage');
        await button(resume?'자동 갱신 재개':'자동 갱신 해지').click();
        const path=resume?self+'/reactivate':self;
        const [response]=await Promise.all([
          page.waitForResponse(r=>new URL(r.url()).pathname===path && r.request().method()===(resume?'POST':'DELETE')),
          button(resume?'재개 확정':'해지 확정').click(),
        ]);
        ensure(response.status()===(resume?200:204) && response.headers()['x-atstudio-sales-mode']===mode);
        const label=resume?memberStatus:/자동 갱신 해지 · 만료일/;
        await page.getByText(label).waitFor();
        await page.reload({waitUntil:'networkidle'});
        await page.getByText(label).waitFor();
        const after=(await api(self,200)).data;
        ensure(after.status===(resume?'ACTIVE':'CANCELLED') && after.expiresAt===ends &&
          ['id','startedAt','expiresAt','billingCycle'].every(k=>after[k]===before[k]));
        ensure(writes.join(',')===(resume?'DELETE,POST':'DELETE'));
        step(resume?'resumed-redownload':'cancelled-redownload');
        await menu('/downloads');
        await download('Demo 재다운로드');
        await checkQuota();
        await menu('/licenses');
        await page.getByRole('link',{name:'상세',exact:true}).click();
        await page.getByText(code,{exact:true}).first().waitFor();
        ensure(new URL(page.url()).pathname==='/licenses/'+licenseId && await page.locator('details').count()===1);
        ensure((await period.locator('summary').innerText()).includes(starts+' ~ '+ends));
        console.log(after.status);
        ensure(await read());
      }
    }
    if (renewal) {
      step('renew-once');
      console.log('RENEW');
      const periods = await read();
      ensure(periods.length===2 && periods[0][0]===orderId && periods[1][0]!==orderId);
      step('renewed-redownload');
      await menu('/downloads');
      await download('Demo 재다운로드');
      await checkQuota();
      step('renewed-license');
      await menu('/licenses');
      await page.getByRole('link',{name:'상세',exact:true}).click();
      await page.getByText(code,{exact:true}).first().waitFor();
      ensure(new URL(page.url()).pathname==='/licenses/'+licenseId && await page.locator('details').count()===2);
      for (const [id,start,end] of periods) {
        const item=page.locator('details').filter({hasText:id});
        const summary=item.locator('summary');
        const label=await summary.innerText();
        ensure(label.includes(start+' ~ '+end) && label.includes('다른 이용권으로 교체됨')===(id===orderId));
        if (!(await item.evaluate(d=>d.open))) await summary.click();
        await item.getByText('주문 번호 · '+id).waitFor();
        await item.getByText('SHA-256 · '+sha).waitFor();
      }
    }
    const preview='/api/admin/payments/refund-preview/'+paymentId+'/annual';
    const review={caseRef:'Stage16',evidenceRef:'Synthetic16',usedExtras:0,noSubsequentUseConfirmed:true,
      receivedKst:new Date(Date.now()+9*3600_000).toISOString().slice(0,19)};
    const verifyPreview = quote => ensure(quote.start===starts && quote.received===review.receivedKst.slice(0,10)
      && quote.paid===99000 && quote.monthly===9900 && quote.months===0 && quote.amount===99000
      && quote.usedExtras===0 && quote.alreadyReturned===0);
    if (estimateAnnual) {
      step('member-preview-denial');
      await api(preview,403,review);
    }
    if (mobile) {
      step('logout');
      const before = await page.evaluate(()=>performance.timeOrigin);
      const buyerAuthorization = authorization;
      await button('메뉴 열기').click();
      const [logout]=await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname==='/api/auth/logout'),
        button('로그아웃').click(),
      ]);
      ensure(logout.status()===204 && logout.headers()['x-atstudio-sales-mode']===mode);
      await page.waitForURL(u=>u.pathname==='/');
      step('same-tab-login');
      await login('user@example.invalid',seeded,true);
      ensure(authorization!==buyerAuthorization && await page.evaluate(()=>performance.timeOrigin)===before);
      step('non-subscriber-downloads');
      // SubscriberRoute sends inactive members to the plans, before history mounts.
      const [inactive]=await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname==='/api/user-subscriptions/me'),
        menu('/downloads','/subscriptions'),
      ]);
      ensure(inactive.status()===403 && inactive.headers()['x-atstudio-sales-mode']===mode &&
        (await inactive.json()).errorCode==='NO_ACTIVE_SUBSCRIPTION');
      await page.getByRole('group',{name:'구독 플랜 대상 선택'}).waitFor();
      const visible=await page.locator('body').innerText();
      ensure(!['Buyer14',email,code,orderId,sha].some(value=>visible.includes(value)));
      ensure(await page.getByRole('button',{name:/재다운로드/}).count()===0 && receipts===2);
      step('same-tab-licenses');
    } else {
      await page.context().close();
      step('other');
      page = await session();
      await login('user@example.invalid',seeded);
    }
    await menu('/licenses');
    await page.getByText(/보유한 라이선스가 없습니다/).waitFor();
    ensure(!((await page.locator('body').innerText()).includes(code)));
    step('ownership');
    if (withdrawal) {
      await api(questions+'/'+ticket,403);
      ensure(!(await api(questions,200)).dataList.some(q=>q.id===ticket));
    }
    if (control) {
      for (const method of ['DELETE','POST']) {
        const denied=await page.request.fetch(origin+self+(method==='POST'?'/reactivate':''),{
          method,headers:{Origin:origin,Authorization:authorization,'X-ATStudio-App-Mode':mode},
          maxRedirects:0,maxRetries:0,timeout:13000,
        });
        try {
          ensure(denied.status()===403 && denied.headers()['x-atstudio-sales-mode']===mode);
        } finally { await denied.dispose(); }
      }
    }
    await emptyHistory();
    await nonBuyer();
    if (decision) {
      step('pricing-other-account-denied');
      await api(decisionPath,403,{choice:'ACCEPT',decisionVersion:0});
      await api('/api/user-subscriptions/me/price-changes',403);
    }
    step('ownership-order');
    await api('/api/payments/orders/'+orderId+'/outcome',404);
    step('ownership-operator-orders');
    await api('/api/admin/payments/orders',403);
    step('ownership-operator-list');
    await api('/api/users/'+userId+'/licenses',403);
    step('ownership-operator-license');
    await api('/api/users/'+userId+'/licenses/'+licenseId,403);
    step('ownership-direct');
    const [denied] = await Promise.all([
      page.waitForResponse(r=>new URL(r.url()).pathname==='/api/licenses/'+licenseId),
      visit('/licenses/'+licenseId)]);
    ensure(denied.status()===404 && denied.headers()['x-atstudio-sales-mode']===mode);
    step('ownership-message');
    await page.getByText('라이선스 정보를 불러오지 못했습니다.').first().waitFor();
    await page.waitForLoadState('networkidle');
    ensure(!(await page.locator('body').innerText()).includes(code));
    step('ownership-responses');
    ensure((await Promise.all(errorChecks)).every(Boolean));
    await page.context().close();
    if (mobile) {
      step('mobile-final');
      ensure((await Promise.all(errorChecks)).every(Boolean));
      ensure(!invalid && commits===1 && orders===1 && consents===1 && receipts===2 && verified===1);
      return;
    }
    step('admin');
    page = await session();
    await login('admin@example.invalid',seeded);
    await nonBuyer();
    await menu('/admin/dashboard');
    await menu('/admin/payments');
    const row=page.locator('tbody tr').filter({hasText:orderId});
    await row.waitFor();
    const text=await row.innerText();
    ensure(['Buyer14','DONE',annual?'99,000':'9,900'].every(s=>text.includes(s)));
    if (estimateAnnual) {
      step('operator-preview');
      await api(preview,400,{...review,noSubsequentUseConfirmed:false});
      verifyPreview((await api(preview,200,review)).data);
    }
    step('admin-license');
    await menu('/admin/licenses');
    const search=page.getByPlaceholder(/이메일 또는 닉네임/);
    await search.fill('Buyer14');
    await search.press('Enter');
    await page.getByRole('button',{name:/Buyer14/}).click();
    const entry=page.locator('tbody tr').filter({hasText:code});
    await entry.waitFor();
    ensure(new URL(page.url()).searchParams.get('userId')===userId &&
      (await entry.locator('td').first().innerText())===licenseId &&
      (await entry.innerText()).includes('Demo'));
    if (estimateAnnual) {
      if (!repriced && !versioned) {
        step('operator-reprice');
        console.log('REPRICE');
        ensure((await read())===true);
      }
      await menu('/admin/payments');
      await button('결제내역').click();
      step('operator-annual-form');
      await page.locator('tbody tr').filter({hasText:orderId})
        .getByRole('button',{name:'연간 환급액 검토',exact:true}).click();
      await page.getByLabel('사건 참조',{exact:true}).fill(review.caseRef);
      await page.getByLabel('증빙 참조',{exact:true}).fill(review.evidenceRef);
      await page.getByLabel('접수 시각 (한국)',{exact:true}).fill(review.receivedKst);
      const submit=button('환급액 산출');
      ensure(await submit.isDisabled());
      await page.getByRole('checkbox',{name:'접수 후 추가 사용 없음 확인'}).check();
      step('operator-annual-result');
      const [calculation]=await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname===preview && r.request().method()==='POST'),
        submit.click(),
      ]);
      ensure(calculation.status()===200 && calculation.headers()['x-atstudio-sales-mode']===mode);
      verifyPreview((await calculation.json()).data);
      const estimate=page.getByRole('status',{name:'연간 환급액 산출 결과'});
      await estimate.waitFor();
      const value=await estimate.innerText();
      ensure(value.includes('월 정상가 9,900원') && value.includes('예상 환급액 99,000원'));
      await button('닫기').click();
    }
    if (withdrawal) {
      step('withdrawal-admin');
      await menu('/admin/questions');
      const pending=page.locator('tbody tr').filter({hasText:'회원 탈퇴 요청'});
      ensure(await pending.locator('select').inputValue()==='OPEN');
      await pending.getByRole('button').click();
      await page.waitForURL(origin+'/questions/'+ticket);
      await page.getByText(message,{exact:true}).waitFor();
      await page.getByPlaceholder('답변 내용을 입력하세요').fill(reply);
      const [posted]=await Promise.all([
        page.waitForResponse(r=>new URL(r.url()).pathname===questions+'/'+ticket+'/answers'),
        button('답변 등록').click(),
      ]);
      ensure(posted.status()===201 && posted.headers()['x-atstudio-sales-mode']===mode);
      await page.getByText(reply,{exact:true}).waitFor();
      await page.context().close();
      step('withdrawal-buyer-reply');
      page=await session();
      await login(email,password);
      await visit('/questions/'+ticket);
      await page.getByText(reply,{exact:true}).waitFor();
      ensure((await api(questions+'/'+ticket,200)).data.status==='IN_PROGRESS');
    }
    await page.context().close();
    step('final');
    ensure((await Promise.all(errorChecks)).every(Boolean));
    ensure(!invalid && commits===1 && orders===1 && consents===1 && receipts===(control?4:renewal?3:2) && verified===1 &&
      decisionWrites===(decision?3:0));
  } finally {
    input.close();
    await browser.close();
  }
}
main().then(()=>console.log('OK')).catch(error=>{
  // Never emit the Playwright message, URL, selector, request body, credential or stack.
  const type=error instanceof CheckFailure ? 'assertion' : error?.name==='TimeoutError' ? 'timeout' : 'runtime';
  const line=String(error?.stack||'').split('\n').filter(s=>/^\s*at /.test(s) && !s.includes('at ensure '))
    .map(s=>s.match(/sales_storefront_browser[.]cjs:(\d{1,5}):\d+\)?$/)?.[1]).find(Boolean);
  console.log('FAIL '+stage+' '+type+' line '+(line||'unknown'));
  process.exitCode=1;
});
