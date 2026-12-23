package com.atstudio.atstudio.config;

import jakarta.servlet.DispatcherType;
import jakarta.servlet.Filter;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.core.Ordered;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.Collections;
import java.util.HexFormat;
import java.util.Set;
import java.util.stream.Collectors;

/** Explicit allowlist for the synthetic drill only. Spring still checks the actor and owner. */
final class IntegratedRoutes {
    static final String RELEASE = "ats-local-13r-20261220";
    private static final String PIN = "436ad14d6de992c515bd74c0bc9c0712f1951719ef05e6eaedbf1b7f8a8585eb";
    private final Set<String> routes;

    // Set before Spring Security and admission filters, including for their denial responses.
    static FilterRegistrationBean<Filter> identityFilter() {
        return identityFilter(RELEASE);
    }
    static FilterRegistrationBean<Filter> identityFilter(String id) {
        boolean journey = SalesJourney.supports(id);
        if (!journey && !RELEASE.equals(id)) throw new IllegalArgumentException("Unknown sales release");
        String header = "X-ATStudio-App-Mode";
        String identity = journey ? "JOURNEY " + id : "INTEGRATED " + RELEASE;
        Filter filter = (request, response, chain) -> {
            var req = (HttpServletRequest) request;
            var res = (HttpServletResponse) response;
            res.setHeader(header, identity);
            var provided = Collections.list(req.getHeaders(header));
            boolean bootstrap = "GET".equals(req.getMethod()) && "/api/utils/public-capabilities".equals(req.getRequestURI());
            if (provided.isEmpty() ? journey && !bootstrap : !provided.equals(java.util.List.of(identity))) {
                res.setStatus(HttpServletResponse.SC_CONFLICT);
                return;
            }
            chain.doFilter(request, response);
        };
        var registration = new FilterRegistrationBean<>(filter);
        registration.setOrder(Ordered.HIGHEST_PRECEDENCE + 5);
        registration.setDispatcherTypes(DispatcherType.REQUEST, DispatcherType.ASYNC, DispatcherType.ERROR);
        registration.setAsyncSupported(true);
        registration.addUrlPatterns("/*");
        return registration;
    }

    final boolean journey;
    private IntegratedRoutes(String manifest, boolean journey) {
        this.journey = journey;
        routes = manifest.lines().collect(Collectors.toUnmodifiableSet());
    }

    static IntegratedRoutes load(String id, ClassLoader loader) throws IOException {
        return read(id, loader, false);
    }
    static IntegratedRoutes loadJourney(String id, ClassLoader loader) throws IOException {
        return read(id, loader, true);
    }
    private static IntegratedRoutes read(String id, ClassLoader loader, boolean journey) throws IOException {
        boolean pricing = journey && SalesJourney.PRICING_ID.equals(id);
        var matches = Collections.list(loader.getResources(pricing ? "pricing-routes.txt" : journey ? "journey-routes.txt" : "integrated-routes.txt"));
        if (!(journey ? SalesJourney.supports(id) : RELEASE.equals(id)) || matches.size() != 1)
            throw new IllegalStateException("Expected one integrated release manifest");
        try (var stream = matches.get(0).openStream()) {
            String manifest = new String(stream.readNBytes(16384), StandardCharsets.US_ASCII).replace("\r\n", "\n");
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(manifest.getBytes(StandardCharsets.US_ASCII));
            if (!(pricing ? SalesJourney.PRICING_PIN : journey ? SalesJourney.PIN : PIN).equals(HexFormat.of().formatHex(digest))) throw new IllegalStateException("Unexpected routes");
            return new IntegratedRoutes(manifest, journey);
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException(impossible);
        }
    }

    boolean allows(String method, String pattern, String uri) {
        if (!routes.contains(method + " " + pattern)) return false;
        return uri.matches(pattern.replace("{key}", "[A-Za-z0-9_-]{1,128}")
                .replace("{orderID}", "[A-Za-z0-9_-]{1,128}")
                .replaceAll("\\{[a-zA-Z]+}", "[1-9][0-9]{0,18}"));
    }

    boolean artwork(String method, String uri) {
        return method.equals("GET") && uri.matches(
                "/uploads/(tracks/thumbnail|albums/thumbnails|playlists/thumbnails)/[A-Za-z0-9_-]{1,128}\\.(png|jpg|jpeg|webp)");
    }
}
