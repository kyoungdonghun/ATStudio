package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.SalesRecordingController;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.web.method.HandlerMethod;
import org.springframework.web.servlet.HandlerMapping;

import java.nio.file.*;
import java.util.*;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class RestrictedSalesTest {
    static final String ID = "ats-local-11c-20261220";
    static final String HASH = "a".repeat(64);
    @TempDir Path root;
    Path proof() throws Exception {
        var p = root.toRealPath();
        Files.writeString(p.resolve("reserved"),HASH);
        return Files.writeString(p.resolve("receipt"),HASH);
    }
    @Test void syntheticSettings(@TempDir Path temp) throws Exception {
        var p = temp.toRealPath();
        var file = Files.writeString(p.resolve("receipt"),HASH);
        var input = new HashMap<>(Map.of("ATS_11B_USER","ats11b","ATS_11B_PORT","18829",
                "ATS_11B_PUBLIC",p.resolve("public").toString(),"ATS_11B_PRIVATE",p.resolve("private").toString(),
                "ATS_11B_RECEIPT",file.toString(),"ATS_11B_PASSWORD",UUID.randomUUID().toString(),
                "SPRING_DATASOURCE_URL","invalid"));
        assertThrows(IllegalStateException.class,()->RestrictedSales.settings(ID,input));
        var reserved = Files.writeString(p.resolve("reserved"),HASH);
        input.put("ATS_11B_RECEIPT",reserved.toString());
        assertThrows(IllegalStateException.class,()->RestrictedSales.settings(ID,input));
        input.put("ATS_11B_RECEIPT",file.toString());
        var settings = RestrictedSales.settings(ID,input);
        assertEquals("jdbc:mysql://127.0.0.1:18829/ats11b_sales",settings.get("spring.datasource.url"));
        assertEquals("false",settings.get("app.background-tasks.enabled"));
        for (var field : List.of("USER","PORT","PUBLIC","PRIVATE","PASSWORD")) {
            var copy = new HashMap<>(input);
            copy.put("ATS_11B_"+field,"");
            assertThrows(IllegalStateException.class,()->RestrictedSales.settings(ID,copy));
        }
        Files.writeString(file,HASH+"x");
        assertThrows(IllegalStateException.class,()->RestrictedSales.settings(ID,input));
    }

    JdbcTemplate db() {
        var db=mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(),eq(Boolean.class))).thenReturn(true);
        when(db.queryForList(anyString(),eq(String.class),eq(ID))).thenReturn(List.of(HASH));
        return db;
    }

    @Test void mismatchedReceipt() throws Exception {
        var db=db();
        var path=proof();
        assertThrows(IllegalStateException.class,()->new RestrictedSales.Policy(ID,"b".repeat(64),path,db,null));
        when(db.queryForList(anyString(),eq(String.class),eq(ID))).thenReturn(List.of());
        assertThrows(IllegalStateException.class,()->new RestrictedSales.Policy(ID,HASH,path,db,null));
        when(db.queryForList(anyString(),eq(String.class),eq(ID))).thenReturn(List.of(HASH));
        when(db.queryForObject(anyString(),eq(Boolean.class))).thenReturn(false);
        assertThrows(IllegalStateException.class,()->new RestrictedSales.Policy(ID,HASH,path,db,null));
    }

    @Test void lostLaunchAfterStart() throws Exception {
        var path=proof();
        var policy=new RestrictedSales.Policy(ID,HASH,path,db(),mock(SalesRecordingController.class));
        var route="/api/auth/login";
        var req=new MockHttpServletRequest("POST",route);
        req.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE,route);
        assertTrue(policy.preHandle(req,new MockHttpServletResponse(),mock(HandlerMethod.class)));
        Files.delete(path);
        var res=new MockHttpServletResponse();
        assertFalse(policy.preHandle(req,res,mock(HandlerMethod.class)));
        assertEquals(503,res.getStatus());
    }

    @Test void refusalWhenReservationChangesOrStreamProofFails() throws Exception {
        var path=proof();
        var recordings=mock(SalesRecordingController.class);
        var policy=new RestrictedSales.Policy(ID,HASH,path,db(),recordings);
        verify(recordings).initializeStreams();
        var req=new MockHttpServletRequest("GET","/api/tracks/1/stream");
        req.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE,"/api/tracks/{trackId}/stream");
        var denied=new MockHttpServletResponse();
        assertFalse(policy.preHandle(req,denied,mock(HandlerMethod.class)));
        assertEquals(403,denied.getStatus());
        when(recordings.separateStream("1")).thenReturn(true);
        assertTrue(policy.preHandle(req,new MockHttpServletResponse(),mock(HandlerMethod.class)));
        Files.writeString(path.resolveSibling("reserved"),"f".repeat(64));
        var pending=new MockHttpServletResponse();
        assertFalse(policy.preHandle(req,pending,mock(HandlerMethod.class)));
        assertEquals(503,pending.getStatus());
    }

    @Test void restrictedMethodsAndQueries() throws Exception {
        var policy=new RestrictedSales.Policy(ID,HASH,proof(),db(),mock(SalesRecordingController.class));
        String route="/api/tracks";
        var req=new MockHttpServletRequest("HEAD",route);
        req.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE,route);
        assertFalse(policy.preHandle(req,new MockHttpServletResponse(),mock(HandlerMethod.class)));
        req.setMethod("GET");
        assertTrue(policy.preHandle(req,new MockHttpServletResponse(),mock(HandlerMethod.class)));
        req.setQueryString("page=1");
        assertFalse(policy.preHandle(req,new MockHttpServletResponse(),mock(HandlerMethod.class)));
    }

    @ParameterizedTest @ValueSource(strings={"/api/payments/billing-agreements/confirm","/api/tracks/{trackId}/download",
             "/api/auth/register","/api/tracks/admin","/api/admin/payments/refund","/api/auth/social/google",
             "/api/tags","/api/tracks/batch","/api/auth/refresh"})
    void forbidden(String path) throws Exception {
        var policy=new RestrictedSales.Policy(ID,HASH,proof(),db(),mock(SalesRecordingController.class));
        for(var method:List.of("POST","GET","HEAD","PUT","PATCH","DELETE")) {
            var req=new MockHttpServletRequest(method,path);
            req.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE,path);
            var res=new MockHttpServletResponse();
            assertFalse(policy.preHandle(req,res,mock(HandlerMethod.class)));
            assertEquals(403,res.getStatus());
        }
    }

    @ParameterizedTest @ValueSource(strings={"prepare","consent"})
    void missingRights(String action) throws Exception {
        var catalog=mock(SalesRecordingController.class);
        var policy=new RestrictedSales.Policy(ID,HASH,proof(),db(),catalog);
        String path="/api/payments/billing-agreements/"+action;
        var req=new MockHttpServletRequest("POST",path);
        req.setAttribute(HandlerMapping.BEST_MATCHING_PATTERN_ATTRIBUTE,path);
        var res=new MockHttpServletResponse();
        assertFalse(policy.preHandle(req,res,mock(HandlerMethod.class)));
        assertEquals(409,res.getStatus());
        when(catalog.catalogReady()).thenReturn(true);
        assertTrue(policy.preHandle(req,new MockHttpServletResponse(),mock(HandlerMethod.class)));
    }
}
