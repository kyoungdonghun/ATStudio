package com.atstudio.atstudio.config;

import com.atstudio.atstudio.AtStudioApplication;
import org.springframework.boot.SpringApplication;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.boot.context.properties.bind.Bindable;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.context.ApplicationContextInitializer;
import org.springframework.context.support.GenericApplicationContext;
import org.springframework.beans.factory.config.BeanDefinition;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.core.env.ConfigurableEnvironment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import org.springframework.web.multipart.MultipartHttpServletRequest;
import org.springframework.web.util.WebUtils;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import com.atstudio.atstudio.service.SalesRecordingController;
import org.springframework.core.env.MapPropertySource;
import org.springframework.core.env.StandardEnvironment;
import java.util.Base64;
import java.security.SecureRandom;

/** Synthetic loopback only. No external application configuration, provider, or scheduler. */
final class RestrictedSales {
    static void start(String id, Map<String,String> input, IntegratedRoutes routes) throws IOException {
        var properties = settings(id, input);
        boolean journey = routes != null && routes.journey;
        if (journey) SalesJourney.configure(properties, input);
        if (journey && SalesJourney.PRICING_ID.equals(id)) properties.put("sales.local.decision", "true");
        var environment = new StandardEnvironment();
        var sources = environment.getPropertySources();
        sources.remove("systemEnvironment");
        sources.remove("systemProperties");
        sources.addFirst(new MapPropertySource("synthetic", properties));
        var app = new SpringApplication(AtStudioApplication.class);
        app.setEnvironment(environment);
        app.setAddCommandLineProperties(false);
        app.addInitializers(context -> {
            validate(context.getEnvironment(), journey);
            var generic = (GenericApplicationContext)context;
            if (routes != null) {
                generic.registerBean("salesTestReleaseHeader", FilterRegistrationBean.class,
                        () -> IntegratedRoutes.identityFilter(id));
                if (journey) generic.registerBean("syntheticBuyerOnly", DefaultPointcutAdvisor.class,
                        () -> SalesJourney.commandGuard(id), bean -> bean.setRole(BeanDefinition.ROLE_INFRASTRUCTURE));
                generic.registerBean("salesTestAttachmentLimits", DefaultPointcutAdvisor.class,
                        () -> IntegratedAttachmentPolicy.advisor(() -> generic.getBean(JdbcTemplate.class)),
                        bean -> bean.setRole(BeanDefinition.ROLE_INFRASTRUCTURE));
            }
            generic.registerBean(Policy.class, () -> new Policy(id, (String)properties.get("sales.local.digest"),
                    Path.of(input.get("ATS_11B_RECEIPT")), generic.getBean(JdbcTemplate.class),
                    generic.getBean(SalesRecordingController.class), routes), bean -> bean.setLazyInit(false));
        });
        var context = app.run();
        if (renewalEnabled(journey,id,input)) {
            boolean success = false;
            try {
                if (signal(System.in)) {
                    validate(context.getEnvironment(),true);
                    success = context.getBean(Policy.class).renewOnce(
                            context.getBean(com.atstudio.atstudio.service.RecurringRenewalService.class));
                }
            } catch (IOException | RuntimeException refused) {
                // Never replay a failed or uncertain provider outcome.
            }
            System.out.println(success ? "ATS18_RENEW_OK" : "ATS18_RENEW_FAILED");
        }
    }

    static boolean renewalEnabled(boolean journey,String id,Map<String,String> input) {
        return journey && SalesJourney.PRICING_ID.equals(id) && "1".equals(input.get("ATS_18_RENEW_ONCE"));
    }

    static boolean signal(java.io.InputStream in) throws IOException {
        byte[] command = "ATS18_RENEW_ONCE\n".getBytes(java.nio.charset.StandardCharsets.US_ASCII);
        // The fixture closes its pipe after this single frame. Reject any trailing byte.
        return java.util.Arrays.equals(command,in.readNBytes(command.length + 1));
    }

    static Map<String,Object> settings(String id, Map<String,String> input) throws IOException {
        require(id.matches("[a-z0-9][a-z0-9-]{7,63}"));
        require("ats11b".equals(input.get("ATS_11B_USER")));
        String port = input.getOrDefault("ATS_11B_PORT","");
        require(port.matches("[1-9][0-9]{3,4}") && Integer.parseInt(port)<=65535);
        Path receipt = Path.of(input.getOrDefault("ATS_11B_RECEIPT",""));
        String digest = readLaunch(receipt);
        require(receipt.getParent().resolve("public").equals(Path.of(input.getOrDefault("ATS_11B_PUBLIC","")))
                && receipt.getParent().resolve("private").equals(Path.of(input.getOrDefault("ATS_11B_PRIVATE",""))));
        var p = new java.util.HashMap<String,Object>();
        p.put("sales.local.digest", digest);
        p.put("spring.config.location","classpath:/application.yml");
        p.put("spring.datasource.url","jdbc:mysql://127.0.0.1:"+port+"/ats11b_sales");
        for (String k : List.of("USER","PASSWORD","PUBLIC","PRIVATE")) {
            String v = input.getOrDefault("ATS_11B_"+k,"");
            require(!v.isBlank() && !v.contains("$"));
            p.put(switch(k) {
                case "USER" -> "spring.datasource.username";
                case "PASSWORD" -> "spring.datasource.password";
                default -> "app.storage."+k.toLowerCase(Locale.ROOT)+"-path";
            },v);
        }
        p.put("server.address","127.0.0.1");
        p.put("server.port","18083");
        p.put("spring.sql.init.mode","never");
        // Jackson's default integer conversion can round an unconfirmed generation toward zero.
        p.put("spring.jackson.deserialization.accept-float-as-int","false");
        p.put("spring.jackson.mapper.allow-coercion-of-scalars","false");
        p.put("spring.mail.host","127.0.0.1");
        p.put("app.background-tasks.enabled","false");
        p.put("app.audio.worker-enabled","false");
        p.put("app.storage.require-explicit-roots","true");
        p.put("app.consent.policy.bind-at-signup","true");
        for(String key : List.of("terms-of-service", "privacy-collection-and-use", "marketing"))
            p.put("app.consent.policy."+key+"-text","Local rehearsal only");
        p.put("jwt.secret",random());
        p.put("PAYMENT_BILLING_KEY_ACTIVE_KEY_ID","local");
        p.put("PAYMENT_BILLING_KEY_0_ID","local");
        p.put("PAYMENT_BILLING_KEY_0_SECRET",random());
        p.put("app.payment.toss.client-key","test_ck_local_inert");
        p.put("app.payment.toss.secret-key","test_sk_local_inert");
        p.put("app.payment.toss.cancel-url","http://127.0.0.1:1/{paymentKey}/cancel");
        p.put("app.payment.billing.issue-url","http://127.0.0.1:1/issue");
        p.put("app.payment.billing.charge-url","http://127.0.0.1:1/{billingKey}");
        p.put("app.payment.billing.delete-url","http://127.0.0.1:1/{billingKey}");
        p.put("app.payment.billing.payment-lookup-by-order-id-url","http://127.0.0.1:1/{orderId}");
        return p;
    }

    // Both files contain the same digest. The reservation alone never proves completion.
    static String readLaunch(Path receipt) throws IOException {
        require(receipt.isAbsolute() && receipt.endsWith("receipt"));
        Path reserved = receipt.resolveSibling("reserved");
        for (Path file : List.of(reserved, receipt)) {
            require(Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS)
                    && file.equals(file.toRealPath()) && Files.size(file) == 64);
        }
        String digest = Files.readString(receipt);
        require(!Files.isSameFile(receipt, reserved) && digest.matches("[0-9a-f]{64}")
                && digest.equals(Files.readString(reserved)));
        return digest;
    }

    private static String random() {
        byte[] value = new byte[32];
        new SecureRandom().nextBytes(value);
        return Base64.getEncoder().encodeToString(value);
    }

    static void validate(ConfigurableEnvironment env) {
        validate(env, false);
    }

    private static void validate(ConfigurableEnvironment env, boolean journey) {
        Binder settings = Binder.get(env);
        ConsentPolicyProperties consent = settings.bind("app.consent.policy", ConsentPolicyProperties.class)
                .orElseGet(ConsentPolicyProperties::new);
        require(consent.isBindAtSignup());
        consent.prepareSignupPolicies();
        validateStorage(env);
        validateDatabase(settings);
        require("127.0.0.1".equals(env.getProperty("server.address"))
                && "18083".equals(env.getProperty("server.port"))
                && "never".equals(env.getProperty("spring.sql.init.mode"))
                && "validate".equals(env.getProperty("spring.jpa.hibernate.ddl-auto"))
                && "smtp".equals(env.getProperty("app.mail.transport"))
                && "127.0.0.1".equals(env.getProperty("spring.mail.host"))
                && (journey ? SalesJourney.local(env) : "1025".equals(env.getProperty("spring.mail.port")))
                && !env.matchesProfiles("acceptance", "prod", "production"));
        for (String profile : env.getActiveProfiles()) {
            require(!profile.toLowerCase(Locale.ROOT).matches("(acceptance|prod|production)(-.*)?"));
        }
        for (String flag : Set.of("app.background-tasks.enabled", "app.audio.worker-enabled")) {
            require(!BackgroundTasksEnabledCondition.readBoolean(env, flag, "true"));
        }
        for (String flag : Set.of("app.background-tasks.capture-control-only", "spring.jpa.generate-ddl",
                "app.storage.capture-control-enabled", "app.listening.enabled", "app.listening.pilot-enabled",
                "app.acceptance.enabled", "app.bootstrap.test-users.enabled", "spring.mail.test-connection",
                "app.mail.smtp-external-delivery", "app.mail.billing.enabled", "app.mail.billing.dispatch-enabled",
                "app.mail.campaigns.dispatch-enabled", "app.payment.operations.reconciliation-notification-enabled")) {
            if (journey && flag.equals("app.mail.billing.enabled")) continue;
            require(!BackgroundTasksEnabledCondition.readBoolean(env, flag, "false"));
        }
        for (String field : Set.of(
                "app.mail.ncp.access-key", "app.mail.ncp.secret-key", "spring.mail.username", "spring.mail.password",
                "app.storage.continuity-state-path", "app.storage.capture-control-path",
                "oauth2.google.client-id", "oauth2.google.client-secret", "oauth2.kakao.client-id",
                "oauth2.kakao.client-secret", "oauth2.naver.client-id", "oauth2.naver.client-secret")) {
            require(settings.bind(field, String.class).orElse("").isEmpty());
        }
        require(!BackgroundTasksEnabledCondition.readBoolean(env, "app.sales.downloads-enabled", "false"));
    }

    // The pool and native JPA settings can override a validated datasource or schema.
    // Only the standard application's fixture inputs and tuning knobs are needed here.
    static void validateDatabase(Binder settings) {
        String url = settings.bind("spring.datasource.url", String.class).orElse("");
        require(url.matches("jdbc:mysql://127[.]0[.]0[.]1:[1-9][0-9]{0,4}/ats11b_sales"));
        require(Integer.parseInt(url.substring(url.lastIndexOf(':') + 1, url.lastIndexOf('/'))) <= 65535);
        String driver = "com.mysql.cj.jdbc.Driver";
        require(driver.equals(settings.bind("spring.datasource.driver-class-name", String.class).orElse(driver)));
        var flat = Bindable.mapOf(String.class, String.class);
        for (String key : settings.bind("spring.datasource", flat).orElse(Map.of()).keySet()) {
            require(Set.of("url", "username", "password", "driverclassname", "hikari.maximumpoolsize",
                    "hikari.minimumidle", "hikari.connectiontimeout").contains(normalize(key)));
        }
        for (String key : settings.bind("spring.jpa.properties", flat).orElse(Map.of()).keySet()) {
            require(Set.of("hibernate.formatsql", "hibernate.defaultbatchfetchsize").contains(normalize(key)));
        }
    }

    private static String normalize(String key) {
        return key.toLowerCase(Locale.ROOT).replace("-", "").replace("_", "");
    }

    // Validate before LocalStorageService can open or create any media directories.
    static void validateStorage(ConfigurableEnvironment env) {
        require(BackgroundTasksEnabledCondition.readBoolean(env, "app.storage.require-explicit-roots", "false"));
        try {
            Path temporary = Path.of(System.getProperty("java.io.tmpdir")).toRealPath();
            Path root = fixtureDirectory(env, "public", temporary);
            require(root.equals(fixtureDirectory(env, "private", temporary)));
        } catch (IOException ex) {
            throw new IllegalStateException("Expected isolated sales media directories");
        }
    }

    private static Path fixtureDirectory(ConfigurableEnvironment env, String name, Path temporary) throws IOException {
        Path path = Path.of(env.getProperty("app.storage." + name + "-path", ""));
        require(path.isAbsolute() && path.equals(path.normalize()) && path.startsWith(temporary)
                && path.getNameCount() >= temporary.getNameCount() + 2 && name.equals(path.getFileName().toString()));
        require(Files.isDirectory(path, LinkOption.NOFOLLOW_LINKS) && path.equals(path.toRealPath()));
        return path.getParent();
    }

    private static void require(boolean condition) {
        if (!condition) throw new IllegalStateException("Unsafe local sales candidate configuration");
    }


    record Policy(String id, String digest, Path receipt, JdbcTemplate db, SalesRecordingController recordings,
                  IntegratedRoutes routes)
            implements WebMvcConfigurer, HandlerInterceptor {
        Policy(String id, String digest, Path receipt, JdbcTemplate db, SalesRecordingController recordings) {
            this(id, digest, receipt, db, recordings, null);
        }
        Policy {
            require(routes == null ? !SalesJourney.supports(id)
                    : (routes.journey ? SalesJourney.supports(id) : IntegratedRoutes.RELEASE.equals(id)));
            require(current(id,digest,receipt,db));
            if (routes == null) recordings.initializeStreams();
            else recordings.initializeEditableStreams();
        }

        // Called once from the packaged local launcher's stdin, never from a route or timer.
        private boolean renewOnce(com.atstudio.atstudio.service.RecurringRenewalService service) throws IOException {
            if (!SalesJourney.PRICING_ID.equals(id) || !current(id,digest,receipt,db)
                    || !SalesJourney.fixture(receipt,db) || !recordings.catalogReady()
                    || !recordings.separateStream("1")) return false;
            var today = java.time.LocalDate.now(java.time.ZoneId.of("Asia/Seoul"));
            var owners = db.queryForList("""
                    SELECT u.id FROM users u
                    JOIN user_subscriptions s ON s.user_id=u.id AND s.status='ACTIVE' AND s.subscription_id=1
                        AND s.pending_subscription_id IS NULL AND s.pending_billing_cycle IS NULL AND s.expires_at=?
                    JOIN billing_agreements b ON b.user_id=u.id AND b.provider='TOSS' AND b.status='ACTIVE'
                        AND b.next_billing_at=s.expires_at AND b.renewal_retry_at IS NULL AND b.failure_count=0
                    JOIN payment_orders o ON o.billing_agreement_id=b.id AND o.user_subscription_id=s.id
                    JOIN subscriptions a ON a.id=s.subscription_id AND a.is_active=1 AND BINARY a.name='STANDARD'
                        AND a.price_monthly=9900 AND a.price_yearly=99000 AND a.download_per_day=5 AND a.user_type='INDIVIDUAL'
                    WHERE u.id>2 AND BINARY u.email='buyer@example.invalid' AND u.role='USER'
                        AND u.is_verified=1 AND u.is_deleted=0 AND u.user_type='INDIVIDUAL'
                        AND (SELECT COUNT(*) FROM user_subscriptions)=1 AND (SELECT COUNT(*) FROM billing_agreements)=1
                        AND (SELECT COUNT(*) FROM payment_orders)=1 AND (SELECT COUNT(*) FROM subscription_payments)=1
                        AND NOT EXISTS (SELECT 1 FROM subscription_price_changes WHERE subscription_id=1)
                    """,Long.class,today);
            if (owners.size()!=1 || !SalesJourney.paidAccess(db,owners.get(0),today)) return false;
            var run = service.processDueRenewals(today);
            return run.attempted()==1 && run.succeeded()==1 && run.failed()==0 && run.skipped()==0
                    && SalesJourney.paidAccess(db,owners.get(0),today,true);
        }

        private static boolean current(String id, String digest, Path receipt, JdbcTemplate db) {
            try {
                if (!readLaunch(receipt).equals(digest)) return false;
            } catch (IOException | IllegalStateException invalid) {
                return false;
            }
            return Boolean.TRUE.equals(db.queryForObject("""
                SELECT (COUNT(*)=2 OR (JOURNEY_FLAG AND COUNT(*)=3
                      AND SUM(id>2 AND role='USER' AND BINARY email='buyer@example.invalid'
                        AND is_deleted=0 AND password IS NOT NULL)=1))
                  AND SUM(id IN (1,2) AND is_verified=1 AND is_deleted=0 AND password IS NOT NULL)=2
                  AND SUM(id=1 AND role='ADMIN' AND BINARY email='admin@example.invalid')=1
                  AND SUM(id=2 AND role='USER' AND BINARY email='user@example.invalid')=1
                  AND EXISTS (SELECT 1 FROM b2_trial_control WHERE id=1 AND closed_at IS NULL
                    AND erasure_head=REPEAT('0',64))
                  AND NOT EXISTS (SELECT 1 FROM b2_trial_members)
                  AND NOT EXISTS (SELECT 1 FROM b2_trial_file_cleanup)
                  AND NOT EXISTS (SELECT 1 FROM storage_mutations WHERE state <> 'DONE')
                FROM users
                """.replace("JOURNEY_FLAG",SalesJourney.supports(id) ? "TRUE" : "FALSE"), Boolean.class)) && List.of(digest).equals(db.queryForList("""
                SELECT digest FROM ats11b_control.launch WHERE id=1 AND BINARY release_id = ?
                  AND (SELECT COUNT(*) FROM ats11b_control.launch)=1
                  AND BINARY server_uuid=@@server_uuid AND DATABASE()='ats11b_sales'
                """,String.class,id));
        }

        private static final Set<String> READ = Set.of("/api/users/me","/api/subscriptions",
                "/api/tracks","/api/tracks/{trackId}/stream");
        private static final Set<String> WRITE = Set.of("/api/auth/login","/api/auth/logout",
                "/api/payments/billing-agreements/prepare",
                "/api/payments/billing-agreements/consent","/api/admin/payments/refund-preview/{paymentId}/annual",
                "/api/admin/tracks/{trackId}/recording");

        @Override public void addInterceptors(InterceptorRegistry registry) {
            registry.addInterceptor(this);
        }

        @Override public boolean preHandle(HttpServletRequest req, HttpServletResponse res, Object handler)
                throws IOException {
            var route = req.getAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE);
            String method = req.getMethod();
            boolean artwork = routes != null && "/uploads/**".equals(route)
                    && handler instanceof org.springframework.web.servlet.resource.ResourceHttpRequestHandler
                    && routes.artwork(method, req.getRequestURI());
            if (route instanceof String path && (artwork || handler instanceof HandlerMethod
                    && (routes != null ? routes.allows(method, path, req.getRequestURI()) : req.getQueryString()==null
                    && (path.equals("/api/utils/public-capabilities") || READ.contains(path) || WRITE.contains(path))
                    && req.getRequestURI().matches(path.replace("{trackId}","[1-9][0-9]*")
                            .replace("{paymentId}","[1-9][0-9]*"))))) {
                if (!current(id,digest,receipt,db)) {
                    res.setStatus(503);
                    return false;
                }
                if (routes != null && routes.journey && !SalesJourney.admit(id, req, res, path, receipt, db, recordings)) {
                    return false;
                }
                // The existing metadata endpoint also accepts an audio replacement. The local
                // sales app verifies a fixed set of streams and never runs a conversion worker.
                if (routes != null && method.equals("PUT") && path.equals("/api/tracks/{trackId}")) {
                    var parts = WebUtils.getNativeRequest(req, MultipartHttpServletRequest.class);
                    if (parts == null || !parts.getFiles("audioFile").isEmpty()) {
                        res.setStatus(403);
                        return false;
                    }
                }
                if (method.equals("GET") && path.equals("/api/utils/public-capabilities")) {
                    res.setHeader("Cache-Control","no-store");
                    res.setContentType("application/json");
                    res.getWriter().write("""
                            {"data":{"passwordLoginEnabled":true,"testUsersEnabled":false,"sales":{"contractVersion":1,
                            "releaseId":"%s","environment":"TEST","phase":"%s","signupEnabled":false,
                            "checkoutEnabled":false,"downloadsEnabled":false}}}
                            """.formatted(id, routes == null ? "RESTRICTED" : "INTEGRATED"));
                    return false;
                }
                if (method.equals("GET") && READ.contains(path)) {
                    if (path.equals("/api/tracks/{trackId}/stream")) {
                        String raw = req.getRequestURI();
                        String track = raw.substring("/api/tracks/".length(),raw.length()-"/stream".length());
                        if (!recordings.separateStream(track)) {
                            res.setStatus(403);
                            return false;
                        }
                    }
                    return true;
                }
                if (method.equals("POST") && WRITE.contains(path)) {
                    if ((path.equals("/api/payments/billing-agreements/prepare")
                            || path.equals("/api/payments/billing-agreements/consent")) && !recordings.catalogReady()) {
                        res.setStatus(409);
                        return false;
                    }
                    return true;
                }
                if (routes != null) return true;
            }
            res.setStatus(403);
            return false;
        }

    }
}
