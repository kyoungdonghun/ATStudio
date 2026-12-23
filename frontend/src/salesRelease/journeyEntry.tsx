import { useRef, useState, type FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import { email, openJourney } from './journey';
import { renewalTermsNotice } from '../utils/purchaseTerms';
import './journey.css';

declare const __SALES_RELEASE_ID__: string;
type Flow = Awaited<ReturnType<typeof openJourney>>;
const steps = [
  '가입 신청',
  '메일 인증',
  '로그인',
  '월간 주문 준비',
  '동의 저장',
  '모의 승인',
  '시험 음원 받기',
  '다시 받기',
  '로그아웃',
];
export function Journey({ flow }: { flow: Flow }) {
  const [stage, setStage] = useState(flow.mailLink ? 1 : 0);
  const [message, setMessage] = useState(
    flow.mailLink
      ? '시험 메일의 인증 링크를 열었습니다. 메일 인증을 눌러 진행하세요.'
      : '시험 전용 비밀번호를 입력하세요.',
  );
  const [busy, setBusy] = useState(false);
  const [failed, setFailed] = useState(false);
  const [plan, setPlan] = useState<Awaited<ReturnType<Flow['login']>>>();
  const [order, setOrder] = useState<Awaited<ReturnType<Flow['prepare']>>>();
  const [delivery, setDelivery] = useState<Awaited<ReturnType<Flow['receive']>>>();
  const pending = useRef(false);
  const q = order?.purchaseQuote;
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (pending.current || failed || !e.currentTarget.checkValidity()) return;
    pending.current = true;
    const form = new FormData(e.currentTarget);
    setBusy(true);
    try {
      const password = String(form.get('password'));
      switch (stage) {
        case 0:
          await flow.signup(password, form.has('adult'));
          setMessage('가입 접수 완료 · 시험 메일의 링크를 열거나 인증 토큰을 입력하세요.');
          break;
        case 1:
          await flow.verify(String(form.get('token') ?? ''));
          setMessage('메일 인증 완료');
          break;
        case 2:
          setPlan(await flow.login(password));
          setMessage('로그인 완료');
          break;
        case 3:
          setOrder(await flow.prepare());
          setMessage('주문 조건을 확인하세요.');
          break;
        case 4:
          if (form.getAll('confirm').length !== 5 || !form.has('renew')) throw Error();
          await flow.consent();
          setMessage('동의 저장 완료 · 로컬 결제 응답을 시험합니다.');
          break;
        case 5: {
          const sub = await flow.confirm();
          setMessage('모의 승인 완료 · 이용권 활성화 · 만료일 ' + sub.expiresAt);
          break;
        }
        case 6:
        case 7:
          setDelivery(await flow.receive());
          setMessage(
            stage === 6
              ? '시험 음원 수신 및 라이선스 확인 완료'
              : '재다운로드 완료 · 동일 라이선스 확인',
          );
          break;
        case 8:
          await flow.logout();
          setDelivery(undefined);
          setMessage('로그아웃 완료');
          break;
      }
      setStage(stage + 1);
    } catch {
      setFailed(true);
      setMessage(
        steps[stage] + ' 결과를 확인하지 못했습니다. 다시 실행하기 전에 시험 기록을 확인하세요.',
      );
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  return (
    <main>
      <header>AT.M · 로컬 판매 시험</header>
      <h1>{steps[stage] ?? '시험 종료'}</h1>
      <p>실제 청구나 외부 발송은 없습니다. 합성 음원만 브라우저 메모리에서 확인합니다.</p>
      <p>{email}</p>
      <p role="status">{busy ? '확인 중…' : message}</p>
      {delivery && (
        <article>
          {delivery.license.track.title} · {delivery.bytes.toLocaleString()} B<br />
          시험 라이선스 {delivery.license.licenseCode}
        </article>
      )}
      {stage < steps.length && !failed && (
        <form key={stage} onSubmit={submit} autoComplete="off">
          <fieldset disabled={busy}>
            {(stage === 0 || stage === 2) && (
              <label>
                시험 비밀번호
                <input
                  type="password"
                  name="password"
                  autoComplete="new-password"
                  minLength={8}
                  maxLength={100}
                  required
                />
              </label>
            )}
            {stage === 0 && (
              <>
                {(['terms', 'privacy'] as const).map((k) => (
                  <label key={k}>
                    <input type="checkbox" name={k} required />
                    {k === 'terms' ? '이용약관' : '개인정보 수집·이용'} 동의 ·{' '}
                    {flow.policies[k].version}
                    <small>{flow.policies[k].text}</small>
                  </label>
                ))}
                <label>
                  <input required type="checkbox" name="adult" />만 19세 이상입니다.
                </label>
                <small>마케팅 수신을 신청하지 않습니다.</small>
              </>
            )}
            {stage === 1 && !flow.mailLink && (
              <label>
                인증 토큰
                <input name="token" type="password" required autoComplete="off" />
              </label>
            )}
            {stage === 3 && plan && (
              <article>
                {plan.name} · 월 {plan.priceMonthly.toLocaleString()}원
              </article>
            )}
            {(stage === 4 || stage === 5) && order && q && (
              <article>
                {q.planName} · 월간 {order.amount.toLocaleString()}원<br />
                {q.rightsScope} · 월 정상가 {q.monthlyListPrice.toLocaleString()}원<br />
                다음 결제 {order.expectedNextBillingDate} · {q.nextAmount.toLocaleString()}원<br />
                해지 방법 {q.cancellationMethod}
                <p>{renewalTermsNotice}</p>
              </article>
            )}
            {stage === 4 && q && (
              <>
                {q.confirmations.map((s) => (
                  <label key={s}>
                    <input required type="checkbox" name="confirm" />
                    {s}
                  </label>
                ))}
                <label>
                  <input required type="checkbox" name="renew" />
                  {q.renewalConsent}
                </label>
              </>
            )}
            <button type="submit">{steps[stage]}</button>
          </fieldset>
        </form>
      )}
    </main>
  );
}
const root = createRoot(document.getElementById('root')!);
void openJourney(__SALES_RELEASE_ID__)
  .then((flow) => root.render(<Journey flow={flow} />))
  .catch(() => root.render('판매 시험 환경을 확인할 수 없습니다.'));
