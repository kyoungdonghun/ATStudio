package com.atstudio.atstudio.config;

import java.io.IOException;
import java.net.URI;
import java.net.URL;
import java.net.URLClassLoader;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import tools.jackson.databind.ObjectMapper;

import static org.junit.jupiter.api.Assertions.*;

class SalesReleaseTest {
    private static final String RELEASE = "atstudio-sales-release";
    private static final String CANDIDATE = "atstudio-sales-candidate";

    @ParameterizedTest
    @ValueSource(strings = {"", "short", "-ats-sale", "ats.local", "ats-2026\n", "ATS-1234",
            "00000000000000000000000000000000000000000000000000000000000000000"})
    void invalidReleaseId(String id) {
        assertThrows(IllegalArgumentException.class, () -> SalesRelease.listen(id, 0));
    }

    @Test
    void refuseUnpackagedOrOverriddenStart() {
        assertThrows(IllegalStateException.class, () -> SalesRelease.main(new String[0]));
        assertThrows(IllegalStateException.class, () -> SalesRelease.main(new String[]{"--server.port=0"}));
    }

    @Test
    void markersAreExclusive(@TempDir Path dir) throws IOException {
        Path preview = Files.createDirectory(dir.resolve("preview"));
        Path release = Files.createDirectory(dir.resolve("release"));
        try (var loader = new URLClassLoader(new URL[]{preview.toUri().toURL(), release.toUri().toURL()}, null)) {
            assertFalse(SalesDomain.enabled(loader));
            Files.createFile(preview.resolve(CANDIDATE));
            assertTrue(SalesDomain.enabled(loader));
            Files.createFile(release.resolve(RELEASE));
            assertThrows(IllegalStateException.class, () -> SalesDomain.enabled(loader));
            Files.delete(preview.resolve(CANDIDATE));
            assertTrue(SalesDomain.enabled(loader));
            Files.createFile(preview.resolve(RELEASE));
            assertThrows(IllegalStateException.class, () -> SalesDomain.enabled(loader));
            Files.delete(preview.resolve(RELEASE));
            Files.createFile(preview.resolve("atstudio-b2-test"));
            assertThrows(IllegalStateException.class, () -> SalesDomain.enabled(loader));
        }
    }

    @Test
    void holdOnlyExposesCapabilityGet() throws Exception {
        var server = SalesRelease.listen("ats-local-20261220", 0);
        try {
            assertTrue(server.getAddress().getAddress().isLoopbackAddress());
            var client = HttpClient.newBuilder().proxy(HttpClient.Builder.NO_PROXY).build();
            String origin = "http://127.0.0.1:" + server.getAddress().getPort();
            URI path = URI.create(origin + "/api/utils/public-capabilities");
            var response = client.send(HttpRequest.newBuilder(path).GET().build(), HttpResponse.BodyHandlers.ofString());
            assertEquals(200, response.statusCode());
            assertEquals("no-store", response.headers().firstValue("cache-control").orElseThrow());
            var json = new ObjectMapper();
            assertEquals(json.readTree("""
                    {"data":{"passwordLoginEnabled":false,"testUsersEnabled":false,
                    "sales":{"contractVersion":1,"releaseId":"ats-local-20261220","environment":"TEST",
                    "phase":"HOLD","signupEnabled":false,"checkoutEnabled":false,"downloadsEnabled":false}}}
                    """), json.readTree(response.body()));
            for (String method : new String[]{"HEAD", "POST", "PATCH", "DELETE", "OPTIONS"}) {
                var request = HttpRequest.newBuilder(path).method(method, HttpRequest.BodyPublishers.noBody()).build();
                assertEquals(405, client.send(request, HttpResponse.BodyHandlers.discarding()).statusCode());
            }
            for (String route : new String[]{"/", "/api/auth/login", "/api/tracks/1/download",
                    "/api/payments/billing-agreements/confirm", "/api/utils/public-capabilities?mode=live"}) {
                var request = HttpRequest.newBuilder(URI.create(origin + route)).GET().build();
                assertEquals(503, client.send(request, HttpResponse.BodyHandlers.discarding()).statusCode());
            }
        } finally {
            server.stop(0);
        }
    }
}
