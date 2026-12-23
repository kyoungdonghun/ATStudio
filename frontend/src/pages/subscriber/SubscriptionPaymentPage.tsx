import {
  localPrice,
  pricingStorefront,
  storefront,
  localBuyerBlocked,
  isLocalPlan,
  isLocalSubscription,
  isLocalReturn,
} from '@/config/storefront';
/** Screen 16-2: Recurring subscription checkout */
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { fetchSubscriptionPlans, type SubscriptionPlan } from '@/api/subscriptions';
import { getApiErrorCode } from '@/api/client';
import {
  audioDownloadsPaused,
  B2_LICENSE_NOTICE,
  B2_USAGE_NOTICE,
  isB2TestMode,
  PILOT_GRANT_NOTICE,
} from '@/config/appMode';
import {
  confirmBillingAgreement,
  fetchMyBillingAgreement,
  fetchPaymentCommandOutcome,
  prepareBillingAgreement,
  recordPurchaseConsent,
  type BillingAgreementPrepareResponse,
  type PaymentCommandOutcome,
} from '@/api/payments';
import { fetchMySubscription } from '@/api/userSubscriptions';
import { useAccountStorageCurrent } from '@/hooks/useAccountStorageCurrent';
import { safeStorage } from '@/utils/safeStorage';
import { pcCheckout, pcContext, pcMember, pcNotice, pcReturn, pcTest } from '@/salesRelease/pcTest';
import {
  checkRestrictedTestOrder,
  restrictedTestConfirmation,
} from '@/salesRelease/restrictedTestConfirmation';
import {
  consumePurchase,
  hasPendingPurchase,
  isCalendarDate,
  nextBillingDate,
  quoteIsCurrent,
  rememberPurchase,
  type PurchaseTarget,
} from '@/utils/purchaseReturn';
import {
  annualRefundNotice,
  cancellationMethod,
  downloadHoldNotice,
  expiryNotice,
  fullRefundNotice,
  planScope,
  previewRightsVersion,
  purchaseConfirmations,
  renewalConsent,
  renewalRetryNotice,
  renewalTermsNotice,
} from '@/utils/purchaseTerms';
import { formatPrice } from '@/utils/format';
import {
  CorruptCheckoutPrepareAttemptError,
  createNewCheckoutPrepareAttempt,
  getOrCreateCheckoutPrepareAttempt,
  isNewCheckoutPrepareAttemptRequired,
} from '@/utils/checkoutPrepareAttempt';
import { loadTossPaymentsSdk } from '@/utils/tossPayments';
import { getAuthSessionGeneration, isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import { invalidateSubscription } from '@/store/subscriptionInvalidation';
import { useToastStore } from '@/store/toastStore';
import type { UserType } from '@/types';
import styles from './SubscriptionPaymentPage.module.css';

type BillingCycle = 'MONTHLY' | 'YEARLY';
type BillingPurpose = 'SUBSCRIBE' | 'BILLING_AGREEMENT';
type PreparedCheckout = BillingAgreementPrepareResponse & { mode: 'test' | 'live' };
type RecoveryState = 'CHECKING' | 'RELOAD_FAILED' | 'UNKNOWN' | 'FAILED';

function pcSession() {
  const state = useAuthStore.getState();
  return {
    userId: state.user?.id ?? 0,
    generation: getAuthSessionGeneration(),
    verifiedIndividualAdult: !!state.accessToken && state.role === 'USER' && pcMember(state.user),
  };
}

interface BillingCallbackContext {
  session: number;
  route: string;
  orderId: string | null;
  authKey: string | null;
  customerKey: string | null;
  amount: number | null;
  hasAuthenticationContext: boolean;
  quotedPurchase: boolean;
  target?: PurchaseTarget;
  isMalformed: boolean;
  reportedCardHint: string | null;
}

const INVALID_CHECKOUT_CONTEXT_MESSAGE =
  '\uC120\uD0DD\uD55C \uACB0\uC81C \uC815\uBCF4\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.';
const INVALID_PREPARE_RESPONSE_MESSAGE =
  '\uACB0\uC81C \uC900\uBE44 \uC751\uB2F5\uC744 \uD655\uC778\uD560 \uC218 \uC5C6\uC2B5\uB2C8\uB2E4. \uB2E4\uC2DC \uC2DC\uB3C4\uD574\uC8FC\uC138\uC694.';
const INVALID_CALLBACK_CONTEXT_MESSAGE =
  '\uC790\uB3D9\uACB0\uC81C \uC778\uC99D \uC815\uBCF4\uAC00 \uC62C\uBC14\uB974\uC9C0 \uC54A\uC2B5\uB2C8\uB2E4.';
const PREPARE_FAILED_MESSAGE =
  '\uACB0\uC81C \uC900\uBE44\uB97C \uC644\uB8CC\uD558\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4. \uB2E4\uC2DC \uC2DC\uB3C4\uD574\uC8FC\uC138\uC694.';
const UPGRADE_ROUTE_MESSAGE =
  '\uD50C\uB79C \uBCC0\uACBD\uC740 \uB0B4 \uAD6C\uB3C5 \uD654\uBA74\uC5D0\uC11C \uBCC0\uACBD \uB0B4\uC5ED\uC744 \uD655\uC778\uD55C \uB4A4 \uC9C4\uD589\uD574\uC8FC\uC138\uC694.';
const RELOAD_FAILED_MESSAGE =
  '\uC694\uCCAD\uC740 \uC644\uB8CC\uB418\uC5C8\uC9C0\uB9CC \uCD5C\uC2E0 \uAD6C\uB3C5 \uC815\uBCF4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.';
const UNKNOWN_MESSAGE =
  '\uCC98\uB9AC\uAC00 \uC774\uBBF8 \uC644\uB8CC\uB418\uC5C8\uC744 \uC218 \uC788\uC2B5\uB2C8\uB2E4. \uC791\uC5C5\uC744 \uB2E4\uC2DC \uC2E4\uD589\uD558\uC9C0 \uB9D0\uACE0 \uC0C1\uD0DC\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.';
const FAILED_MESSAGE =
  '\uC694\uCCAD\uC774 \uC644\uB8CC\uB418\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4.';

function reportedCardHint(code: string | null): string | null {
  switch (code) {
    case 'INVALID_CARD_NUMBER':
      return '카드 등록 화면에서 카드번호 오류가 전달되었습니다. 입력한 카드번호를 확인해주세요. 결제 완료 여부는 상태 확인이 필요합니다.';
    case 'NOT_SUPPORTED_CARD_TYPE':
      return '토스 안내에 따르면 이 상점에서 지원하지 않는 카드 종류입니다. 결제가 완료됐는지 주문 상태를 확인해 주세요.';
    default:
      return null;
  }
}

export default function SubscriptionPaymentPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const showToast = useToastStore((s) => s.show);
  const buyerBlocked = useAuthStore(localBuyerBlocked);
  const authenticatedUserType = useAuthStore((s) => s.user?.userType);
  const authenticatedUserId = useAuthStore((s) => s.user?.id);
  const storageCurrent = useAccountStorageCurrent();
  const session = useAuthStore(() => getAuthSessionGeneration());
  const checkoutSession = useRef(session);
  const checkoutOwner = useRef(authenticatedUserId);
  const ownsCheckout = useCallback(
    () =>
      !localBuyerBlocked(useAuthStore.getState()) &&
      (!pcTest || pcSession().verifiedIndividualAdult) &&
      checkoutSession.current === session &&
      isAuthSessionCurrent(session) &&
      checkoutOwner.current === useAuthStore.getState().user?.id &&
      useAuthStore.getState().accessToken === safeStorage.getItem('accessToken'),
    [session],
  );
  const pendingAuthorization = useRef<PreparedCheckout | null>(null);
  const [searchParams] = useSearchParams();
  const purposeParam = getSingleSearchParam(searchParams, 'purpose');
  const isSuccessRedirect = location.pathname === '/subscriptions/checkout/success';
  const isFailRedirect = location.pathname === '/subscriptions/checkout/fail';
  const isRedirect = isSuccessRedirect || isFailRedirect;
  const routePlanId = toPositiveInteger(getSingleSearchParam(searchParams, 'planId'));
  const routeUserType = toUserType(getSingleSearchParam(searchParams, 'userType'));
  const routeCycle = toBillingCycle(getSingleSearchParam(searchParams, 'billingCycle'));
  const routePurpose = toBillingPurpose(purposeParam);
  const callbackPurpose = searchParams.has('purpose')
    ? toBillingPurpose(purposeParam)
    : 'SUBSCRIBE';
  const callbackContextRef = useRef<BillingCallbackContext | null>(null);
  const sanitized = new URLSearchParams(location.search);
  sanitized.delete('authKey');
  sanitized.delete('customerKey');
  if (pcTest && isRedirect) {
    for (const name of [...sanitized.keys()])
      if (!['orderId', 'amount', 'purchase'].includes(name)) sanitized.delete(name);
  }
  const query = sanitized.toString();
  const callbackRoute =
    location.pathname + (query ? '?' + query : '') + (pcTest ? '' : location.hash);
  if (isRedirect && callbackContextRef.current === null) {
    const orderIdParam = getSingleSearchParam(searchParams, 'orderId');
    const authKeyParam = getSingleSearchParam(searchParams, 'authKey');
    const customerKeyParam = getSingleSearchParam(searchParams, 'customerKey');
    const amountParam = getSingleSearchParam(searchParams, 'amount');
    const quotedPurchase = searchParams.has('purchase');
    const hasAuthenticationContext = searchParams.has('authKey') || searchParams.has('customerKey');
    callbackContextRef.current = {
      session,
      route: callbackRoute,
      orderId: toNonBlankString(orderIdParam),
      authKey: toNonBlankString(authKeyParam),
      customerKey: toNonBlankString(customerKeyParam),
      amount: parseCallbackAmount(amountParam, callbackPurpose),
      hasAuthenticationContext,
      quotedPurchase,
      reportedCardHint: isFailRedirect
        ? reportedCardHint(getSingleSearchParam(searchParams, 'code'))
        : null,
      isMalformed:
        (pcTest && (location.hash !== '' || !pcReturn(searchParams, isSuccessRedirect))) ||
        (storefront &&
          (location.hash !== '' ||
            !isLocalReturn(searchParams, hasAuthenticationContext) ||
            (hasAuthenticationContext && !isSuccessRedirect))) ||
        callbackPurpose === null ||
        (quotedPurchase &&
          (getSingleSearchParam(searchParams, 'purchase') !== '1' ||
            callbackPurpose !== 'SUBSCRIBE' ||
            isB2TestMode())) ||
        ['orderId', 'authKey', 'customerKey', 'amount', 'purpose'].some(
          (key) => searchParams.getAll(key).length > 1,
        ) ||
        (searchParams.has('orderId') && !toNonBlankString(orderIdParam)) ||
        (searchParams.has('authKey') && !toNonBlankString(authKeyParam)) ||
        (searchParams.has('customerKey') && !toNonBlankString(customerKeyParam)),
    };
  }
  const returnPlanId = toPositiveInteger(getSingleSearchParam(searchParams, 'returnPlanId'));
  const returnUserType = toUserType(getSingleSearchParam(searchParams, 'returnUserType'));
  const returnCycle = toBillingCycle(getSingleSearchParam(searchParams, 'returnBillingCycle'));
  const returnAmountRaw = getSingleSearchParam(searchParams, 'returnAmount');
  const returnAmount = toOptionalNonNegativeInteger(returnAmountRaw);
  const hasReturnAmountParam = searchParams.has('returnAmount');
  const hasAnyReturnContext = [
    'returnPlanId',
    'returnUserType',
    'returnBillingCycle',
    'returnAmount',
  ].some((key) => searchParams.has(key));
  const redirectHandledRef = useRef(false);
  const mutationSucceededRef = useRef(false);
  const recoveryInFlightRef = useRef(false);
  const recoveryVersionRef = useRef(0);
  const committedRef = useRef(false);

  const [plan, setPlan] = useState<SubscriptionPlan | null>(null);
  const [returnPlan, setReturnPlan] = useState<SubscriptionPlan | null>(null);
  const [paymentOrder, setPaymentOrder] = useState<PreparedCheckout | null>(null);
  const [checkedConfirmations, setCheckedConfirmations] = useState<string[]>([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [requiresCompanyCertification, setRequiresCompanyCertification] = useState(false);
  const [protectedGrant, setProtectedGrant] = useState(false);
  const [prepareRetryVersion, setPrepareRetryVersion] = useState(0);
  const [canStartNewAttempt, setCanStartNewAttempt] = useState(false);
  const [recoveryState, setRecoveryState] = useState<RecoveryState>('CHECKING');
  const [suppressCardHint, setSuppressCardHint] = useState(false);
  const [pcConfirmed, setPcConfirmed] = useState(false);

  // Cancel a pending SDK launch on navigation or a new login. A provider
  // callback already submitted has its own read-only reconciliation below.
  useLayoutEffect(() => {
    setSubmitting(false);
    return () => {
      pendingAuthorization.current = null;
    };
  }, [location.key, session]);

  // Replacing the sensitive URL keeps ownership. A different order or login never inherits it.
  const ownsCallback =
    isRedirect &&
    callbackContextRef.current?.session === session &&
    callbackContextRef.current.route === callbackRoute;
  const callbackActive = useRef(false);
  useLayoutEffect(() => {
    callbackActive.current = ownsCallback;
    return () => {
      callbackActive.current = false;
    };
  }, [ownsCallback]);
  // While the user browses elsewhere, finish the original read-only checks for the player.
  const ownsSession = useCallback(
    () => callbackContextRef.current?.session === session && ownsCheckout(),
    [session, ownsCheckout],
  );

  useLayoutEffect(() => {
    if (!isRedirect || (!searchParams.has('authKey') && !searchParams.has('customerKey'))) {
      return;
    }
    navigate(callbackRoute, { replace: true });
  }, [callbackRoute, isRedirect, navigate, searchParams]);

  const completeCommitted = useCallback(() => {
    if (committedRef.current || !ownsSession()) return;
    committedRef.current = true;
    if (callbackPurpose === 'SUBSCRIBE' && authenticatedUserId != null) {
      invalidateSubscription(authenticatedUserId);
    }
    // A late canonical success still updates the same user's persistent player.
    if (!callbackActive.current) return;
    if (pcTest) {
      setPcConfirmed(true);
      return;
    }
    showToast(
      'success',
      callbackPurpose === 'BILLING_AGREEMENT'
        ? '\uACB0\uC81C\uC218\uB2E8\uC774 \uB2E4\uC2DC \uB4F1\uB85D\uB418\uC5C8\uC2B5\uB2C8\uB2E4.'
        : '\uC790\uB3D9\uACB0\uC81C\uAC00 \uB4F1\uB85D\uB418\uACE0 \uAD6C\uB3C5\uC774 \uC2DC\uC791\uB418\uC5C8\uC2B5\uB2C8\uB2E4.',
    );
    const returnUrl =
      returnUserType === authenticatedUserType
        ? buildReturnUrl(returnPlanId, returnUserType, returnCycle)
        : null;
    navigate(returnUrl ?? '/subscriptions/manage', { replace: true });
  }, [
    authenticatedUserId,
    authenticatedUserType,
    callbackPurpose,
    navigate,
    returnCycle,
    returnPlanId,
    returnUserType,
    ownsSession,
    showToast,
  ]);

  const canonicalStateMatches = useCallback(
    async (outcome: PaymentCommandOutcome) => {
      const target = callbackContextRef.current?.target;
      if (
        target &&
        (outcome.targetSubscriptionId !== target.subscriptionId ||
          outcome.targetBillingCycle !== target.billingCycle)
      )
        return false;
      const [subscription, agreement] = await Promise.all([
        fetchMySubscription(),
        fetchMyBillingAgreement(),
      ]);
      const registered = agreement.subscription;
      if (
        pcTest &&
        (outcome.targetSubscriptionId !== pcContext().scope.planId ||
          outcome.targetBillingCycle !== 'MONTHLY' ||
          subscription.subscription.name !== 'STANDARD' ||
          registered?.subscription.name !== 'STANDARD' ||
          subscription.subscription.priceMonthly !== 9900 ||
          registered.subscription.priceMonthly !== 9900 ||
          !isCalendarDate(subscription.startedAt) ||
          nextBillingDate('MONTHLY', new Date(subscription.startedAt)) !== subscription.expiresAt ||
          subscription.startedAt !== registered.startedAt ||
          subscription.expiresAt !== registered.expiresAt ||
          subscription.pilotGrantProtected ||
          registered.pilotGrantProtected ||
          agreement.nextBillingAt !== subscription.expiresAt ||
          agreement.cancelledAt != null)
      )
        return false;
      if (
        storefront &&
        (subscription.status !== 'ACTIVE' ||
          localPrice(outcome.targetBillingCycle) !== callbackContextRef.current?.amount ||
          !isLocalSubscription(subscription, authenticatedUserId) ||
          !isLocalSubscription(registered, authenticatedUserId) ||
          registered?.startedAt !== subscription.startedAt ||
          registered.expiresAt !== subscription.expiresAt ||
          agreement.nextBillingAt !== subscription.expiresAt ||
          agreement.cancelledAt != null)
      )
        return false;
      return (
        !!authenticatedUserId &&
        !!authenticatedUserType &&
        subscription.userId === authenticatedUserId &&
        registered?.userId === authenticatedUserId &&
        agreement.provider === 'TOSS' &&
        agreement.status === 'ACTIVE' &&
        registered.status === subscription.status &&
        (subscription.status === 'ACTIVE' ||
          (outcome.purpose === 'BILLING_AGREEMENT' && subscription.status === 'CANCELLED')) &&
        outcome.userSubscriptionId !== null &&
        outcome.userSubscriptionId === subscription.id &&
        outcome.userSubscriptionId === registered.id &&
        registered.subscription.userType === authenticatedUserType &&
        subscription.subscription.userType === authenticatedUserType &&
        registered.subscription.id === outcome.targetSubscriptionId &&
        subscription.subscription.id === outcome.targetSubscriptionId &&
        registered.billingCycle === outcome.targetBillingCycle &&
        subscription.billingCycle === outcome.targetBillingCycle
      );
    },
    [authenticatedUserId, authenticatedUserType],
  );

  const reconcileCallback = useCallback(
    async (orderId: string) => {
      if (!ownsSession() || recoveryInFlightRef.current || committedRef.current) return;
      recoveryInFlightRef.current = true;
      const version = ++recoveryVersionRef.current;
      if (callbackActive.current) {
        setLoading(true);
        setRecoveryState('CHECKING');
      }
      try {
        const outcome = await fetchPaymentCommandOutcome(orderId);
        if (!ownsSession() || version !== recoveryVersionRef.current) return;
        if (outcome.purpose !== callbackPurpose) {
          if (!callbackActive.current) return;
          setSuppressCardHint(true);
          setRecoveryState('UNKNOWN');
          setErrorMessage(UNKNOWN_MESSAGE);
          return;
        }
        if (outcome.orderStatus !== 'DONE') {
          if (!callbackActive.current) return;
          const failed = ['FAILED', 'CANCELLED', 'EXPIRED'].includes(outcome.orderStatus);
          setRecoveryState(failed ? 'FAILED' : 'UNKNOWN');
          setErrorMessage(failed ? FAILED_MESSAGE : UNKNOWN_MESSAGE);
          return;
        }
        if (callbackActive.current) setSuppressCardHint(true);
        if (await canonicalStateMatches(outcome)) {
          if (version === recoveryVersionRef.current) completeCommitted();
          return;
        }
        if (!callbackActive.current || !ownsSession()) return;
        setRecoveryState('UNKNOWN');
        setErrorMessage(UNKNOWN_MESSAGE);
      } catch {
        if (!callbackActive.current || !ownsSession()) return;
        const state = mutationSucceededRef.current ? 'RELOAD_FAILED' : 'UNKNOWN';
        setRecoveryState(state);
        setErrorMessage(state === 'RELOAD_FAILED' ? RELOAD_FAILED_MESSAGE : UNKNOWN_MESSAGE);
      } finally {
        if (
          callbackActive.current &&
          ownsSession() &&
          version === recoveryVersionRef.current &&
          !committedRef.current
        )
          setLoading(false);
        recoveryInFlightRef.current = false;
      }
    },
    [callbackPurpose, ownsSession, canonicalStateMatches, completeCommitted],
  );

  useEffect(() => {
    if (!isRedirect || redirectHandledRef.current || !callbackActive.current || !ownsSession())
      return;
    redirectHandledRef.current = true;

    async function handleRedirect() {
      setLoading(true);
      setErrorMessage(null);

      const callbackContext = callbackContextRef.current;
      const orderId = callbackContext?.orderId ?? null;
      if (!callbackContext || callbackContext.isMalformed) {
        setRecoveryState('UNKNOWN');
        setErrorMessage(INVALID_CALLBACK_CONTEXT_MESSAGE);
        showToast('error', INVALID_CALLBACK_CONTEXT_MESSAGE);
        setLoading(false);
        return;
      }
      if (isFailRedirect) {
        if (orderId) {
          if (callbackContext.quotedPurchase && callbackContext.amount !== null) {
            callbackContext.target = consumePurchase(
              orderId,
              callbackContext.amount,
              authenticatedUserId,
            )?.target;
          }
          await reconcileCallback(orderId);
        } else {
          setRecoveryState('UNKNOWN');
          setErrorMessage(
            '주문번호가 없습니다. 작업을 다시 실행하지 말고 내 구독에서 결제 상태를 확인해 주세요.',
          );
          setLoading(false);
        }
        return;
      }

      const authKey = callbackContext?.authKey ?? null;
      const customerKey = callbackContext?.customerKey ?? null;
      const amount = callbackContext?.amount ?? null;
      if (!orderId) {
        setErrorMessage(INVALID_CALLBACK_CONTEXT_MESSAGE);
        showToast('error', INVALID_CALLBACK_CONTEXT_MESSAGE);
        setLoading(false);
        return;
      }

      if (!callbackContext.hasAuthenticationContext) {
        await reconcileCallback(orderId);
        return;
      }

      if (!authKey || !customerKey || amount === null) {
        setErrorMessage(INVALID_CALLBACK_CONTEXT_MESSAGE);
        showToast('error', INVALID_CALLBACK_CONTEXT_MESSAGE);
        setLoading(false);
        return;
      }

      const purchase = callbackContext.quotedPurchase
        ? consumePurchase(orderId, amount, authenticatedUserId)
        : null;
      const quoteId = purchase?.quoteId;
      callbackContext.target = purchase?.target;
      if (
        (pcTest &&
          (!quoteId ||
            purchase?.target.subscriptionId !== pcContext().scope.planId ||
            purchase.target.billingCycle !== 'MONTHLY' ||
            amount !== 9900 ||
            !/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(
              quoteId,
            ))) ||
        (storefront &&
          (purchase?.target.subscriptionId !== 1 ||
            localPrice(purchase.target.billingCycle) !== amount)) ||
        (callbackContext.quotedPurchase && !quoteId) ||
        (!callbackContext.quotedPurchase && !isB2TestMode() && hasPendingPurchase(orderId))
      ) {
        // The provider may already have returned once. Never repeat confirmation
        // without the one-use quote, but let the member check the owned order.
        setRecoveryState('UNKNOWN');
        setErrorMessage(INVALID_CALLBACK_CONTEXT_MESSAGE);
        setLoading(false);
        return;
      }
      try {
        const response = await confirmBillingAgreement({
          orderId,
          ...(quoteId && { quoteId }),
          authKey,
          customerKey,
          amount,
        });
        if (!ownsSession()) return;
        mutationSucceededRef.current = response.orderStatus === 'DONE';
      } catch {
        // A failed response may still mean success. Only read back in the original session.
      }
      await reconcileCallback(orderId);
    }

    void handleRedirect();
  }, [
    ownsSession,
    authenticatedUserId,
    isFailRedirect,
    callbackPurpose,
    isRedirect,
    reconcileCallback,
    searchParams,
    showToast,
  ]);

  useEffect(() => {
    if (isRedirect || !ownsCheckout()) return;
    let active = true;
    const ownsPreparation = () => active && ownsCheckout();

    async function loadAndPrepare() {
      setLoading(true);
      setErrorMessage(null);
      setRequiresCompanyCertification(false);
      setProtectedGrant(false);
      setCanStartNewAttempt(false);
      setPaymentOrder(null);
      setCheckedConfirmations([]);
      setPlan(null);
      setReturnPlan(null);

      try {
        const hasInvalidReturnContext =
          hasAnyReturnContext &&
          (routePurpose !== 'BILLING_AGREEMENT' ||
            !returnPlanId ||
            !returnUserType ||
            !returnCycle ||
            returnUserType !== routeUserType ||
            (hasReturnAmountParam && returnAmount === null));
        if (
          (pcTest &&
            (location.pathname + location.search !== pcCheckout || location.hash !== '')) ||
          !routePlanId ||
          !routeUserType ||
          !routeCycle ||
          !routePurpose ||
          routeUserType !== authenticatedUserType ||
          hasInvalidReturnContext
        ) {
          const message =
            purposeParam === 'UPGRADE' ? UPGRADE_ROUTE_MESSAGE : INVALID_CHECKOUT_CONTEXT_MESSAGE;
          setErrorMessage(message);
          showToast('error', message);
          return;
        }

        const plans = await fetchSubscriptionPlans(routeUserType);
        const found = plans.find((candidate) => candidate.id === routePlanId);
        if (!ownsPreparation()) return;

        const foundReturnPlan = hasAnyReturnContext
          ? plans.find((candidate) => candidate.id === returnPlanId)
          : null;
        if (
          !found ||
          (pcTest &&
            (found.id !== pcContext().scope.planId ||
              found.name !== 'STANDARD' ||
              found.userType !== 'INDIVIDUAL' ||
              found.priceMonthly !== 9900 ||
              !found.isActive)) ||
          found.userType !== routeUserType ||
          (hasAnyReturnContext && (!foundReturnPlan || foundReturnPlan.userType !== returnUserType))
        ) {
          setErrorMessage(INVALID_CHECKOUT_CONTEXT_MESSAGE);
          showToast('error', INVALID_CHECKOUT_CONTEXT_MESSAGE);
          return;
        }
        setPlan(found);
        setReturnPlan(foundReturnPlan ?? null);

        if (
          storefront &&
          (!localPrice(routeCycle) ||
            routePurpose !== 'SUBSCRIBE' ||
            !isLocalPlan(found) ||
            routeUserType !== 'INDIVIDUAL')
        )
          throw Error('개인 스탠다드만 시험할 수 있습니다.');
        const idempotencyKey = getOrCreateCheckoutPrepareAttempt({
          planId: found.id,
          userType: routeUserType,
          billingCycle: routeCycle,
          purpose: routePurpose,
        });
        const original = await prepareBillingAgreement(
          {
            subscriptionId: found.id,
            billingCycle: routeCycle,
            purpose: routePurpose,
          },
          idempotencyKey,
        );
        if (!ownsPreparation()) return;
        const prepared = storefront
          ? (await import('@/salesRelease/storefrontOrder')).localOrder(original, found, routeCycle)
          : original;
        if (!ownsPreparation()) return;
        const expectedAmount =
          routePurpose === 'SUBSCRIBE'
            ? routeCycle === 'YEARLY'
              ? found.priceYearly
              : found.priceMonthly
            : 0;
        const mode = getCheckoutMode(prepared?.checkout?.clientKey);
        if (pcTest) checkRestrictedTestOrder(pcContext().scope, pcSession(), prepared, found);
        if (isB2TestMode() && mode === 'live') {
          setErrorMessage(
            '가오픈 중에는 실제 결제를 진행할 수 없습니다. 운영자에게 문의해 주세요.',
          );
          return;
        }
        if (
          !mode ||
          !matchesPurchaseQuote(prepared, mode, found) ||
          !isValidPreparedOrder(prepared, found.id, routeCycle, routePurpose, expectedAmount)
        ) {
          setErrorMessage(INVALID_PREPARE_RESPONSE_MESSAGE);
          showToast('error', INVALID_PREPARE_RESPONSE_MESSAGE);
          return;
        }
        setPaymentOrder({ ...prepared, mode });
      } catch (err: unknown) {
        if (!ownsPreparation()) return;
        const errorCode = await getApiErrorCode(err);
        if (!ownsPreparation()) return;
        if (isB2TestMode() && errorCode === 'TRIAL_GRANT_PROTECTED') {
          setProtectedGrant(true);
          return;
        }
        const requiresCertification = errorCode === 'COMPANY_CERTIFICATION_REQUIRED';
        const msg = requiresCertification
          ? '기업 인증 승인 후 기업용 구독 결제를 진행할 수 있습니다.'
          : PREPARE_FAILED_MESSAGE;
        setRequiresCompanyCertification(requiresCertification);
        setCanStartNewAttempt(
          err instanceof CorruptCheckoutPrepareAttemptError ||
            isNewCheckoutPrepareAttemptRequired(errorCode),
        );
        setErrorMessage(msg);
        showToast('error', msg);
      } finally {
        if (ownsPreparation()) setLoading(false);
      }
    }

    void loadAndPrepare();

    return () => {
      active = false;
    };
  }, [
    location.pathname,
    location.search,
    location.hash,
    authenticatedUserType,
    authenticatedUserId,
    ownsCheckout,
    session,
    hasAnyReturnContext,
    hasReturnAmountParam,
    isRedirect,
    purposeParam,
    returnAmount,
    returnAmountRaw,
    returnCycle,
    returnPlanId,
    returnUserType,
    routeCycle,
    routePlanId,
    routePurpose,
    routeUserType,
    showToast,
    prepareRetryVersion,
  ]);

  const retryPrepare = () => {
    setPrepareRetryVersion((version) => version + 1);
  };

  const startNewPrepareAttempt = () => {
    if (!plan || !routePurpose || !routeUserType || !routeCycle) return;
    try {
      createNewCheckoutPrepareAttempt({
        planId: plan.id,
        userType: routeUserType,
        billingCycle: routeCycle,
        purpose: routePurpose,
      });
      setPrepareRetryVersion((version) => version + 1);
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : '새 결제 시도를 시작할 수 없습니다.';
      setErrorMessage(message);
      showToast('error', message);
    }
  };

  const quote = paymentOrder?.purchaseQuote;
  const requiredChecks = quote
    ? [...quote.confirmations, quote.renewalConsent]
    : purchaseConfirmations;
  const canConfirm =
    paymentOrder !== null &&
    !submitting &&
    (paymentOrder.purpose === 'BILLING_AGREEMENT' ||
      requiredChecks.every((item) => checkedConfirmations.includes(item)));

  const handleConfirm = async () => {
    if (!canConfirm || !paymentOrder || pendingAuthorization.current) return;
    if (!ownsCheckout()) {
      setPaymentOrder(null);
      return;
    }
    pendingAuthorization.current = paymentOrder;
    const ownsAuthorization = () => pendingAuthorization.current === paymentOrder && ownsCheckout();
    const checkValidity = () => {
      if (!ownsAuthorization()) return false;
      if (!quote || quoteIsCurrent(paymentOrder)) return true;
      setPaymentOrder(null);
      setCheckedConfirmations([]);
      setErrorMessage('견적이 만료되었습니다. 결제 조건을 다시 확인해 주세요.');
      return false;
    };
    let storedReturn = false;
    let awaitingReturn = false;
    setSubmitting(true);
    try {
      const { clientKey, customerKey, successUrl, failUrl, method } = paymentOrder.checkout;
      if (!clientKey || !customerKey || !successUrl || !failUrl || method !== 'CARD') {
        throw new Error('Toss 자동결제 설정이 아직 준비되지 않았습니다.');
      }
      const guard =
        pcTest && plan
          ? restrictedTestConfirmation(
              pcContext().scope,
              pcSession(),
              paymentOrder,
              plan,
              checkedConfirmations,
            )
          : null;
      if (pcTest && (!guard || !quote)) throw Error();
      let acknowledgedQuote = '';
      if (quote) {
        if (!checkValidity()) return;
        acknowledgedQuote = await recordPurchaseConsent(
          guard?.consent ?? {
            orderId: paymentOrder.orderId,
            quoteId: quote.quoteId,
            confirmations: quote.confirmations.map((text) => checkedConfirmations.includes(text)),
            renewalAccepted: checkedConfirmations.includes(quote.renewalConsent),
          },
        );
        if (!checkValidity()) return;
        if (acknowledgedQuote !== quote.quoteId) {
          throw new Error('주문과 동의 기록이 일치하지 않습니다. 결제 조건을 다시 확인해 주세요.');
        }
        guard?.afterConsent(acknowledgedQuote, pcSession());
      }
      const TossPayments = await loadTossPaymentsSdk();
      if (!checkValidity()) return;
      const launch = guard?.afterConsent(acknowledgedQuote, pcSession());
      if (quote) {
        storedReturn = rememberPurchase(paymentOrder, authenticatedUserId);
        if (!storedReturn) {
          throw new Error('주문 정보를 저장할 수 없어 카드 인증을 중단했습니다.');
        }
      }
      const payment = launch
        ? launch.payment(TossPayments)
        : TossPayments(clientKey).payment({ customerKey });
      await payment.requestBillingAuth({
        method,
        successUrl: withBillingQuery(
          successUrl,
          paymentOrder.orderId,
          paymentOrder.amount,
          paymentOrder.purpose,
          { returnPlanId, returnUserType, returnCycle, returnAmount, quoted: !!quote },
        ),
        failUrl: withBillingQuery(
          failUrl,
          paymentOrder.orderId,
          paymentOrder.amount,
          paymentOrder.purpose,
          {
            returnPlanId,
            returnUserType,
            returnCycle,
            returnAmount,
            quoted: !!quote,
          },
        ),
      });
      // A resolved SDK launch can precede the browser redirect. Keep this
      // order locked until navigation so a second click cannot launch it again.
      awaitingReturn = !!quote;
    } catch (err: unknown) {
      if (!ownsAuthorization()) return;
      if (storedReturn) {
        consumePurchase(paymentOrder.orderId, paymentOrder.amount, authenticatedUserId);
      }
      if (pcTest) {
        setPaymentOrder(null);
        setErrorMessage(
          '시험 결제 요청을 중단했습니다. 다시 요청하지 말고 주문 상태를 확인해 주세요.',
        );
        return;
      }
      const msg =
        (err as { response?: { data?: { message?: string } } })?.response?.data?.message ??
        (err instanceof Error ? err.message : null) ??
        '구독 결제 처리 중 오류가 발생했습니다.';
      showToast('error', msg);
    } finally {
      if (!awaitingReturn && ownsAuthorization()) {
        pendingAuthorization.current = null;
        setSubmitting(false);
      }
    }
  };

  if (buyerBlocked)
    return (
      <div className={styles.page}>
        <p role="alert">이메일 인증을 마친 시험 구매자만 모의 결제를 진행할 수 있습니다.</p>
      </div>
    );
  if (
    !storageCurrent ||
    (isRedirect && !ownsCallback) ||
    session !== checkoutSession.current ||
    checkoutOwner.current !== authenticatedUserId
  ) {
    return (
      <div className={styles.page}>
        <div className={styles.pgNotice} role="alert">
          로그인 또는 주문 정보가 변경되었습니다. 결제한 계정의 내 구독에서 상태를 확인해 주세요.
        </div>
      </div>
    );
  }
  if (pcConfirmed) {
    return (
      <main className={styles.page}>
        <h1 className={styles.pageTitle}>TEST 결제 확인 완료</h1>
        <p role="status">
          개인 STANDARD 월 9,900원 시험 승인을 확인했습니다. 실제 청구와 자동 갱신은 없습니다.
        </p>
      </main>
    );
  }
  if (loading) {
    return (
      <div className={styles.page}>
        <div className={styles.loading} role="status">
          {isSuccessRedirect
            ? '자동결제 등록을 확인하는 중입니다.'
            : '결제 정보를 불러오는 중입니다.'}
        </div>
      </div>
    );
  }

  if (isRedirect) {
    const callback = callbackContextRef.current;
    const recheckId = callback && !callback.isMalformed ? callback.orderId : null;
    return (
      <div className={styles.page}>
        <h1 className={styles.pageTitle}>{isFailRedirect ? '결제 상태 확인' : '자동결제 확인'}</h1>
        <div className={styles.pgNotice} role="alert">
          <div className={styles.pgText}>
            {errorMessage ?? '결제 상태를 확인했습니다. 다시 시도할 수 있습니다.'}
          </div>
        </div>
        {isFailRedirect &&
          !suppressCardHint &&
          !callbackContextRef.current?.isMalformed &&
          callbackContextRef.current?.reportedCardHint && (
            <p className={styles.pgText}>{callbackContextRef.current.reportedCardHint}</p>
          )}
        <div className={styles.btnGroup}>
          {recheckId && (recoveryState === 'RELOAD_FAILED' || recoveryState === 'UNKNOWN') && (
            <button className={styles.btnPay} onClick={() => void reconcileCallback(recheckId)}>
              {'\uC0C1\uD0DC \uB2E4\uC2DC \uD655\uC778'}
            </button>
          )}
          {!pcTest && (
            <button className={styles.btnBack} onClick={() => navigate('/subscriptions')}>
              {'플랜 선택으로 돌아가기'}
            </button>
          )}
        </div>
      </div>
    );
  }

  if (protectedGrant) {
    return (
      <div className={styles.page}>
        <h1 className={styles.pageTitle}>지인 시험 이용권 사용 중</h1>
        <div className={styles.pgNotice} role="status">
          {PILOT_GRANT_NOTICE}
        </div>
        <button className={styles.btnBack} onClick={() => navigate('/subscriptions/manage')}>
          내 구독에서 만료일 확인
        </button>
      </div>
    );
  }

  if (!plan) {
    return (
      <div className={styles.page}>
        <h1 className={styles.pageTitle}>{'구독 결제'}</h1>
        <div className={styles.error} role="alert">
          {errorMessage ?? '선택한 플랜이 없습니다. '}
          {!pcTest && (
            <button className={styles.btnBack} onClick={() => navigate('/subscriptions')}>
              {'플랜 선택으로 돌아가기'}
            </button>
          )}
        </div>
      </div>
    );
  }

  const isBillingAgreementOnly = paymentOrder?.purpose === 'BILLING_AGREEMENT';
  const paymentAmount = paymentOrder?.amount ?? null;
  const monthlyEquiv =
    paymentOrder?.purpose === 'SUBSCRIBE' && paymentOrder.billingCycle === 'YEARLY'
      ? formatPrice(Math.floor(plan.priceYearly / 12))
      : null;
  const returnCycleLabel = returnCycle ? getBillingCycleLabel(returnCycle) : '';
  const hasReturnContext =
    isBillingAgreementOnly && Boolean(returnPlan && returnUserType && returnCycle);

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>
        {paymentOrder ? (isBillingAgreementOnly ? '결제수단 등록' : '구독 결제') : '결제 준비'}
      </h1>

      <div className={styles.card}>
        <div className={styles.cardTitle}>
          {paymentOrder
            ? isBillingAgreementOnly
              ? '현재 구독 결제수단'
              : '선택한 플랜'
            : '결제 대상'}
        </div>
        <div className={styles.row}>
          <span className={styles.label}>{'플랜'}</span>
          <span className={styles.value}>{plan.name}</span>
        </div>
        <div className={styles.row}>
          <span className={styles.label}>{'결제 주기'}</span>
          <span className={styles.value}>
            {paymentOrder ? (paymentOrder.billingCycle === 'MONTHLY' ? '월간' : '연간') : '-'}
          </span>
        </div>
        <div className={styles.row}>
          <span className={styles.label}>{'일 다운로드 한도'}</span>
          <span className={styles.value}>
            {plan.downloadPerDay === -1 ? '무제한' : `${plan.downloadPerDay}곡`}
          </span>
        </div>
        {audioDownloadsPaused() && (
          <p className={styles.dateNote} role="note">
            {downloadHoldNotice}
          </p>
        )}
        <div className={styles.row}>
          <span className={styles.label}>
            {paymentOrder
              ? isBillingAgreementOnly
                ? '등록 시 결제 금액'
                : '첫 결제 금액'
              : '결제 금액'}
          </span>
          <span className={styles.total}>
            {paymentOrder
              ? isBillingAgreementOnly
                ? '즉시 결제 없음'
                : formatPrice(paymentAmount ?? 0)
              : INVALID_PREPARE_RESPONSE_MESSAGE}
            {paymentOrder && !isBillingAgreementOnly && monthlyEquiv && ` (${monthlyEquiv}/월)`}
          </span>
        </div>
        {paymentOrder?.purpose === 'SUBSCRIBE' && (
          <>
            <div className={styles.row}>
              <span className={styles.label}>
                {pcTest ? '다음 결제일 예시' : '다음 결제 예정일'}
              </span>
              <time
                className={styles.value}
                dateTime={paymentOrder.expectedNextBillingDate ?? undefined}
              >
                {paymentOrder.expectedNextBillingDate}
              </time>
            </div>
            {quote && (
              <>
                <div className={styles.row}>
                  <span className={styles.label}>
                    {pcTest ? '다음 결제액 예시' : '다음 결제 예정액'}
                  </span>
                  <span className={styles.value}>{formatPrice(quote.nextAmount)}</span>
                </div>
                <div className={styles.row}>
                  <span className={styles.label}>월 정상가</span>
                  <span className={styles.value}>{formatPrice(quote.monthlyListPrice)}</span>
                </div>
                {paymentOrder.billingCycle === 'YEARLY' && (
                  <p className={styles.dateNote}>{annualRefundNotice}</p>
                )}
                {pcTest ? (
                  <p className={styles.dateNote}>{pcNotice}</p>
                ) : (
                  <>
                    {storefront && (
                      <p className={styles.dateNote}>
                        {pricingStorefront
                          ? '시험 이용권은 조건에 따라 자동갱신을 해지하거나 재개할 수 있습니다.'
                          : '시험 중 자동갱신 변경은 보류 중입니다.'}
                        {' 플랜 변경과 환불 신청은 보류 중입니다.'}
                      </p>
                    )}
                    <p className={styles.dateNote}>{renewalTermsNotice}</p>
                    <p className={styles.dateNote}>{renewalRetryNotice}</p>
                    <p className={styles.dateNote}>{expiryNotice}</p>
                    <p className={styles.dateNote}>{fullRefundNotice}</p>
                  </>
                )}
                <p className={styles.dateNote}>이용 범위 · {quote.rightsScope}</p>
                <p className={styles.dateNote}>
                  {quote.userType === 'BUSINESS' ? '사업자' : '개인'} · 다운로드{' '}
                  {quote.downloadPerDay === -1 ? '무제한' : `하루 ${quote.downloadPerDay}곡`} ·
                  화이트리스트 채널 {quote.maxWhitelistChannels}개
                  {storefront && !pcTest ? ' (한도 예시 · 신규 등록 요청 보류)' : ''} · 재생목록{' '}
                  {quote.maxPlaylists}개
                </p>
                <p className={styles.dateNote}>
                  약관 {quote.termsVersion} · 요금표 {quote.priceVersion} · 이용 범위{' '}
                  {quote.rightsVersion}
                </p>
              </>
            )}
            <p className={styles.dateNote}>
              {pcTest
                ? '표시된 다음 결제일과 금액, 이용 범위, 해지 방법은 정식 판매 조건을 확인하기 위한 예시입니다.'
                : quote
                  ? '결제 준비 시점에 계산한 예정일입니다. 실제 다음 결제일은 한국 시각 기준 첫 결제 승인일에 따라 정해집니다.'
                  : '결제 준비 시점에 계산한 예정일입니다. 실제 다음 결제일은 첫 결제가 완료되어 구독이 시작된 날짜를 기준으로 정해집니다.'}
            </p>
            <div className={styles.row}>
              <span className={styles.label}>해지 방법</span>
              <span className={styles.value}>
                {quote?.cancellationMethod ?? cancellationMethod}
              </span>
            </div>
          </>
        )}
      </div>

      {hasReturnContext && (
        <div className={styles.card}>
          <div className={styles.cardTitle}>{'등록 후 이어갈 플랜 변경'}</div>
          <div className={styles.row}>
            <span className={styles.label}>{'변경 대상'}</span>
            <span className={styles.value}>{returnPlan?.name}</span>
          </div>
          <div className={styles.row}>
            <span className={styles.label}>{'변경 결제 주기'}</span>
            <span className={styles.value}>{returnCycleLabel}</span>
          </div>
          <div className={styles.row}>
            <span className={styles.label}>{'등록 후 결제 예정 차액'}</span>
            <span className={styles.value}>
              {returnAmount === null ? '내 구독에서 다시 확인' : formatPrice(returnAmount)}
            </span>
          </div>
        </div>
      )}

      {paymentOrder && (
        <div className={styles.pgNotice}>
          <div className={styles.pgText}>{getCheckoutNotice(paymentOrder)}</div>
          {isB2TestMode() && (
            <div className={styles.pgText}>
              가오픈 종료 후 시험 구독과 라이선스는 초기화됩니다. {B2_LICENSE_NOTICE}{' '}
              {B2_USAGE_NOTICE} 정식 판매 조건의 기존 게시물 유지 조항은 가오픈에 적용되지 않습니다.
            </div>
          )}
        </div>
      )}

      {paymentOrder?.purpose === 'SUBSCRIBE' && (
        <fieldset className={styles.confirmations} disabled={submitting}>
          <legend className={styles.cardTitle}>
            {pcTest
              ? '시험용 구매 조건 확인 · 실제 청구 및 자동 갱신 없음'
              : isB2TestMode()
                ? '결제 전 필수 확인 (정식 판매 조건 미리보기)'
                : '결제 전 필수 확인'}
          </legend>
          {requiredChecks.map((item) => (
            <label key={item} className={styles.confirmation}>
              <input
                type="checkbox"
                required
                checked={checkedConfirmations.includes(item)}
                onChange={(event) => {
                  const checked = event.currentTarget.checked;
                  setCheckedConfirmations((items) =>
                    checked ? [...items, item] : items.filter((entry) => entry !== item),
                  );
                }}
              />
              <span>{item}</span>
            </label>
          ))}
        </fieldset>
      )}

      <div className={styles.providerPanel}>
        <div className={styles.providerHeader}>
          <span className={styles.providerTitle}>{'Toss 자동결제'}</span>
          <span className={styles.providerStatus}>
            {paymentOrder ? '준비 완료' : errorMessage ? '오류' : '준비 중'}
          </span>
        </div>
        {paymentOrder ? (
          <div className={styles.providerMeta}>
            <span>{paymentOrder.orderId}</span>
            <span>{paymentOrder.provider}</span>
          </div>
        ) : (
          <div className={styles.providerMeta}>
            {errorMessage ? '결제 주문 준비에 실패했습니다.' : '결제 주문을 준비 중입니다.'}
          </div>
        )}
        {errorMessage && <div className={styles.providerError}>{errorMessage}</div>}
      </div>

      <div className={styles.btnGroup}>
        <button
          className={styles.btnBack}
          onClick={() => navigate(pcTest ? '/' : '/subscriptions')}
        >
          {'돌아가기'}
        </button>
        {requiresCompanyCertification && (
          <button
            className={styles.btnBack}
            onClick={() => navigate('/company-certification/status')}
          >
            {'기업 인증 관리'}
          </button>
        )}
        {!pcTest &&
          !paymentOrder &&
          errorMessage &&
          !requiresCompanyCertification &&
          !canStartNewAttempt && (
            <button className={styles.btnBack} onClick={retryPrepare}>
              {'결제 준비 다시 시도'}
            </button>
          )}
        {!pcTest && !paymentOrder && canStartNewAttempt && (
          <button className={styles.btnPay} onClick={startNewPrepareAttempt}>
            {'새 결제 시도 시작'}
          </button>
        )}
        <button className={styles.btnPay} onClick={handleConfirm} disabled={!canConfirm}>
          {submitting
            ? '처리 중...'
            : isBillingAgreementOnly
              ? '카드 등록하기'
              : '결제수단 등록 및 첫 결제하기'}
        </button>
      </div>
    </div>
  );
}

function parseCallbackAmount(
  rawAmount: string | null,
  purpose: BillingPurpose | null,
): number | null {
  if (!purpose || !rawAmount || !/^\d+$/.test(rawAmount)) return null;
  const amount = Number(rawAmount);
  if (!Number.isSafeInteger(amount)) return null;
  if (purpose === 'BILLING_AGREEMENT') return amount === 0 ? 0 : null;
  return amount > 0 ? amount : null;
}

function getSingleSearchParam(searchParams: URLSearchParams, key: string): string | null {
  const values = searchParams.getAll(key);
  return values.length === 1 ? values[0] : null;
}

function toNonBlankString(value: string | null): string | null {
  return value && value.trim().length > 0 ? value : null;
}

interface BillingReturnContext {
  quoted: boolean;
  returnPlanId: number | null;
  returnUserType: UserType | null;
  returnCycle: BillingCycle | null;
  returnAmount: number | null;
}

function withBillingQuery(
  url: string,
  orderId: string,
  amount: number,
  purpose: BillingPurpose,
  context: BillingReturnContext,
): string {
  const next = new URL(url, window.location.origin);
  next.searchParams.set('orderId', orderId);
  next.searchParams.set('amount', String(amount));
  if (context.quoted) next.searchParams.set('purchase', '1');
  if (purpose !== 'SUBSCRIBE') {
    next.searchParams.set('purpose', purpose);
  }
  if (context.returnPlanId && context.returnUserType && context.returnCycle) {
    next.searchParams.set('returnPlanId', String(context.returnPlanId));
    next.searchParams.set('returnUserType', context.returnUserType);
    next.searchParams.set('returnBillingCycle', context.returnCycle);
    if (context.returnAmount !== null) {
      next.searchParams.set('returnAmount', String(context.returnAmount));
    }
  }
  return next.toString();
}

function toBillingCycle(value: string | null): BillingCycle | null {
  return value === 'MONTHLY' || value === 'YEARLY' ? value : null;
}

function toBillingPurpose(value: string | null): BillingPurpose | null {
  return value === 'SUBSCRIBE' || value === 'BILLING_AGREEMENT' ? value : null;
}

function toUserType(value: string | null): UserType | null {
  return value === 'INDIVIDUAL' || value === 'BUSINESS' ? value : null;
}

function toPositiveInteger(value: string | null): number | null {
  if (!value || !/^\d+$/.test(value)) return null;
  const parsed = Number(value);
  return Number.isSafeInteger(parsed) && parsed > 0 ? parsed : null;
}

function toOptionalNonNegativeInteger(value: string | null): number | null {
  if (value === null) return null;
  if (!/^\d+$/.test(value)) return null;
  const parsed = Number(value);
  return Number.isSafeInteger(parsed) ? parsed : null;
}

function getCheckoutMode(clientKey: unknown): PreparedCheckout['mode'] | null {
  if (typeof clientKey !== 'string' || !/^(test|live)_ck_[A-Za-z0-9_-]+$/.test(clientKey)) {
    return null;
  }
  return clientKey.startsWith('live_') ? 'live' : 'test';
}

function getCheckoutNotice(order: PreparedCheckout): string {
  if (pcTest)
    return '토스페이먼츠 TEST 카드 인증으로 이어집니다. 결제 조건과 갱신 동의는 이번 시험에만 사용합니다.';
  if (storefront) return '로컬 모의 승인으로 결제가 진행됩니다. 카드 입력과 실제 청구는 없습니다.';
  if (order.purpose === 'BILLING_AGREEMENT') {
    return order.mode === 'live'
      ? '토스페이먼츠에 실제 정기결제 카드를 다시 등록합니다. 지금 청구되는 금액은 0원입니다. 플랜 변경은 등록 후 내 구독에서 확정합니다.'
      : '토스페이먼츠 테스트 환경에서 카드 재등록을 연습합니다. 실제 청구는 없습니다.';
  }
  return order.mode === 'live'
    ? `카드 인증을 마치면 실제 첫 결제가 진행됩니다. 첫 구독료는 ${formatPrice(order.amount)}이며, 이후 자동갱신 조건을 충족하면 ${order.billingCycle === 'MONTHLY' ? '매월' : '매년'} 결제를 시도합니다.`
    : '토스페이먼츠 테스트 환경에서 첫 결제와 정기결제를 시험합니다. 실제 청구는 없습니다.';
}

function matchesPurchaseQuote(
  response: BillingAgreementPrepareResponse,
  mode: PreparedCheckout['mode'],
  plan: SubscriptionPlan,
): boolean {
  const quote = response.purchaseQuote;
  if (response.purpose !== 'SUBSCRIBE' || isB2TestMode()) return quote == null;
  if (quote == null) return mode === 'test';
  return (
    [
      quote.quoteId,
      quote.termsVersion,
      quote.priceVersion,
      quote.rightsVersion,
      quote.rightsScope,
    ].every(isNonBlank) &&
    plan.isActive === true &&
    quote.planName === plan.name &&
    isNonBlank(quote.planName) &&
    quote.userType === plan.userType &&
    (quote.rightsVersion !== previewRightsVersion || quote.rightsScope === planScope(plan)) &&
    quote.downloadPerDay === plan.downloadPerDay &&
    Number.isSafeInteger(quote.downloadPerDay) &&
    quote.downloadPerDay >= -1 &&
    quote.maxPlaylists === plan.maxPlaylists &&
    Number.isSafeInteger(quote.maxPlaylists) &&
    quote.maxPlaylists >= 0 &&
    quote.maxWhitelistChannels === plan.maxWhitelistChannels &&
    Number.isSafeInteger(quote.maxWhitelistChannels) &&
    quote.maxWhitelistChannels >= 0 &&
    quoteIsCurrent(response) &&
    response.amount > 0 &&
    response.checkout.successUrl === window.location.origin + '/subscriptions/checkout/success' &&
    response.checkout.failUrl === window.location.origin + '/subscriptions/checkout/fail' &&
    quote.monthlyListPrice === plan.priceMonthly &&
    Number.isSafeInteger(quote.monthlyListPrice) &&
    quote.monthlyListPrice > 0 &&
    Number.isSafeInteger(quote.nextAmount) &&
    quote.nextAmount > 0 &&
    quote.cancellationMethod === cancellationMethod &&
    quote.renewalConsent === renewalConsent &&
    Array.isArray(quote.confirmations) &&
    quote.confirmations.length === purchaseConfirmations.length &&
    purchaseConfirmations.every((text, index) => text === quote.confirmations[index])
  );
}

function isValidPreparedOrder(
  response: BillingAgreementPrepareResponse,
  subscriptionId: number,
  billingCycle: BillingCycle,
  purpose: BillingPurpose,
  expectedAmount: number,
): boolean {
  const checkout = response.checkout;
  return (
    isNonBlank(response.orderId) &&
    response.provider === 'TOSS' &&
    response.purpose === purpose &&
    response.agreementStatus === 'READY' &&
    response.subscriptionId === subscriptionId &&
    response.billingCycle === billingCycle &&
    Number.isSafeInteger(response.amount) &&
    response.amount === expectedAmount &&
    response.currency === 'KRW' &&
    (purpose !== 'SUBSCRIBE' || isCalendarDate(response.expectedNextBillingDate)) &&
    isUsableExpiry(response.expiresAt) &&
    checkout?.type === 'TOSS_BILLING_AUTH' &&
    checkout.method === 'CARD' &&
    isNonBlank(checkout.customerKey) &&
    isUsableCheckoutUrl(checkout.successUrl) &&
    isUsableCheckoutUrl(checkout.failUrl)
  );
}

function isNonBlank(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0;
}

function isUsableExpiry(value: unknown): value is string {
  return isNonBlank(value) && Number.isFinite(Date.parse(value));
}

function isUsableCheckoutUrl(value: unknown): value is string {
  if (!isNonBlank(value)) return false;
  try {
    const parsed = new URL(value);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

function getBillingCycleLabel(cycle: 'MONTHLY' | 'YEARLY'): string {
  return cycle === 'MONTHLY' ? '월간' : '연간';
}

function buildReturnUrl(
  planId: number | null,
  userType: UserType | null,
  cycle: BillingCycle | null,
): string | null {
  if (!planId || !userType || !cycle) return null;
  const params = new URLSearchParams({
    planId: String(planId),
    userType,
    billingCycle: cycle,
  });
  return `/subscriptions/manage?${params.toString()}`;
}
