package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.SalesRecordingController;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.context.annotation.ClassPathScanningCandidateComponentProvider;
import org.springframework.core.type.filter.AnnotationTypeFilter;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.mock.web.MockMultipartHttpServletRequest;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerMapping;
import org.springframework.web.servlet.mvc.method.annotation.RequestMappingHandlerMapping;
import org.springframework.web.servlet.resource.ResourceHttpRequestHandler;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class IntegratedRoutesTest {
    private static final Path ASSETS = Path.of("src/salesRelease/resources");
    private static final String ID = IntegratedRoutes.RELEASE;
    @TempDir Path root;

    private static IntegratedRoutes manifest() throws Exception {
        try (var loader = new URLClassLoader(new URL[]{ASSETS.toUri().toURL()}, null)) {
            return IntegratedRoutes.load(ID, loader);
        }
    }

    @Test void pinsSingleManifestAndIdentity() throws Exception {
        try (var loader = new URLClassLoader(new URL[]{root.toUri().toURL()}, null)) {
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.load(ID, loader));
            Files.writeString(root.resolve("integrated-routes.txt"),"GET /api/downloads\n");
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.load(ID, loader));
        }
        try (var loader = new URLClassLoader(new URL[]{ASSETS.toUri().toURL(), root.toUri().toURL()}, null)) {
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.load(ID, loader));
        }
        try (var loader = new URLClassLoader(new URL[]{ASSETS.toUri().toURL()}, null)) {
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.load("ats-local-11c-20261220", loader));
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.load("ats-local-13-20261220", loader));
        }
    }

    @Test void metadataAndArtworkStayEditableWithoutAudioIngestion() throws Exception {
        var policy = policy(mock(SalesRecordingController.class));
        var handler = mock(HandlerMethod.class);
        var edit = new MockMultipartHttpServletRequest();
        edit.setMethod("PUT");
        edit.setRequestURI("/api/tracks/1");
        edit.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE, "/api/tracks/{trackId}");
        edit.setParameter("title", "Local title");
        assertTrue(policy.preHandle(edit, new MockHttpServletResponse(), handler));
        edit.addFile(new MockMultipartFile("thumbnail","cover.png","image/png",new byte[]{1}));
        assertTrue(policy.preHandle(edit, new MockHttpServletResponse(), handler));
        edit.addFile(new MockMultipartFile("audioFile","source.wav","audio/wav",new byte[]{2}));
        var denied = new MockHttpServletResponse();
        assertFalse(policy.preHandle(edit, denied, handler));
        assertEquals(403, denied.getStatus());
        assertFalse(policy.preHandle(request("PUT","/api/tracks/{trackId}","/api/tracks/1"),
                new MockHttpServletResponse(), handler));
    }

    @Test void releaseHeaderPrecedesDenialsAndRejectsMismatchedWrites() throws Exception {
        var filter = IntegratedRoutes.identityFilter().getFilter();
        String header = "X-ATStudio-App-Mode";
        String marker = "INTEGRATED " + ID;
        for (int code : List.of(200, 401, 403)) {
            var req = new MockHttpServletRequest("POST", "/api/auth/login");
            req.addHeader(header, marker);
            var res = new MockHttpServletResponse();
            filter.doFilter(req, res, (request,response) -> {
                assertEquals(marker, res.getHeader(header));
                res.setStatus(code);
            });
            assertEquals(code, res.getStatus());
        }
        for (String other : List.of("INTEGRATED ats-local-13-20261220", "RESTRICTED " + ID, "")) {
            var req = new MockHttpServletRequest("POST", "/api/likes/1");
            req.addHeader(header, other);
            var res = new MockHttpServletResponse();
            filter.doFilter(req, res, (request,response) -> fail("unexpected write"));
            assertEquals(409, res.getStatus());
            assertEquals(marker, res.getHeader(header));
        }
    }

    @Test void everyAllowedOperationMatchesAnExistingSpringMapping() throws Exception {
        var expected = new HashSet<>(Files.readAllLines(ASSETS.resolve("integrated-routes.txt")));
        var routes = manifest();
        for (var op : expected) {
            var parts = op.split(" ");
            assertTrue(routes.allows(parts[0], parts[1], parts[1].replaceAll("\\{[a-zA-Z]+}", "1")), op);
        }
        var scanner = new ClassPathScanningCandidateComponentProvider(false);
        scanner.addIncludeFilter(new AnnotationTypeFilter(RestController.class));
        class Mappings extends RequestMappingHandlerMapping {
            void check(Class<?> type) {
                for (var method : type.getDeclaredMethods()) {
                    var mapping = getMappingForMethod(method, type);
                    if (mapping == null) continue;
                    for (var verb : mapping.getMethodsCondition().getMethods())
                        for (var path : mapping.getPatternValues()) expected.remove(verb + " " + path);
                }
            }
        }
        var mappings = new Mappings();
        for (var bean : scanner.findCandidateComponents("com.atstudio.atstudio"))
            mappings.check(Class.forName(bean.getBeanClassName(), false, getClass().getClassLoader()));
        // The packaged sales marker is absent on the unit-test classpath, so Spring skips these two.
        mappings.check(com.atstudio.atstudio.controller.PurchaseConsentController.class);
        mappings.check(com.atstudio.atstudio.controller.SalesRefundController.class);
        assertTrue(expected.isEmpty(), expected::toString);
    }

    private RestrictedSales.Policy policy(SalesRecordingController catalog) throws Exception {
        String digest = "a".repeat(64);
        var path = Files.writeString(root.toRealPath().resolve("receipt"), digest);
        Files.writeString(path.resolveSibling("reserved"), digest);
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(), eq(Boolean.class))).thenReturn(true);
        when(db.queryForList(anyString(), eq(String.class), eq(ID))).thenReturn(List.of(digest));
        return new RestrictedSales.Policy(ID, digest, path, db, catalog, manifest());
    }

    @Test void integratedStillRequiresFreshProofAndSeparateStream() throws Exception {
        var catalog = mock(SalesRecordingController.class);
        var policy = policy(catalog);
        var handler = mock(HandlerMethod.class);
        var req = request("GET", "/api/admin/stats", "/api/admin/stats");
        req.setQueryString("page=1&size=10");
        assertTrue(policy.preHandle(req, new MockHttpServletResponse(), handler));
        var cap = new MockHttpServletResponse();
        assertFalse(policy.preHandle(request("GET","/api/utils/public-capabilities","/api/utils/public-capabilities"),cap,handler));
        assertTrue(cap.getContentAsString().contains("\"phase\":\"INTEGRATED\""));
        assertTrue(cap.getContentAsString().contains("\"downloadsEnabled\":false"));
        for (String pathName : List.of("/api/tracks/1/download", "/api/auth/signup", "/api/payments/billing-agreements/confirm",
                "/api/admin/mail-campaigns/send", "/api/users/me/password")) {
            for (String verb : List.of("POST","GET")) {
                var response = new MockHttpServletResponse();
                assertFalse(policy.preHandle(request(verb,pathName,pathName),response,handler));
                assertEquals(403, response.getStatus());
            }
        }
        String stream = "/api/tracks/{trackId}/stream";
        assertFalse(policy.preHandle(request("GET",stream,"/api/tracks/1/stream"),new MockHttpServletResponse(),handler));
        when(catalog.separateStream("1")).thenReturn(true);
        assertTrue(policy.preHandle(request("GET",stream,"/api/tracks/1/stream"),new MockHttpServletResponse(),handler));
        for (String value : List.of("0","01","-1","1;x","%31","1/2","12345678901234567890"))
            assertFalse(policy.preHandle(request("GET","/api/tracks/{trackId}","/api/tracks/"+value),new MockHttpServletResponse(),handler));
        var resource = new ResourceHttpRequestHandler();
        var art = request("GET","/uploads/**","/uploads/tracks/thumbnail/abc-42.png");
        assertTrue(policy.preHandle(art,new MockHttpServletResponse(),resource));
        for (String name : List.of("audio/a.wav","thumbnail/../audio/a.png","thumbnail/a.svg","thumbnail/a.jpg.mp3"))
            assertFalse(policy.preHandle(request("GET","/uploads/**","/uploads/tracks/"+name),new MockHttpServletResponse(),resource));
        Files.delete(policy.receipt());
        for (var request : List.of(req,art)) {
            var res = new MockHttpServletResponse();
            assertFalse(policy.preHandle(request,res,request == req ? handler : resource));
            assertEquals(503, res.getStatus());
        }
    }

    private static MockHttpServletRequest request(String method, String pattern, String uri) {
        var request = new MockHttpServletRequest(method, uri);
        request.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE,pattern);
        return request;
    }
}
