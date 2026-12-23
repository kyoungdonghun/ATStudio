package com.atstudio.atstudio.config;

import com.atstudio.atstudio.config.ConsentPolicyProperties.SignupPolicies;
import com.atstudio.atstudio.dto.auth.LoginRequest;
import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.EmailService;
import com.atstudio.atstudio.service.UserService;
import com.atstudio.atstudio.service.auth.AuthService;
import jakarta.servlet.Filter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.aopalliance.intercept.MethodInterceptor;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.aop.support.StaticMethodMatcherPointcut;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.core.Ordered;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.io.IOException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.function.Supplier;

import static com.atstudio.atstudio.config.SalesPcTest.*;

/** Only a freshly registered, verified adult can reach the PC trial checkout. */
final class SalesPcAccess implements WebMvcConfigurer, HandlerInterceptor {
    static final String MODE = "PC-TEST " + ID;
    private static final String CAPS = "/api/utils/public-capabilities";
    private static final String VERIFY = "/api/auth/verify-email";
    private static final String SIGNUP = "/api/users";
    private static final String LOGIN = "/api/auth/login";
    private static final String PLANS = "/api/subscriptions";
    private static final String BILLING = "/api/payments/billing-agreements/";
    private static final Set<String> GET = Set.of(CAPS, "/api/users/me", BILLING+"me", "/api/user-subscriptions/me");
    private static final Set<String> POST = Set.of(SIGNUP, LOGIN, "/api/auth/logout",
            BILLING+"prepare", BILLING+"consent", BILLING+"confirm");
    private final String gmail;
    private final String digest;
    private final Path receipt;
    private final JdbcTemplate db;
    private final SignupPolicies policies;
    private final byte[] capabilities;
    private final AtomicBoolean registering = new AtomicBoolean();

    SalesPcAccess(String gmail, String client, String digest, Path receipt, JdbcTemplate db, SignupPolicies policies) {
        this.gmail = gmail;
        this.digest = digest;
        this.receipt = receipt;
        this.db = db;
        this.policies = policies;
        try {
            require(current() && empty() && SalesJourney.fixture(receipt, db));
            capabilities = new com.fasterxml.jackson.databind.ObjectMapper().writeValueAsBytes(Map.of("data", Map.of(
                    "passwordLoginEnabled",true, "testUsersEnabled",false, "signupPolicies",policies,
                    "emailVerification",Map.of("enabled",true,"deliveryMode","REMOTE_SMTP"), "sales",Map.of(
                            "releaseId",ID, "environment","TEST", "phase","RESTRICTED", "clientKey",client,
                            "planId",1, "ownerId",3, "contractVersion",1, "downloadsEnabled",false))));
            Files.createFile(receipt.resolveSibling("pc-started"));
        } catch (IOException e) { throw new IllegalStateException("PC fixture unavailable"); }
    }

    private boolean current() throws IOException {
        return digest.equals(RestrictedSales.readLaunch(receipt))
                && List.of(digest).equals(db.queryForList("""
                SELECT digest FROM ats11b_control.launch WHERE id=1 AND BINARY release_id=?
                  AND (SELECT COUNT(*) FROM ats11b_control.launch)=1
                  AND BINARY server_uuid=@@server_uuid AND DATABASE()='ats11b_sales'
                """,String.class,ID))
                && Boolean.TRUE.equals(db.queryForObject("""
                SELECT COUNT(*) IN (2,3) AND MAX(id)<=3
                  AND SUM(id IN (1,2) AND is_verified=1 AND is_deleted=0 AND password IS NOT NULL AND refresh_token IS NULL)=2
                  AND SUM(id=1 AND role='ADMIN' AND BINARY email='admin@example.invalid')=1
                  AND SUM(id=2 AND role='USER' AND BINARY email='user@example.invalid')=1
                  AND (COUNT(*)=2 OR SUM(id=3 AND role='USER' AND BINARY email=? AND password IS NOT NULL AND is_deleted=0
                      AND BINARY nickname='Maildeadbeef' AND phone_personal='010-0000-0015' AND job='EDITOR'
                      AND user_type='INDIVIDUAL' AND phone_company IS NULL AND company_name IS NULL)=1)
                  AND EXISTS (SELECT 1 FROM b2_trial_control WHERE id=1 AND closed_at IS NULL AND erasure_head=REPEAT('0',64))
                  AND NOT EXISTS (SELECT 1 FROM b2_trial_members)
                  AND NOT EXISTS (SELECT 1 FROM b2_trial_file_cleanup)
                  AND NOT EXISTS (SELECT 1 FROM storage_mutations WHERE state<>'DONE')
                  AND EXISTS (SELECT 1 FROM subscriptions WHERE id=1 AND is_active=1 AND user_type='INDIVIDUAL'
                      AND BINARY name='STANDARD' AND price_monthly=9900 AND price_yearly=99000 AND download_per_day=5)
                  AND NOT EXISTS (SELECT 1 FROM subscription_price_changes)
                FROM users
                """,Boolean.class,gmail));
    }

    private boolean empty() {
        return Boolean.TRUE.equals(db.queryForObject("""
                SELECT COUNT(*)=2 AND NOT EXISTS (SELECT 1 FROM email_verification_tokens)
                  AND NOT EXISTS (SELECT 1 FROM user_consents)
                  AND NOT EXISTS (SELECT 1 FROM payment_orders)
                  AND NOT EXISTS (SELECT 1 FROM billing_agreements)
                  AND NOT EXISTS (SELECT 1 FROM user_subscriptions)
                  AND NOT EXISTS (SELECT 1 FROM subscription_payments)
                  AND NOT EXISTS (SELECT 1 FROM billing_mail_notices)
                FROM users
                """,Boolean.class));
    }

    private boolean registered(boolean verified) {
        return registering.get() && Boolean.TRUE.equals(db.queryForObject("""
                SELECT COUNT(*)=2 AND SUM(consent_type='TERMS_OF_SERVICE' AND BINARY policy_version=?)=1
                   AND SUM(consent_type='PRIVACY_COLLECTION_AND_USE' AND BINARY policy_version=?)=1
                   AND EXISTS (SELECT 1 FROM users u JOIN email_verification_tokens t ON t.user_id=u.id
                       WHERE u.id=3 AND BINARY email=? AND u.is_verified=? AND t.used=?)
                FROM user_consents WHERE user_id=3
                """,Boolean.class, policies.terms().version(), policies.privacy().version(), gmail, verified, verified));
    }

    static FilterRegistrationBean<Filter> ingress(String usageDate) {
        FilterRegistrationBean<Filter> registration = new FilterRegistrationBean<>();
        registration.setOrder(Ordered.HIGHEST_PRECEDENCE);
        registration.setFilter((request, response, chain) -> {
            var req = (HttpServletRequest)request;
            var res = (HttpServletResponse)response;
            res.setHeader("Cache-Control","no-store");
            if (!today().equals(usageDate) || !allowed(req)) {
                res.setStatus(403);
                return;
            }
            res.setHeader("X-ATStudio-Sales-Mode",MODE);
            chain.doFilter(request,response);
        });
        return registration;
    }

    static boolean allowed(HttpServletRequest req) {
        if (!"127.0.0.1".equals(req.getRemoteAddr()) || !one(req,"Host","127.0.0.1:19412")
                || !one(req,"X-ATStudio-App-Mode",MODE)
                || req.getHeader("Origin")!=null && !one(req,"Origin",ORIGIN)) return false;
        String path = req.getRequestURI();
        String query = req.getQueryString();
        if ("POST".equals(req.getMethod())) return query == null && POST.contains(path);
        if (!"GET".equals(req.getMethod())) return false;
        if (VERIFY.equals(path)) return query != null && query.matches("token=[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}");
        if (PLANS.equals(path)) return "userType=INDIVIDUAL".equals(query);
        return query == null && (GET.contains(path)
                || path.matches("/api/payments/orders/ATS-BILL-[0-9]{8}-[A-F0-9]{8}/outcome"));
    }

    private static boolean one(HttpServletRequest req, String name, String value) {
        return Collections.list(req.getHeaders(name)).equals(List.of(value));
    }

    @Override public void addInterceptors(InterceptorRegistry registry) { registry.addInterceptor(this); }

    @Override public boolean preHandle(HttpServletRequest req, HttpServletResponse res, Object handler) throws IOException {
        String path = req.getRequestURI();
        var mapped = path.startsWith("/api/payments/orders/") ? "/api/payments/orders/{orderID}/outcome" : path;
        if (!(handler instanceof HandlerMethod) || !allowed(req)
                || !mapped.equals(req.getAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE)) || !current()) {
            res.setStatus(403);
            return false;
        }
        if (CAPS.equals(path)) {
            res.setContentType("application/json");
            res.getOutputStream().write(capabilities);
            return false;
        }
        boolean permitted = switch (path) {
            case SIGNUP -> !registering.get() && empty();
            case LOGIN -> registered(true);
            case VERIFY -> registered(false) && Boolean.TRUE.equals(db.queryForObject(
                    "SELECT COUNT(*)=1 FROM email_verification_tokens WHERE user_id=3 AND used=0 AND BINARY token=?",
                    Boolean.class, req.getQueryString().substring(6)));
            default -> member(gmail) && registered(true);
        };
        if (!permitted) res.setStatus(403);
        return permitted;
    }

    static boolean member(String gmail) {
        var auth = SecurityContextHolder.getContext().getAuthentication();
        return auth != null && auth.isAuthenticated() && auth.getPrincipal() instanceof CustomUserDetails user
                && Long.valueOf(3).equals(user.getId()) && gmail.equals(user.getEmail())
                && user.getRole()==UserRole.USER && user.isEnabled() && user.isProfileComplete();
    }

    static boolean buyer(RegisterRequest r, String gmail, SignupPolicies policies) {
        return gmail.equals(r.getEmail()) && "Maildeadbeef".equals(r.getNickname())
                && "010-0000-0015".equals(r.getPhonePersonal()) && r.getUserType()==UserType.INDIVIDUAL
                && r.getJob()==UserJob.EDITOR && r.getCompanyName()==null && r.getPhoneCompany()==null
                && Boolean.TRUE.equals(r.getAdultConfirmed()) && Boolean.FALSE.equals(r.getMarketingAgreed())
                && Boolean.TRUE.equals(r.getTermsAgreed()) && Boolean.TRUE.equals(r.getPrivacyAgreed())
                && policies.terms().version().equals(r.getTermsVersion())
                && policies.privacy().version().equals(r.getPrivacyVersion())
                && policies.marketing().version().equals(r.getMarketingVersion());
    }

    // Validate the actual bound DTOs and the generated identity before the original signup sends.
    static DefaultPointcutAdvisor guard(Supplier<SalesPcAccess> access) {
        var pointcut = new StaticMethodMatcherPointcut() {
            @Override public boolean matches(Method method, Class<?> type) {
                return switch (method.getName()) {
                    case "register" -> UserService.class.isAssignableFrom(type);
                    case "login" -> AuthService.class.isAssignableFrom(type);
                    case "sendVerificationEmail" -> EmailService.class.isAssignableFrom(type);
                    default -> false;
                };
            }
        };
        MethodInterceptor check = invocation -> {
            var policy = access.get();
            Object value = invocation.getArguments()[0];
            boolean ok = switch (invocation.getMethod().getName()) {
                case "register" -> value instanceof RegisterRequest request && buyer(request, policy.gmail, policy.policies)
                        && policy.empty() && policy.registering.compareAndSet(false,true);
                case "login" -> value instanceof LoginRequest login && policy.gmail.equals(login.getEmail())
                        && policy.registered(true);
                case "sendVerificationEmail" -> value instanceof User user && policy.registering.get()
                        && Long.valueOf(3).equals(user.getId()) && policy.gmail.equals(user.getEmail())
                        && user.getRole()==UserRole.USER && !user.isVerified() && !user.isDeleted();
                default -> false;
            };
            if (!ok) throw new ResponseStatusException(HttpStatus.FORBIDDEN);
            return invocation.proceed();
        };
        return new DefaultPointcutAdvisor(pointcut,check);
    }
}
