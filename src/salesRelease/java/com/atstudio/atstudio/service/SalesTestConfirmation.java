package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.dto.payment.BillingAgreementConfirmRequest;
import com.atstudio.atstudio.dto.payment.BillingAgreementConfirmResponse;
import com.atstudio.atstudio.dto.payment.BillingAgreementPrepareRequest;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import org.aopalliance.intercept.MethodInterceptor;
import org.aopalliance.intercept.MethodInvocation;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.aop.support.StaticMethodMatcherPointcut;
import org.springframework.context.ApplicationContext;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.ScheduledAnnotationBeanPostProcessor;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.server.ResponseStatusException;

import java.lang.reflect.Method;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.util.HexFormat;
import java.util.List;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.BiConsumer;

/**
 * Explicitly registered only for an isolated, initially order-free database. The current
 * call carries identity between the synchronous service, transaction and connector. The
 * durable limit is the locked order's committed attempt, never the lifetime of this object.
 */
public final class SalesTestConfirmation implements MethodInterceptor {
    private static final BigDecimal PRICE = BigDecimal.valueOf(9900);
    private static final String CALLBACK = "http://127.0.0.1:19413/subscriptions/checkout/";
    private final ApplicationContext context;
    private final String gmail;
    private final String clientPin;
    private final String secretPin;
    private final BiConsumer<Long, String> paid;
    private final ThreadLocal<Attempt> current = new ThreadLocal<>();
    private final AtomicBoolean preparing = new AtomicBoolean();

    private static final class Attempt {
        final long owner;
        final BillingAgreementConfirmRequest request;
        boolean issueReady;
        String issuedKey;
        boolean chargeReady;

        Attempt(long owner, BillingAgreementConfirmRequest request) {
            this.owner = owner;
            this.request = request;
        }
    }

    public SalesTestConfirmation(ApplicationContext context, String gmail, boolean adultAttested,
                                 String clientPin, String secretPin, BiConsumer<Long, String> paid) {
        require(adultAttested && gmail != null && gmail.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com")
                && clientPin != null && clientPin.matches("[0-9a-f]{64}")
                && secretPin != null && secretPin.matches("[0-9a-f]{64}") && paid != null);
        this.context = context;
        this.gmail = gmail;
        this.clientPin = clientPin;
        this.secretPin = secretPin;
        this.paid = paid;
    }

    public DefaultPointcutAdvisor advisor() {
        return new DefaultPointcutAdvisor(new StaticMethodMatcherPointcut() {
            @Override public boolean matches(Method method, Class<?> type) {
                String name = method.getName();
                if (BillingAgreementApplicationService.class.isAssignableFrom(type)) {
                    return name.equals("prepareBillingAgreement") || name.equals("confirmBillingAgreement");
                }
                if (SalesOrderEvidence.class.isAssignableFrom(type)) {
                    return name.equals("accept") || name.equals("checkCallback") || name.equals("checkAccepted");
                }
                return TossBillingProvider.class.isAssignableFrom(type)
                        && method.getDeclaringClass() != Object.class
                        && !name.equals("getProviderType") && !name.equals("supportsPureDeterministicPrepare");
            }
        }, this);
    }

    @Override public Object invoke(MethodInvocation call) throws Throwable {
        Object[] args = call.getArguments();
        return switch (call.getMethod().getName()) {
            case "prepareBillingAgreement" -> {
                long owner = owner((CustomUserDetails) args[0]);
                var request = (BillingAgreementPrepareRequest) args[1];
                validOrder(request != null && Long.valueOf(1).equals(request.subscriptionId())
                        && request.billingCycle() == BillingCycle.MONTHLY && request.purpose() == PaymentPurpose.SUBSCRIBE);
                String key = keys().billingAgreementPrepare(owner, (String) args[2]);
                // pc-started admits one app per fixture. Keep its ledger check and the separate
                // prepare transactions together so two tabs cannot both see an empty ledger.
                validOrder(preparing.compareAndSet(false, true));
                try {
                    var existing = db().queryForList("SELECT command_key FROM payment_orders LIMIT 2", String.class);
                    validOrder(existing.isEmpty() || existing.equals(List.of(key)));
                    yield call.proceed();
                } finally {
                    preparing.set(false);
                }
            }
            case "prepareAgreement" -> {
                verifyMerchant();
                yield call.proceed(); // Toss constructs the checkout descriptor locally.
            }
            case "accept" -> {
                require(args[0] instanceof Long id && id == verifiedBuyer());
                yield call.proceed();
            }
            case "confirmBillingAgreement" -> confirm(call, owner((CustomUserDetails) args[0]),
                    (BillingAgreementConfirmRequest) args[1]);
            case "checkCallback", "checkAccepted" -> checkLocked(call, (PaymentOrder) args[0]);
            case "confirmAgreement" -> issue(call, (BillingAgreementConfirmCommand) args[0]);
            case "charge" -> charge(call, (BillingChargeCommand) args[0]);
            case "isLookupConfigured" -> false;
            default -> throw refused(); // Includes cleanup, lookup and refund.
        };
    }

    private Object confirm(MethodInvocation call, long owner, BillingAgreementConfirmRequest request) throws Throwable {
        validOrder(current.get() == null && request != null && request.orderId() != null
                && request.orderId().matches("ATS-BILL-[0-9]{8}-[A-F0-9]{8}")
                && request.customerKey() != null && request.customerKey().matches("ats_billing_[A-Za-z0-9_-]{32}")
                && request.amount() != null && PRICE.compareTo(request.amount()) == 0
                && request.authKey() != null && request.authKey().matches("[!-~]{1,2048}"));
        try {
            keys().requireCanonicalBillingAgreementPrepareKey(request.quoteId());
        } catch (IllegalArgumentException invalid) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
        }
        current.set(new Attempt(owner, request));
        BillingAgreementConfirmResponse result;
        try {
            result = (BillingAgreementConfirmResponse) call.proceed();
        } finally {
            current.remove();
        }
        require(result != null && request.orderId().equals(result.orderId())
                && result.orderStatus() == PaymentOrderStatus.DONE && result.provider() == PaymentProviderType.TOSS);
        paid.accept(owner, result.orderId());
        return result;
    }

    private Object checkLocked(MethodInvocation call, PaymentOrder order) throws Throwable {
        Attempt attempt = current.get();
        require(attempt != null && TransactionSynchronizationManager.isActualTransactionActive());
        var user = order.getUser();
        var plan = order.getSubscription();
        var agreement = order.getBillingAgreement();
        validOrder(attempt.owner == user.getId() && gmail.equals(user.getEmail()) && user.isVerified()
                && user.getRole() == UserRole.USER && user.getUserType() == UserType.INDIVIDUAL
                && !user.isDeleted() && user.isProfileComplete() && plan.getId() == 1
                && "STANDARD".equals(plan.getName()) && plan.getUserType() == UserType.INDIVIDUAL
                && order.getBillingCycle() == BillingCycle.MONTHLY && order.getPurpose() == PaymentPurpose.SUBSCRIBE
                && order.getProvider() == PaymentProviderType.TOSS && agreement.getProvider() == PaymentProviderType.TOSS
                && agreement.getBillingKeyCleanupStatus() == BillingKeyCleanupStatus.NONE
                && attempt.request.orderId().equals(order.getOrderId()) && attempt.request.customerKey().equals(agreement.getProviderCustomerKey())
                && PRICE.compareTo(order.getAmount()) == 0 && "KRW".equals(order.getCurrency()));
        if (call.getMethod().getName().equals("checkCallback")) {
            if (order.getStatus() == PaymentOrderStatus.PROCESSING
                    || order.getStatus() == PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION
                    || order.getStatus() == PaymentOrderStatus.PROVIDER_SUCCEEDED) {
                throw new ResponseStatusException(HttpStatus.CONFLICT, "승인 결과 확인 대기 중입니다.");
            }
            // A current read after the agreement lock. Reject a second order even after a failed first attempt.
            validOrder(attempt.request.quoteId().equals(call.getArguments()[1])
                    && order.getStatus() == PaymentOrderStatus.IN_PROGRESS && order.getProviderAttempt() == 0
                    && order.getProviderIdempotencyKey() == null && order.getPgTransactionId() == null
                    && order.getProcessingStartedAt() == null && order.getConfirmedAt() == null
                    && db().queryForList("SELECT order_id FROM payment_orders LIMIT 2 FOR UPDATE", String.class)
                            .equals(List.of(order.getOrderId())));
            return call.proceed();
        }
        // Keep the normal quote, exact wording, acceptance, ownership and expiry checks.
        Object checked = call.proceed();
        validOrder(db().queryForList("""
                SELECT quote_id FROM sales_order_quote WHERE order_id=? AND next_amount=9900 FOR UPDATE
                """, String.class, order.getOrderId()).equals(List.of(attempt.request.quoteId())));
        if (order.getStatus() == PaymentOrderStatus.IN_PROGRESS) {
            attempt.issueReady = true;
        } else {
            require(order.getStatus() == PaymentOrderStatus.PROCESSING && order.getProviderAttempt() == 1
                    && attempt.issuedKey != null && initialKey(attempt).equals(order.getProviderIdempotencyKey()));
            attempt.chargeReady = true;
        }
        return checked;
    }

    private Object issue(MethodInvocation call, BillingAgreementConfirmCommand command) throws Throwable {
        Attempt attempt = committed();
        require(attempt.issueReady && attempt.request.authKey().equals(command.authKey())
                && attempt.request.customerKey().equals(command.providerCustomerKey()));
        attempt.issueReady = false;
        var result = (BillingAgreementConfirmResult) call.proceed();
        if (result != null && result.success()) {
            require("CARD".equals(result.payMethod()) || "카드".equals(result.payMethod()));
            attempt.issuedKey = result.billingKey();
        }
        return result;
    }

    private Object charge(MethodInvocation call, BillingChargeCommand command) throws Throwable {
        Attempt attempt = committed();
        require(attempt.chargeReady && attempt.issuedKey.equals(command.billingKey())
                && attempt.request.customerKey().equals(command.providerCustomerKey())
                && attempt.request.orderId().equals(command.orderId()) && PRICE.compareTo(command.amount()) == 0
                && initialKey(attempt).equals(command.idempotencyKey()));
        attempt.chargeReady = false;
        call.getArguments()[0] = new BillingChargeCommand(command.billingKey(), command.providerCustomerKey(),
                command.orderId(), "STANDARD recurring subscription", PRICE, null, null, command.idempotencyKey());
        return call.proceed();
    }

    private Attempt committed() {
        Attempt attempt = current.get();
        require(attempt != null && !TransactionSynchronizationManager.isActualTransactionActive());
        verifyMerchant();
        require(verifiedBuyer() == attempt.owner && db().queryForList("""
                SELECT order_id FROM payment_orders WHERE user_id=? AND status='PROCESSING'
                  AND provider_attempt=1 AND provider_idempotency_key=? AND pg_transaction_id IS NULL
                """, String.class, attempt.owner, initialKey(attempt)).equals(List.of(attempt.request.orderId())));
        return attempt;
    }

    private String initialKey(Attempt attempt) {
        return keys().billingInitialAttempt(attempt.request.orderId(), 1);
    }

    private long owner(CustomUserDetails user) {
        verifyMerchant();
        require(user != null && user.getId() != null && user.getId() > 0 && user.isEnabled()
                && user.isProfileComplete() && user.getRole() == UserRole.USER && gmail.equals(user.getEmail())
                && verifiedBuyer() == user.getId());
        return user.getId();
    }

    private long verifiedBuyer() {
        return db().query("""
                SELECT id,email FROM users WHERE email=? AND is_verified AND NOT is_deleted
                    AND role='USER' AND user_type='INDIVIDUAL'
                """, rs -> {
            require(rs.next() && gmail.equals(rs.getString("email")));
            long id = rs.getLong("id");
            require(id > 0 && !rs.next());
            return id;
        }, gmail);
    }

    public void verifyMerchant() {
        var properties = context.getBean(PaymentProperties.class);
        var toss = properties.getToss();
        var billing = properties.getBilling();
        var defaults = new PaymentProperties.Billing();
        require(!B2TestRelease.packaged() && "false".equals(context.getEnvironment().getProperty("app.background-tasks.enabled"))
                && LocalDate.now(PilotAccess.SEOUL).toString().equals(context.getEnvironment().getProperty("sales.pc.usage-date"))
                && context.getBeanNamesForType(ScheduledAnnotationBeanPostProcessor.class).length == 0
                && context.getBeanNamesForType(RecurringPaymentProvider.class).length == 1
                && toss != null && billing != null && pinned(toss.getClientKey(), "ck", clientPin)
                && pinned(toss.getSecretKey(), "sk", secretPin)
                && (CALLBACK + "success").equals(billing.getAuthSuccessUrl())
                && (CALLBACK + "fail").equals(billing.getAuthFailUrl())
                && defaults.getIssueUrl().equals(billing.getIssueUrl()) && defaults.getChargeUrl().equals(billing.getChargeUrl()));
    }

    private static boolean pinned(String key, String type, String pin) {
        if (key == null || !key.matches("test_" + type + "_[A-Za-z0-9_-]+") || key.endsWith("_local_inert")) return false;
        try {
            return MessageDigest.isEqual(HexFormat.of().parseHex(pin),
                    MessageDigest.getInstance("SHA-256").digest(key.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException impossible) {
            throw refused();
        }
    }

    private JdbcTemplate db() { return context.getBean(JdbcTemplate.class); }
    private PaymentCommandKeyFactory keys() { return context.getBean(PaymentCommandKeyFactory.class); }

    private static void require(boolean condition) {
        if (!condition) throw refused();
    }

    private static void validOrder(boolean condition) {
        if (!condition) throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
    }

    private static IllegalStateException refused() {
        return new IllegalStateException("Restricted TEST order unavailable or already claimed");
    }
}
