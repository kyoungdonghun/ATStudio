package com.atstudio.atstudio.config;

import com.atstudio.atstudio.AtStudioApplication;
import org.springframework.boot.SpringApplication;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.boot.context.properties.bind.Bindable;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.context.ApplicationContextInitializer;
import org.springframework.context.support.GenericApplicationContext;
import org.springframework.core.env.ConfigurableEnvironment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.config.annotation.InterceptorRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

/** Loaded only by the local preview archive, before data sources or workers are created. */
public final class SalesCandidate implements ApplicationContextInitializer<GenericApplicationContext> {
    public static void main(String[] args) {
        var application = new SpringApplication(AtStudioApplication.class);
        application.addInitializers(new SalesCandidate());
        application.run(args);
    }

    @Override
    public void initialize(GenericApplicationContext context) {
        require(context.getClassLoader().getResource("atstudio-sales-candidate") != null
                && !B2TestRelease.packaged());
        Preview policy = validate(context.getEnvironment());
        context.getBeanFactory().registerSingleton("salesPreviewPolicy", policy);
        // Check the application's actual connection during refresh, before the web server accepts requests.
        context.registerBean(FreshTrialState.class, definition -> definition.setLazyInit(false));
    }

    static final class FreshTrialState {
        FreshTrialState(JdbcTemplate jdbc) {
            // Even a fully erased or closed B2 archive belongs outside this synthetic preview.
            var heads = jdbc.queryForList("""
                    SELECT erasure_head FROM b2_trial_control
                    WHERE id = 1 AND closed_at IS NULL
                      AND (SELECT COUNT(*) FROM b2_trial_control) = 1
                      AND NOT EXISTS (SELECT 1 FROM b2_trial_members)
                      AND NOT EXISTS (SELECT 1 FROM b2_trial_file_cleanup)
                    """, String.class);
            if (!List.of("0".repeat(64)).equals(heads)) {
                throw new IllegalStateException("Sales candidate requires fresh trial state");
            }
        }
    }

    static Preview validate(ConfigurableEnvironment env) {
        Binder settings = Binder.get(env);
        ConsentPolicyProperties consent = settings.bind("app.consent.policy", ConsentPolicyProperties.class)
                .orElseGet(ConsentPolicyProperties::new);
        require(consent.isBindAtSignup());
        consent.prepareSignupPolicies();
        validateStorage(env);
        validateDatabase(settings);
        require("127.0.0.1".equals(env.getProperty("server.address"))
                && "18082".equals(env.getProperty("server.port"))
                && "never".equals(env.getProperty("spring.sql.init.mode"))
                && "validate".equals(env.getProperty("spring.jpa.hibernate.ddl-auto"))
                && "smtp".equals(env.getProperty("app.mail.transport"))
                && "127.0.0.1".equals(env.getProperty("spring.mail.host"))
                && "1025".equals(env.getProperty("spring.mail.port"))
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
            require(!BackgroundTasksEnabledCondition.readBoolean(env, flag, "false"));
        }
        for (String field : Set.of("app.payment.toss.client-key", "app.payment.toss.secret-key",
                "app.mail.ncp.access-key", "app.mail.ncp.secret-key", "spring.mail.username", "spring.mail.password",
                "app.storage.continuity-state-path", "app.storage.capture-control-path",
                "oauth2.google.client-id", "oauth2.google.client-secret", "oauth2.kakao.client-id",
                "oauth2.kakao.client-secret", "oauth2.naver.client-id", "oauth2.naver.client-secret")) {
            require(settings.bind(field, String.class).orElse("").isEmpty());
        }
        return new Preview(BackgroundTasksEnabledCondition.readBoolean(env, "app.sales.downloads-enabled", "false"));
    }

    // The pool and native JPA settings can override a validated datasource or schema.
    // Only the standard application's fixture inputs and tuning knobs are needed here.
    private static void validateDatabase(Binder settings) {
        String url = settings.bind("spring.datasource.url", String.class).orElse("");
        require(url.matches("jdbc:mysql://127[.]0[.]0[.]1:[1-9][0-9]{0,4}/atstudio_sales_candidate"));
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
    private static void validateStorage(ConfigurableEnvironment env) {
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

    /** Match MVC's resolved route, so alternate URL encodings cannot change the decision. */
    record Preview(boolean downloadsEnabled) implements WebMvcConfigurer, HandlerInterceptor {
        private static final Set<String> SESSION_AND_PLAYBACK = Set.of(
                "/api/auth/login", "/api/auth/logout", "/api/auth/refresh", "/api/tracks/batch");

        @Override
        public void addInterceptors(InterceptorRegistry registry) {
            registry.addInterceptor(this);
        }

        @Override
        public boolean preHandle(HttpServletRequest request, HttpServletResponse response, Object handler) {
            if (!(handler instanceof HandlerMethod)) return true;
            Object mapping = request.getAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE);
            if (mapping instanceof String route && permits(request.getMethod(), route)) return true;
            response.setStatus(HttpServletResponse.SC_FORBIDDEN);
            return false;
        }

        private boolean permits(String method, String route) {
            if (method.equals("POST")) return SESSION_AND_PLAYBACK.contains(route);
            if (!method.equals("GET") && !method.equals("HEAD")) return false;
            if (route.startsWith("/api/tracks/") && route.endsWith("/download")) {
                return downloadsEnabled && method.equals("GET");
            }
            return !route.startsWith("/api/payments") && !route.startsWith("/api/admin/payments")
                    && !route.equals("/api/auth/verify-email");
        }
    }
}
