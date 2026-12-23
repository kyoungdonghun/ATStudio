package com.atstudio.atstudio.config;

import com.atstudio.atstudio.security.*;
import com.atstudio.atstudio.service.SalesRecordingController;
import jakarta.servlet.Filter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.*;
import java.util.stream.Stream;
import org.aopalliance.intercept.MethodInvocation;
import org.junit.jupiter.api.*;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.MethodSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Import;
import org.springframework.http.HttpMethod;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.authorization.method.PreAuthorizeAuthorizationManager;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.test.context.junit.jupiter.web.SpringJUnitWebConfig;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.springframework.web.cors.CorsConfigurationSource;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerInterceptor;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.config.annotation.EnableWebMvc;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.security.test.web.servlet.setup.SecurityMockMvcConfigurers.springSecurity;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.request;

/** Resolve real MVC mappings but stop before argument binding or any controller business call. */
@SpringJUnitWebConfig(SalesHeldRoutesTest.Config.class)
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class SalesHeldRoutesTest {
    private static final String ID = SalesJourney.PRICING_ID;
    private static final String MODE = "X-ATStudio-App-Mode";
    private static final String PATTERN = HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE;
    @Autowired WebApplicationContext context;
    @TempDir static Path root;
    private MockMvc ordinary;
    private MockMvc pricing;
    private RestrictedSales.Policy policy;
    private final PreAuthorizeAuthorizationManager methods = new PreAuthorizeAuthorizationManager();

    @Configuration(proxyBeanMethods = false)
    @EnableWebMvc
    @Import(SecurityConfig.class)
    static class Config {
        @Bean JwtAuthenticationFilter jwtAuthenticationFilter() {
            return new JwtAuthenticationFilter(mock(JwtTokenProvider.class), mock(CustomUserDetailsService.class));
        }
        @Bean AcceptanceHostFilter acceptanceHostFilter() {
            return new AcceptanceHostFilter(new AcceptanceProperties());
        }
        @Bean AuthRateLimitFilter authRateLimitFilter() {
            var properties = new AuthRateLimitProperties();
            properties.setEnabled(false); // The matrix reuses a single synthetic client.
            return new AuthRateLimitFilter(properties, mock(TrustedClientIdentityResolver.class));
        }
        @Bean CorsConfigurationSource corsConfigurationSource() {
            return request -> null;
        }
    }

    record Row(String role, String operation, String controller, String control) {
        @Override public String toString() { return operation; }
    }

    static Stream<Row> rows() throws Exception {
        var rows = Files.readAllLines(Path.of("scripts/validation/sales_held_operations.psv")).stream()
                .skip(1).map(line -> line.split("\\|"))
                .map(p -> new Row(p[0], p[1], p[2], p[3])).toList();
        assertEquals(37, rows.size());
        assertEquals(37, rows.stream().map(Row::operation).distinct().count());
        return rows.stream();
    }

    @BeforeAll void setup() throws Exception {
        var digest = "a".repeat(64);
        var receipt = Files.writeString(root.toRealPath().resolve("receipt"), digest);
        Files.writeString(receipt.resolveSibling("reserved"), digest);
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(), eq(Boolean.class))).thenReturn(true);
        when(db.queryForList(anyString(), eq(String.class), eq(ID))).thenReturn(List.of(digest));
        var resources = Path.of("src/salesRelease/resources").toUri().toURL();
        try (var loader = new URLClassLoader(new URL[]{resources}, null)) {
            policy = new RestrictedSales.Policy(ID, digest, receipt, db, mock(SalesRecordingController.class),
                    IntegratedRoutes.loadJourney(ID, loader));
        }
        List<Object> controllers = new ArrayList<>();
        for (var name : rows().map(Row::controller).distinct().toList())
            controllers.add(mock(Class.forName("com.atstudio.atstudio.controller." + name)));
        var chain = context.getBean("springSecurityFilterChain", Filter.class);
        ordinary = MockMvcBuilders.standaloneSetup(controllers.toArray())
                .apply(springSecurity(chain)).addInterceptors(new HandlerInterceptor() {
                    @Override public boolean preHandle(HttpServletRequest request, HttpServletResponse response,
                                                       Object handler) {
                        var method = (HandlerMethod)handler;
                        var call = mock(MethodInvocation.class);
                        when(call.getThis()).thenReturn(method.getBean());
                        when(call.getMethod()).thenReturn(method.getMethod());
                        when(call.getArguments()).thenReturn(new Object[method.getMethod().getParameterCount()]);
                        var result = methods.authorize(() -> SecurityContextHolder.getContext().getAuthentication(), call);
                        // 204 is the probe's success signal, not an endpoint response.
                        response.setStatus(result == null || result.isGranted() ? 204 : 403);
                        return false;
                    }
                }).build();
        pricing = MockMvcBuilders.standaloneSetup(controllers.toArray())
                .addFilters(IntegratedRoutes.identityFilter(ID).getFilter())
                .apply(springSecurity(chain)).addInterceptors(policy).build();
    }

    static String concrete(String route) {
        return route.replace("{provider}", "google").replace("{key}", "site_title")
                .replaceAll("\\{[a-zA-Z]+}", "1");
    }

    enum Actor {
        GUEST, USER, ADMIN, MIXED;
        boolean admitted(String role) {
            return switch (role) {
                case "P" -> true;
                case "M" -> this != GUEST;
                case "U", "B" -> this == USER; // Business membership is a separate service rule.
                case "A" -> this == ADMIN || this == MIXED;
                default -> throw new IllegalArgumentException(role);
            };
        }
    }

    @ParameterizedTest(name = "{0}") @MethodSource("rows")
    void checksOrdinaryRolesAndKeepsPricingAndPcClosed(Row row) throws Exception {
        var pair = row.operation.split(" ");
        var path = concrete(pair[1]);
        for (var actor : Actor.values()) {
            var req = request(HttpMethod.valueOf(pair[0]), path);
            if (actor != Actor.GUEST) req.with(user("fixture").roles(actor == Actor.MIXED
                    ? new String[]{"USER", "ADMIN"} : new String[]{actor.name()}));
            if (pair[0].equals("POST") && (path.startsWith("/api/company-certifications")
                    || path.equals("/api/tracks") || path.equals("/api/admin/payments/settlements/import")))
                req.contentType("multipart/form-data");
            else req.contentType("application/json");
            int denial = actor == Actor.GUEST ? 401 : 403;
            var normal = ordinary.perform(req).andReturn();
            assertEquals(actor.admitted(row.role) ? 204 : denial, normal.getResponse().getStatus(), actor.name());
            if (actor.admitted(row.role)) {
                assertEquals(pair[1], normal.getRequest().getAttribute(PATTERN));
                assertEquals(row.controller, ((HandlerMethod)normal.getHandler()).getBeanType().getSimpleName());
            }
            var result = pricing.perform(req.header(MODE, "JOURNEY " + ID)).andReturn();
            var response = result.getResponse();
            assertEquals("JOURNEY " + ID, response.getHeader(MODE));
            assertEquals(actor == Actor.GUEST && !row.role.equals("P") ? 401 : 403, response.getStatus(), actor.name());
            if (actor.admitted(row.role)) {
                assertEquals(pair[1], result.getRequest().getAttribute(PATTERN));
                assertEquals(row.controller, ((HandlerMethod)result.getHandler()).getBeanType().getSimpleName());
            }
        }
        assertFalse(policy.routes().allows(pair[0], pair[1], path), row.operation);
        assertFalse(SalesPcAccess.allowed(pcRequest(pair[0], path)));
        assertTrue(SalesPcAccess.allowed(pcRequest("POST", "/api/auth/login")));

        // Exercise the nearest read through the actual pricing policy with synthetic readiness evidence.
        var neighbor = row.control.split(" ");
        var read = new MockHttpServletRequest(neighbor[0], concrete(neighbor[1]));
        read.setAttribute(PATTERN, neighbor[1]);
        if (neighbor[1].equals("/api/auth/verify-email"))
            read.addParameter("token", "00000000-0000-4000-8000-000000000000");
        assertTrue(policy.preHandle(read, new MockHttpServletResponse(), mock(HandlerMethod.class)), row.control);
    }

    private static MockHttpServletRequest pcRequest(String method, String path) {
        var request = new MockHttpServletRequest(method, path);
        request.setRemoteAddr("127.0.0.1");
        request.addHeader("Host", "127.0.0.1:19412");
        request.addHeader(MODE, SalesPcAccess.MODE);
        return request;
    }
}
