package com.atstudio.atstudio.config;

import com.sun.net.httpserver.HttpExchange;
import com.sun.net.httpserver.HttpServer;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;
import java.util.Collections;

/** Stage 11B. No Spring context, credentials, persistence, scheduler or provider in HOLD. */
public final class SalesRelease {
    private static final String CAPABILITIES = "/api/utils/public-capabilities";
    private SalesRelease() {}

    public static void main(String[] args) throws IOException {
        ClassLoader loader = SalesRelease.class.getClassLoader();
        boolean restricted = java.util.Arrays.equals(args, new String[]{"--restricted-local"});
        boolean integrated = java.util.Arrays.equals(args, new String[]{"--integrated-local"});
        boolean journey = java.util.Arrays.equals(args, new String[]{"--journey-local"});
        boolean pc = java.util.Arrays.equals(args, new String[]{"--pc-test"});
        if ((args.length != 0 && !restricted && !integrated && !journey && !pc) || !SalesDomain.enabled(loader)
                || !"TEST HOLD".equals(resource(loader, "atstudio-sales-release").strip())) {
            throw new IllegalStateException("Only packaged TEST HOLD is available");
        }
        String id = resource(loader, "atstudio-sales-release-id");
        if (pc) {
            SalesPcTest.application(id, System.getenv()).run();
            return;
        }
        if (SalesPcTest.ID.equals(id) && args.length != 0) throw new IllegalStateException("Invalid PC entry");
        if (journey) {
            RestrictedSales.start(id, System.getenv(), IntegratedRoutes.loadJourney(id, loader));
            return;
        }
        if (restricted || integrated) {
            RestrictedSales.start(id, System.getenv(), integrated ? IntegratedRoutes.load(id, loader) : null);
            return;
        }
        HttpServer server = listen(id, 18083);
        Runtime.getRuntime().addShutdownHook(new Thread(() -> server.stop(0)));
        System.out.println("Sales release TEST HOLD ready");
    }

    private static String resource(ClassLoader loader, String name) throws IOException {
        var matches = Collections.list(loader.getResources(name));
        if (matches.size() != 1) throw new IllegalStateException("Expected one release identity");
        try (var input = matches.get(0).openStream()) {
            return new String(input.readNBytes(65), StandardCharsets.US_ASCII);
        }
    }

    static HttpServer listen(String releaseId, int port) throws IOException {
        if (!releaseId.matches("[a-z0-9][a-z0-9-]{7,63}")) throw new IllegalArgumentException("Invalid release ID");
        byte[] response = """
                {"data":{"passwordLoginEnabled":false,"testUsersEnabled":false,"sales":{"contractVersion":1,
                "releaseId":"%s","environment":"TEST","phase":"HOLD","signupEnabled":false,
                "checkoutEnabled":false,"downloadsEnabled":false}}}
                """.formatted(releaseId).getBytes(StandardCharsets.UTF_8);
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", port), 16);
        server.createContext("/", exchange -> serve(exchange, response));
        server.start();
        return server;
    }

    private static void serve(HttpExchange exchange, byte[] response) throws IOException {
        try (exchange) {
            exchange.getResponseHeaders().set("Cache-Control", "no-store");
            if (!CAPABILITIES.equals(exchange.getRequestURI().toString())) {
                exchange.sendResponseHeaders(503, -1);
            } else if (!"GET".equals(exchange.getRequestMethod())) {
                exchange.getResponseHeaders().set("Allow", "GET");
                exchange.sendResponseHeaders(405, -1);
            } else {
                exchange.getResponseHeaders().set("Content-Type", "application/json; charset=utf-8");
                exchange.sendResponseHeaders(200, response.length);
                exchange.getResponseBody().write(response);
            }
        }
    }
}
