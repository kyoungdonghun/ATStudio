package com.atstudio.atstudio.config;

import com.atstudio.atstudio.dto.payment.BillingAgreementConfirmRequest;
import com.atstudio.atstudio.dto.payment.BillingAgreementPrepareRequest;
import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.BillingAgreementApplicationService;
import com.atstudio.atstudio.service.PaymentCommandTransactionService;
import com.atstudio.atstudio.service.SalesRecordingController;
import com.atstudio.atstudio.service.UserService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.aopalliance.intercept.MethodInterceptor;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.aop.support.StaticMethodMatcherPointcut;
import org.springframework.core.env.Environment;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.support.RequestContextUtils;

import java.io.IOException;
import java.lang.reflect.Method;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.util.HexFormat;
import java.util.Map;

/** Local rehearsal only. No real customer, original, SMTP endpoint or billing endpoint. */
final class SalesJourney {
    static final String ID = "ats-local-14r-20261220";
    static final String ANNUAL_ID = "ats-local-16-20261220";

    static final String PRICING_ID = "ats-local-18-20261220";
    static final String PRICING_PIN = "c7c4e08b1550de854ae2626cd8b886252971ea6be6f68468098c1c45ef0e7f3e";
    static final String SELF = "/api/user-subscriptions/me";
    static final String RESUME = SELF + "/reactivate";
    static final String DECISION = "/api/user-subscriptions/me/price-changes/{changeId}/decision";

    private static boolean annual(String id) {
        return ANNUAL_ID.equals(id) || PRICING_ID.equals(id);
    }

    static boolean supports(String id) {
        return ID.equals(id) || annual(id);
    }

    static final String PIN = "9cb5442ea21a3b36922def00b55d34c6a488a85e4453f15f85f3bff70d087b8f";
    private static final String WAVE = "81fd3fb74688f7a9d9cd5392d1e4dfa68354ced183bb074c8d263eecb7089128";
    private static final ZoneId SEOUL = ZoneId.of("Asia/Seoul");
    private static final com.fasterxml.jackson.databind.ObjectReader CHARGE =
            new com.fasterxml.jackson.databind.ObjectMapper().reader()
                    .with(com.fasterxml.jackson.databind.DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
                    .with(com.fasterxml.jackson.databind.DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

    static String port(String value) {
        if (value == null || !value.matches("[1-9][0-9]{3,4}") ||
                Integer.parseInt(value)<1025 || Integer.parseInt(value)>65535)
            throw new IllegalArgumentException("Missing local test port");
        return value;
    }

    static void configure(Map<String,Object> p, Map<String,String> input) {
        String mock = "http://127.0.0.1:" + port(input.get("ATS_14_TOSS_PORT"));
        p.put("spring.mail.port", port(input.get("ATS_14_MAIL_PORT")));
        p.put("app.mail.from", "noreply@example.invalid");
        p.put("app.mail.base-url", "http://127.0.0.1:18084");
        p.put("app.mail.billing.enabled","true");
        p.put("app.mail.billing.contact-email","operator@example.invalid");
        p.put("app.payment.billing.issue-url",mock + "/issue");
        p.put("app.payment.billing.charge-url",mock + "/charge/{billingKey}");
        p.put("app.payment.billing.delete-url",mock + "/delete/{billingKey}");
    }

    static boolean local(Environment env) {
        String mail = port(env.getProperty("spring.mail.port"));
        String issue = env.getRequiredProperty("app.payment.billing.issue-url");
        if (!issue.matches("http://127[.]0[.]0[.]1:[1-9][0-9]{3,4}/issue")) return false;
        String payment = port(issue.substring(issue.lastIndexOf(':')+1,issue.lastIndexOf('/')));
        return !payment.equals(mail)
                && issue.replace("/issue","/charge/{billingKey}").equals(env.getProperty("app.payment.billing.charge-url"))
                && issue.replace("/issue","/delete/{billingKey}").equals(env.getProperty("app.payment.billing.delete-url"));
    }

    static boolean buyer(RegisterRequest r) {
        return "buyer@example.invalid".equals(r.getEmail()) && "Buyer14".equals(r.getNickname())
                && "010-0000-0014".equals(r.getPhonePersonal())
                && "INDIVIDUAL".equals(String.valueOf(r.getUserType())) && "EDITOR".equals(String.valueOf(r.getJob()))
                && Boolean.TRUE.equals(r.getAdultConfirmed()) && Boolean.FALSE.equals(r.getMarketingAgreed())
                && r.getPhoneCompany()==null && r.getCompanyName()==null;
    }

    // Reject outside-fixture values before creating an order or claiming a provider attempt.
    // The normal transaction still checks the owner, quote, consent, customer key and amount.
    static DefaultPointcutAdvisor commandGuard(String id) {
        if (!supports(id)) throw new IllegalArgumentException("Unknown journey");
        boolean annual = annual(id);
        var pointcut = new StaticMethodMatcherPointcut() {
            @Override public boolean matches(Method method, Class<?> type) {
                return switch (method.getName()) {
                    case "register" -> UserService.class.isAssignableFrom(type);
                    case "prepareBillingAgreement", "confirmBillingAgreement" ->
                            BillingAgreementApplicationService.class.isAssignableFrom(type);
                    default -> false;
                };
            }
        };
        MethodInterceptor verify = call -> {
            Object[] args = call.getArguments();
            boolean valid = switch (call.getMethod().getName()) {
                case "register" -> args.length == 1 && args[0] instanceof RegisterRequest r && buyer(r);
                case "prepareBillingAgreement" -> args.length == 3 && args[1] instanceof BillingAgreementPrepareRequest r
                        && Long.valueOf(1).equals(r.subscriptionId()) && (r.billingCycle() == BillingCycle.MONTHLY
                            || annual && r.billingCycle() == BillingCycle.YEARLY)
                        && r.purpose() == PaymentPurpose.SUBSCRIBE;
                case "confirmBillingAgreement" -> args.length == 2 && args[1] instanceof BillingAgreementConfirmRequest r
                        && "mock-journey-14".equals(r.authKey()) && r.quoteId() != null && !r.quoteId().isBlank()
                        && r.amount() != null && (BigDecimal.valueOf(9900).compareTo(r.amount()) == 0
                            || annual && BigDecimal.valueOf(99000).compareTo(r.amount()) == 0);
                default -> false;
            };
            if (!valid) throw new ResponseStatusException(HttpStatus.FORBIDDEN);
            return call.proceed();
        };
        return new DefaultPointcutAdvisor(pointcut, verify);
    }

    static boolean fixture(Path receipt, JdbcTemplate db) throws IOException {
        Path wave = receipt.getParent().resolve("public/tracks/audio/source.wav");
        if (!wave.equals(wave.toRealPath()) || Files.size(wave)>512000 ||
                !Boolean.TRUE.equals(db.queryForObject("""
                    SELECT COUNT(*)=1 AND SUM(id=1 AND is_active=1 AND audio_generation=2
                        AND BINARY audio_file='tracks/audio/source.wav')=1 FROM tracks
                    """, Boolean.class))) return false;
        try {
            return WAVE.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(wave))));
        } catch (NoSuchAlgorithmException e) { throw new IllegalStateException(e); }
    }

    // This local fixture permits catalog changes only after the original purchase.
    // Delivery still goes through the transactional SalesLicenseEvidence checks.
    static boolean paidAccess(JdbcTemplate db, long buyer, LocalDate today) {
        return paidAccess(db,buyer,today,false);
    }

    record Purchase(String order, String key, long agreement, long pass, String cycle,
                            LocalDate end, LocalDate validUntil, String replacement, boolean current) {}

    static boolean paidAccess(JdbcTemplate db, long buyer, LocalDate today, boolean allowRenewal) {
        var proofs = db.query("""
                SELECT e.replaced_by,e.valid_until,o.billing_agreement_id,d.user_subscription_id,
                    (s.started_at=d.starts_on AND s.expires_at=d.ends_on) AS original_period,
                    o.order_id,o.provider_payload,o.pg_transaction_id,p.pg_transaction_id AS payment_key,
                    q.amount,q.billing_cycle,c.accepted_at,r.approved_at,r.confirmed_kst,d.starts_on,d.ends_on
                FROM sales_order_quote q
                JOIN sales_order_consent c ON c.quote_id=q.quote_id AND c.confirmation_mask=31
                    AND c.renewal_accepted=TRUE AND c.accepted_at>=q.quoted_at AND c.accepted_at<q.expires_at
                JOIN sales_order_period d ON d.quote_id=q.quote_id AND d.ends_on=q.next_date
                JOIN payment_orders o ON o.order_id=q.order_id AND o.user_id=q.user_id
                    AND o.user_subscription_id=d.user_subscription_id AND o.subscription_id=q.subscription_id
                    AND o.purpose='SUBSCRIBE' AND o.status='DONE' AND o.billing_cycle=q.billing_cycle
                    AND o.amount=q.amount AND o.currency=q.currency
                JOIN subscription_payments p ON p.payment_order_id=o.id AND p.user_subscription_id=d.user_subscription_id
                    AND p.provider=o.provider AND o.provider='TOSS' AND p.billing_agreement_id=o.billing_agreement_id
                    AND p.payment_status='DONE' AND p.user_id=q.user_id AND p.amount=q.amount
                    AND p.billing_cycle=q.billing_cycle AND p.subscription_id=q.subscription_id
                JOIN sales_payment_period r ON r.order_id=q.order_id AND r.user_id=q.user_id
                    AND r.user_subscription_id=d.user_subscription_id AND r.subscription_id=q.subscription_id
                    AND r.purpose='SUBSCRIBE' AND r.billing_cycle=q.billing_cycle AND r.currency=q.currency
                    AND r.amount=q.amount AND r.monthly_list_price=q.monthly_list_price AND r.price_version=q.price_version
                    AND r.plan_name=q.plan_name AND r.user_type=q.user_type AND r.download_per_day=q.download_per_day
                    AND r.rights_scope=q.rights_scope AND r.rights_version=q.rights_version AND r.terms_version=q.terms_version
                    AND r.starts_on=d.starts_on AND r.ends_on=d.ends_on AND r.approved_at IS NOT NULL
                JOIN sales_entitlement e ON e.order_id=q.order_id AND e.user_subscription_id=d.user_subscription_id
                    AND e.revoked=FALSE AND e.cycle_start=d.starts_on
                    AND e.valid_from=d.starts_on
                JOIN user_subscriptions s ON s.id=d.user_subscription_id AND s.user_id=q.user_id
                    AND s.status IN ('ACTIVE','CANCELLED') AND s.billing_cycle=q.billing_cycle AND s.subscription_id=q.subscription_id
                WHERE q.user_id=? AND q.subscription_id=1 AND q.plan_name='STANDARD' AND q.user_type='INDIVIDUAL'
                    AND q.currency='KRW' AND q.next_amount=q.amount AND q.monthly_list_price=9900
                    AND q.download_per_day=5 AND d.starts_on<=?
                    AND ((q.billing_cycle='MONTHLY' AND q.amount=9900) OR (q.billing_cycle='YEARLY' AND q.amount=99000))
                """, (rs, row) -> matchesApproval(rs,false) ? new Purchase(rs.getString("order_id"),
                        rs.getString("payment_key"),rs.getLong("billing_agreement_id"),rs.getLong("user_subscription_id"),
                        rs.getString("billing_cycle"),rs.getObject("ends_on",LocalDate.class),
                        rs.getObject("valid_until",LocalDate.class),rs.getString("replaced_by"),
                        rs.getBoolean("original_period")) : null, buyer, today);
        if (proofs.size()!=1 || proofs.get(0)==null) return false;
        var prior = proofs.get(0);
        if (prior.replacement()==null) return prior.current() && prior.end().equals(prior.validUntil())
                && !today.isAfter(prior.end());
        return allowRenewal && !prior.current() && !prior.replacement().equals(prior.order())
                && renewal(db,buyer,today,prior);
    }

    // One unchanged-plan renewal. A late approval leaves a gap, never backdated delivery.
    private static boolean renewal(JdbcTemplate db, long buyer, LocalDate today, Purchase prior) {
        var proofs = db.query("""
                SELECT o.order_id,o.provider_payload,o.pg_transaction_id,p.pg_transaction_id AS payment_key,
                    r.amount,r.billing_cycle,r.approved_at,r.confirmed_kst,r.starts_on,r.ends_on,e.valid_from
                FROM sales_order_terms t
                JOIN sales_payment_period r ON r.order_id=t.order_id AND r.user_id=t.user_id
                    AND r.user_subscription_id=t.user_subscription_id AND r.subscription_id=t.subscription_id
                    AND r.purpose=t.purpose AND r.billing_cycle=t.billing_cycle AND r.currency=t.currency
                    AND r.amount=t.amount AND r.monthly_list_price=t.monthly_list_price AND r.price_version=t.price_version
                    AND r.plan_name=t.plan_name AND r.user_type=t.user_type AND r.download_per_day=t.download_per_day
                    AND r.rights_scope=t.rights_scope AND r.rights_version=t.rights_version AND r.terms_version=t.terms_version
                    AND r.starts_on=t.priced_on AND r.approved_at IS NOT NULL
                JOIN payment_orders o ON o.order_id=t.order_id AND o.user_id=t.user_id
                    AND o.user_subscription_id=t.user_subscription_id AND o.subscription_id=t.subscription_id
                    AND o.purpose=t.purpose AND o.status='DONE' AND o.billing_cycle=t.billing_cycle
                    AND o.amount=t.amount AND o.currency=t.currency AND o.billing_period_start=t.priced_on
                    AND o.provider_attempt BETWEEN 1 AND 3 AND o.billing_agreement_id=?
                JOIN subscription_payments p ON p.payment_order_id=o.id AND p.user_subscription_id=t.user_subscription_id
                    AND p.provider=o.provider AND o.provider='TOSS' AND p.billing_agreement_id=o.billing_agreement_id
                    AND p.payment_status='DONE' AND p.user_id=t.user_id AND p.amount=t.amount
                    AND p.billing_cycle=t.billing_cycle AND p.subscription_id=t.subscription_id
                JOIN sales_entitlement e ON e.order_id=t.order_id AND e.user_subscription_id=t.user_subscription_id
                    AND e.revoked=FALSE AND e.replaced_by IS NULL AND e.cycle_start=r.starts_on AND e.valid_until=r.ends_on
                JOIN user_subscriptions s ON s.id=t.user_subscription_id AND s.user_id=t.user_id
                    AND s.status IN ('ACTIVE','CANCELLED') AND s.billing_cycle=t.billing_cycle AND s.subscription_id=t.subscription_id
                    AND s.started_at=r.starts_on AND s.expires_at=r.ends_on
                WHERE t.order_id=? AND t.user_id=? AND t.user_subscription_id=? AND t.billing_cycle=? AND t.priced_on=?
                    AND t.purpose='RENEWAL' AND t.subscription_id=1 AND t.plan_name='STANDARD' AND t.user_type='INDIVIDUAL'
                    AND t.currency='KRW' AND t.monthly_list_price=9900 AND t.download_per_day=5
                    AND ((t.billing_cycle='MONTHLY' AND t.amount=9900) OR (t.billing_cycle='YEARLY' AND t.amount=99000))
                    AND ? BETWEEN e.valid_from AND e.valid_until
                """, (rs,row) -> prior.replacement().equals(rs.getString("order_id"))
                        && !prior.key().equals(rs.getString("payment_key"))
                        && prior.end().minusDays(prior.end().equals(rs.getObject("valid_from",LocalDate.class)) ? 1 : 0)
                            .equals(prior.validUntil()) && matchesApproval(rs,true),
                prior.agreement(),prior.replacement(),buyer,prior.pass(),prior.cycle(),prior.end(),today);
        return proofs.size() == 1 && proofs.get(0);
    }

    // The fixture stores a sanitized charge response. Compare instants, since UTC and
    // Seoul timestamps may encode the same confirmation on different calendar days.
    private static boolean matchesApproval(ResultSet rs, boolean renewal) throws SQLException {
        String payload = rs.getString("provider_payload");
        String key = rs.getString("pg_transaction_id");
        if (payload == null || key == null || key.isBlank() || !key.equals(key.strip())
                || !key.equals(rs.getString("payment_key"))) return false;
        try {
            var receipt = CHARGE.readTree(payload);
            if (receipt == null || !"DONE".equals(receipt.path("status").textValue())
                    // TossBillingProvider retains the key for a direct charge and KRW for a
                    // reconciled lookup. Both paths persist the key on the order and payment.
                    || ((receipt.has("currency") || !receipt.has("paymentKey"))
                         && !"KRW".equals(receipt.path("currency").textValue()))
                    || (receipt.has("paymentKey") && !key.equals(receipt.path("paymentKey").textValue()))
                    || !rs.getString("order_id").equals(receipt.path("orderId").textValue())
                    || !receipt.path("totalAmount").isIntegralNumber()
                    || receipt.path("totalAmount").decimalValue().compareTo(rs.getBigDecimal("amount")) != 0
                    || !receipt.path("approvedAt").isTextual()) return false;
            var approval = OffsetDateTime.parse(rs.getString("approved_at")).toInstant();
            var time = LocalDateTime.ofInstant(approval, SEOUL);
            var confirmed = rs.getObject("confirmed_kst", LocalDateTime.class);
            var start = rs.getObject("starts_on", LocalDate.class);
            var cycle = BillingCycle.valueOf(rs.getString("billing_cycle"));
            return approval.equals(OffsetDateTime.parse(receipt.path("approvedAt").textValue()).toInstant())
                    && confirmed != null && !time.isAfter(confirmed)
                    && !confirmed.isAfter(LocalDateTime.now(SEOUL))
                    && (renewal ? time.toLocalDate().equals(rs.getObject("valid_from",LocalDate.class))
                        && !time.toLocalDate().isBefore(start)
                        && !time.toLocalDate().isAfter(start.plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS))
                        : start.equals(time.toLocalDate()) && !time.isBefore(rs.getObject("accepted_at", LocalDateTime.class)))
                    && cycle.nextBillingDate(start).equals(rs.getObject("ends_on", LocalDate.class));
        } catch (IOException | DateTimeException | IllegalArgumentException invalid) {
            return false;
        }
    }

    static boolean allowedCatalog(JdbcTemplate db, long userId, String id, boolean member, boolean download) {
        return allowedCatalog(db, userId, id, member, download, false, false);
    }

    private static boolean allowedCatalog(JdbcTemplate db, long userId, String id, boolean member,
                                          boolean download, boolean pricing, boolean resume) {
        Integer mode = db.queryForObject("""
                SELECT COALESCE(MAX(CASE
                    WHEN price_monthly=9900 AND (? OR price_yearly=99000)
                        AND NOT EXISTS (SELECT 1 FROM subscription_price_changes WHERE subscription_id=1) THEN 1
                    WHEN price_monthly BETWEEN 1 AND 99999999 AND price_monthly=FLOOR(price_monthly)
                        AND price_yearly BETWEEN 1 AND 99999999 AND price_yearly=FLOOR(price_yearly) THEN 2
                    ELSE 0 END),0)
                FROM subscriptions WHERE id=1 AND is_active=1 AND BINARY name='STANDARD'
                    AND user_type='INDIVIDUAL' AND download_per_day=5
                    AND EXISTS (SELECT 1 FROM users WHERE id=? AND id>2 AND role='USER'
                        AND user_type='INDIVIDUAL' AND is_verified=1 AND is_deleted=0
                        AND BINARY email='buyer@example.invalid')
                """,Integer.class,ID.equals(id),userId);
        if (!supports(id) || mode == null || (mode != 1 && mode != 2)) return false;
        if (resume && mode != 1) return false;
        if (pricing) return PRICING_ID.equals(id) && decisionProof(db,userId,LocalDate.now(SEOUL));
        if (mode == 1 && (!download || ID.equals(id))) {
            // The initial /me query must still reach the normal "no subscription" handler.
            if (!member || ID.equals(id) || Boolean.TRUE.equals(db.queryForObject(
                    "SELECT COUNT(*)=0 FROM user_subscriptions WHERE user_id=?", Boolean.class, userId))) return true;
        }
        return annual(id) && (member || download)
                && paidAccess(db,userId,LocalDate.now(SEOUL),PRICING_ID.equals(id));
    }

    // During a failed renewal the final paid day proves the prior purchase only.
    // Neither /me nor downloads may use this date in place of today's access check.
    static boolean decisionProof(JdbcTemplate db, long userId, LocalDate today) {
        var paidUntil = db.queryForList("SELECT expires_at FROM user_subscriptions WHERE user_id=?",
                LocalDate.class,userId);
        if (paidUntil.isEmpty()) return true; // No subscription means an empty GET. POST also requires eligibleDecision.
        if (paidUntil.size() != 1 || paidUntil.get(0) == null) return false;
        LocalDate end = paidUntil.get(0);
        return !today.isAfter(end.plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS))
                && paidAccess(db,userId,today.isAfter(end) ? end : today,true);
    }

    private static boolean eligibleDecision(JdbcTemplate db, long userId) {
        return Boolean.TRUE.equals(db.queryForObject("""
                SELECT COUNT(*)=1 FROM user_subscriptions s JOIN billing_agreements b ON b.user_id=s.user_id
                WHERE s.user_id=? AND s.status='ACTIVE' AND s.subscription_id=1
                  AND b.provider='TOSS' AND b.status='ACTIVE' AND b.next_billing_at=s.expires_at
                """,Boolean.class,userId));
    }

    static boolean eligibleRenewalChange(JdbcTemplate db, long buyer, boolean resume) {
        // MySQL compares payment IDs case-insensitively. Require one exact mock purchase.
        var keys = db.queryForList("""
                SELECT o.pg_transaction_id FROM user_subscriptions s
                JOIN billing_agreements b ON b.user_id=s.user_id AND b.status=s.status
                    AND b.provider='TOSS' AND b.next_billing_at=s.expires_at
                JOIN payment_orders o ON o.billing_agreement_id=b.id AND o.user_id=s.user_id
                    AND o.user_subscription_id=s.id AND o.subscription_id=s.subscription_id
                    AND o.purpose='SUBSCRIBE' AND o.status='DONE' AND o.provider=b.provider
                JOIN sales_order_quote q ON q.order_id=o.order_id AND q.user_id=s.user_id
                WHERE s.user_id=? AND s.subscription_id=1 AND s.status=?
                    AND (SELECT COUNT(*) FROM user_subscriptions WHERE user_id=s.user_id)=1
                    AND (s.status='ACTIVE' OR (s.pending_subscription_id IS NULL AND s.pending_billing_cycle IS NULL
                        AND b.billing_key_cleanup_status='NONE' AND LENGTH(TRIM(b.billing_key_ciphertext))>0))
                """,String.class,buyer,resume ? "CANCELLED" : "ACTIVE");
        return keys.size()==1 && "local-payment-14".equals(keys.get(0));
    }

    static boolean admit(String id, HttpServletRequest req, HttpServletResponse res, String route, Path receipt,
                         JdbcTemplate db, SalesRecordingController recordings) throws IOException {
        if (route.equals("/api/auth/verify-email")) {
            res.setHeader("Cache-Control","no-store");
            String[] tokens = req.getParameterValues("token");
            if (req.getParameterMap().size()!=1 || tokens==null || tokens.length!=1
                    || !tokens[0].matches("[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}")) {
                res.setStatus(400);
                return false;
            }
        }
        if (route.equals("/api/utils/public-capabilities")) {
            var context = RequestContextUtils.findWebApplicationContext(req);
            var policies = context.getBean(ConsentPolicyProperties.class).getSignupPolicies();
            res.setHeader("Cache-Control","no-store");
            res.setContentType("application/json");
            res.getWriter().write(context.getBean(tools.jackson.databind.ObjectMapper.class).writeValueAsString(
                    Map.of("data", Map.of("passwordLoginEnabled",true,"testUsersEnabled",false,"signupPolicies",policies,
                            "sales", Map.of("contractVersion",1,"environment","TEST","phase","JOURNEY","releaseId",id,
                                    "signupEnabled",true,"checkoutEnabled",true,"downloadsEnabled",true)))));
            return false;
        }
        boolean download = route.endsWith("/download");
        boolean member = annual(id) && SELF.equals(route) && "GET".equals(req.getMethod());
        boolean resume = RESUME.equals(route);
        boolean change = resume || SELF.equals(route) && !"GET".equals(req.getMethod());
        if (change && (!PRICING_ID.equals(id) || !(resume ? "POST" : "DELETE").equals(req.getMethod())
                || req.getQueryString()!=null || req.getContentLengthLong()>0 || req.getHeader("Transfer-Encoding")!=null
                || req.getHeader("Authorization")==null || !req.getHeader("Authorization").matches("Bearer [^ ]+"))) {
            res.setStatus(403);
            return false;
        }
        boolean decision = DECISION.equals(route);
        boolean pricing = decision || PRICING_ID.equals(id) && route.equals("/api/user-subscriptions/me/price-changes");
        if (decision && (!PRICING_ID.equals(id) || !"POST".equals(req.getMethod()) || req.getQueryString()!=null)) {
            res.setStatus(403);
            return false;
        }
        if (change || pricing || member || download || route.startsWith("/api/payments/billing-agreements/") && req.getMethod().equals("POST")) {
            var auth = SecurityContextHolder.getContext().getAuthentication();
            if (member && (auth == null || !(auth.getPrincipal() instanceof CustomUserDetails principal)
                    || !"buyer@example.invalid".equals(principal.getUsername()))) return true;
            // A rolled-back registration can consume AUTO_INCREMENT. Pin the one verified
            // fixture account to this principal instead of relying on a particular sequence.
            if (auth == null || !auth.isAuthenticated() || !(auth.getPrincipal() instanceof CustomUserDetails user)
                    || user.getRole() != UserRole.USER || !user.isEnabled() || !user.isProfileComplete()
                    || !"buyer@example.invalid".equals(user.getUsername())
                    || !allowedCatalog(db, user.getId(), id, member, download || change, pricing, resume)
                    || change && !eligibleRenewalChange(db,user.getId(),resume)
                    || decision && !eligibleDecision(db,user.getId())
                    || !member && (!fixture(receipt,db) || !recordings.catalogReady() || !recordings.separateStream("1"))
                    || download && !req.getRequestURI().equals("/api/tracks/1/download")) {
                res.setStatus(403);
                return false;
            }
        }
        return true;
    }
}
