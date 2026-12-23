package com.atstudio.atstudio.config;

import com.atstudio.atstudio.controller.TrackController;
import com.atstudio.atstudio.service.DownloadService;
import com.atstudio.atstudio.service.TrackService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.BeanCreationException;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.SingleConnectionDataSource;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.mock.web.MockServletContext;
import org.springframework.context.annotation.AnnotatedBeanDefinitionReader;
import org.springframework.web.context.support.GenericWebApplicationContext;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import org.springframework.security.web.method.annotation.AuthenticationPrincipalArgumentResolver;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.annotation.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

class SalesCandidateTest {
    @TempDir Path workspace;

    @EnableWebMvc
    static class Web implements WebMvcConfigurer {
        @Override public void addArgumentResolvers(List<HandlerMethodArgumentResolver> resolvers) {
            resolvers.add(new AuthenticationPrincipalArgumentResolver());
        }
    }

    private MockEnvironment local() throws IOException {
        return new MockEnvironment().withProperty("server.address", "127.0.0.1")
                .withProperty("server.port", "18082")
                .withProperty("spring.datasource.url", "jdbc:mysql://127.0.0.1:3306/atstudio_sales_candidate")
                .withProperty("app.storage.public-path", Files.createDirectories(workspace.resolve("public")).toString())
                .withProperty("app.storage.private-path", Files.createDirectories(workspace.resolve("private")).toString())
                .withProperty("app.storage.require-explicit-roots", "true")
                .withProperty("spring.sql.init.mode", "never")
                .withProperty("spring.jpa.hibernate.ddl-auto", "validate")
                .withProperty("app.consent.policy.bind-at-signup", "true")
                .withProperty("app.consent.policy.terms-of-service-text", "Synthetic terms")
                .withProperty("app.consent.policy.privacy-collection-and-use-text", "Synthetic privacy")
                .withProperty("app.consent.policy.marketing-text", "Synthetic optional text")
                .withProperty("app.mail.transport", "smtp")
                .withProperty("spring.mail.host", "127.0.0.1")
                .withProperty("spring.mail.port", "1025")
                .withProperty("app.background-tasks.enabled", "false")
                .withProperty("app.audio.worker-enabled", "false");
    }

    @ParameterizedTest
    @ValueSource(strings = {"server.address", "server.port", "spring.datasource.url", "spring.sql.init.mode",
            "spring.jpa.hibernate.ddl-auto", "app.payment.toss.secret-key", "app.payment.toss.client-key",
            "spring.datasource.hikari.jdbc-url", "spring.mail.password", "app.mail.ncp.secret-key",
            "app.mail.smtp-external-delivery", "app.background-tasks.enabled", "app.mail.billing.dispatch-enabled",
            "app.listening.enabled", "app.audio.worker-enabled", "app.mail.campaigns.dispatch-enabled"})
    void rejectUnsafeStartup(String field) {
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(local().withProperty(field, "true")));
    }

    @ParameterizedTest
    @ValueSource(strings = {"spring.datasource.hikari.connection-test-query", "spring.datasource.hikari.catalog",
            "spring.datasource.hikari.schema", "spring.datasource.hikari.data-source-properties.databaseName",
            "spring.jpa.properties.hibernate.hbm2ddl.auto", "spring.jpa.properties.jakarta.persistence.jdbc.url",
            "spring.jpa.generate-ddl", "app.storage.continuity-state-path", "app.storage.capture-control-path",
            "oauth2.google.client-id", "oauth2.kakao.client-secret", "oauth2.naver.client-id"})
    void rejectOverridesBeforeStartup(String field) throws Exception {
        var environment = local().withProperty(field, "true");
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(environment));
    }

    @Test
    void refuseImplicitOrMismatchedFixtureLocations() throws IOException {
        var defaults = local().withProperty("app.storage.public-path", "uploads")
                .withProperty("app.storage.private-path", "private-uploads");
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(defaults));
        var foreign = Files.createDirectories(workspace.resolve("other/private"));
        var mismatched = local().withProperty("app.storage.private-path", foreign.toString());
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(mismatched));
        var missing = local().withProperty("app.storage.public-path", workspace.resolve("absent/public").toString())
                .withProperty("app.storage.private-path", workspace.resolve("absent/private").toString());
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(missing));
        assertFalse(Files.exists(workspace.resolve("absent")));
    }

    @Test
    void acceptOrdinaryDriverAndPoolOptionsForAnIsolatedFixture() throws IOException {
        var env = local().withProperty("spring.datasource.driver-class-name", "com.mysql.cj.jdbc.Driver")
                .withProperty("spring.datasource.hikari.maximum-pool-size", "2")
                .withProperty("spring.datasource.hikari.minimum-idle", "1")
                .withProperty("spring.datasource.hikari.connection-timeout", "5000")
                .withProperty("spring.jpa.properties.hibernate.default_batch_fetch_size", "100")
                .withProperty("spring.jpa.properties.hibernate.format_sql", "true");
        assertFalse(SalesCandidate.validate(env).downloadsEnabled());
    }

    @Test
    void requiresConsentAndUnambiguousSwitch() {
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(
                local().withProperty("app.consent.policy.bind-at-signup", "false")));
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(
                local().withProperty("app.consent.policy.marketing-text", " ")));
        assertThrows(IllegalStateException.class, () -> SalesCandidate.validate(
                local().withProperty("app.sales.downloads-enabled", "yes")));
    }

    @RestController
    static class Sentinel {
        @PostMapping({"/api/users", "/api/payments/prepare", "/api/admin/payments/refunds"})
        @ResponseBody String create() { throw new AssertionError(); }
        @PutMapping("/api/user-subscriptions/me") String changePlan() { throw new AssertionError(); }
        @DeleteMapping("/api/users/me") String withdraw() { throw new AssertionError(); }
        @GetMapping("/api/auth/verify-email") String verifyEmail() { throw new AssertionError(); }
    }

    private JdbcTemplate preparePreview(GenericWebApplicationContext context, SingleConnectionDataSource source,
                                        boolean enabled) throws IOException {
        var db = new JdbcTemplate(source);
        db.execute("CREATE TABLE b2_trial_members (user_id BIGINT)");
        db.execute("CREATE TABLE b2_trial_file_cleanup (file_key VARCHAR(500))");
        db.execute("CREATE TABLE b2_trial_control (id BIGINT, closed_at TIMESTAMP, erasure_head VARCHAR(64))");
        db.update("INSERT INTO b2_trial_control VALUES (1, NULL, ?)", "0".repeat(64));
        MockEnvironment env = local();
        if (enabled) env.setProperty("app.sales.downloads-enabled", "true");
        context.setServletContext(new MockServletContext());
        context.setEnvironment(env);
        context.setClassLoader(new ClassLoader(getClass().getClassLoader()) {
            @Override public java.net.URL getResource(String name) {
                return super.getResource(name.equals("atstudio-sales-candidate") ?
                        "com/atstudio/atstudio/config/SalesCandidate.class" : name);
            }
        });
        new SalesCandidate().initialize(context);
        context.registerBean(JdbcTemplate.class, () -> db);
        new AnnotatedBeanDefinitionReader(context).register(Web.class, Sentinel.class);
        return db;
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "INSERT INTO b2_trial_members VALUES (3)",
            "INSERT INTO b2_trial_file_cleanup VALUES ('pending')",
            "UPDATE b2_trial_control SET closed_at = CURRENT_TIMESTAMP",
            "UPDATE b2_trial_control SET erasure_head = REPEAT('1', 64)",
            "UPDATE b2_trial_control SET erasure_head = '0'",
            "UPDATE b2_trial_control SET erasure_head = NULL",
            "UPDATE b2_trial_control SET id = 2",
            "INSERT INTO b2_trial_control VALUES (2, NULL, REPEAT('0', 64))",
            "DELETE FROM b2_trial_control"
    })
    void refuseTrialResidueBeforeServingRequests(String change) throws IOException {
        try (var source = new SingleConnectionDataSource("jdbc:h2:mem:", true);
             var context = new GenericWebApplicationContext()) {
            preparePreview(context, source, true).execute(change);
            var failure = assertThrows(BeanCreationException.class, context::refresh);
            assertEquals("Sales candidate requires fresh trial state", failure.getMostSpecificCause().getMessage());
        }
    }

    @ParameterizedTest
    @ValueSource(booleans = {false, true})
    void downloadFlagIsIndependentOfCheckoutAndPlayback(boolean enabled) throws Exception {
        try (var source = new SingleConnectionDataSource("jdbc:h2:mem:", true);
             var context = new GenericWebApplicationContext()) {
            preparePreview(context, source, enabled);
            exercise(context, enabled);
        }
    }

    private void exercise(GenericWebApplicationContext context, boolean enabled) throws Exception {
        var tracks = mock(TrackService.class);
        var originals = mock(DownloadService.class);
        context.registerBean(TrackController.class, () -> new TrackController(tracks, null, originals));
        context.refresh();
        var mvc = MockMvcBuilders.webAppContextSetup(context).build();
        var audio = new ByteArrayResource(new byte[]{0,1,2,3}) {
            @Override public String getFilename() { return "fixture.mp3"; }
        };
        when(tracks.getStreamResource(42L)).thenReturn(new TrackService.StreamResource(audio, 4L));
        mvc.perform(get("/api/tracks/42/stream").header("Range", "bytes=1-2"))
                .andExpect(status().isPartialContent()).andExpect(content().bytes(new byte[]{1,2}));
        mvc.perform(head("/api/tracks/42/download")).andExpect(status().isForbidden());
        if (enabled) {
            when(originals.download(42L, null)).thenReturn(audio);
            mvc.perform(get("/api/tracks/42/download")).andExpect(status().isOk());
            verify(originals).download(42L, null);
        } else {
            mvc.perform(get("/api/tracks/42/download")).andExpect(status().isForbidden());
            mvc.perform(get("/api/tracks/42/download")).andExpect(status().isForbidden());
            verifyNoInteractions(originals);
        }
        for (String path : new String[]{"/api/users", "/api/payments/prepare", "/api/admin/payments/refunds"}) {
            mvc.perform(post(path)).andExpect(status().isForbidden());
        }
        mvc.perform(delete("/api/users/me")).andExpect(status().isForbidden());
        mvc.perform(put("/api/user-subscriptions/me")).andExpect(status().isForbidden());
        mvc.perform(get("/api/auth/verify-email")).andExpect(status().isForbidden());
    }
}
