package com.atstudio.atstudio.config;

import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.security.CustomUserDetails;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.core.env.MapPropertySource;
import org.springframework.mail.javamail.MimeMessageHelper;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.util.HashMap;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static com.atstudio.atstudio.config.SalesPcTest.*;
import static org.junit.jupiter.api.Assertions.*;

class SalesPcAccessTest {
    @TempDir Path root;
    private final String gmail = UUID.randomUUID()+"@gmail.com";

    private String pin(String text) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8)));
    }

    private Map<String,String> inputs() throws Exception {
        var p = root.toRealPath();
        var digest = "a".repeat(64);
        Files.writeString(p.resolve("reserved"),digest);
        var inputs = new HashMap<>(Map.of("ATS_11B_USER","ats11b","ATS_11B_PORT","18829",
                "ATS_11B_PUBLIC",Files.createDirectory(p.resolve("public")).toString(),
                "ATS_11B_PRIVATE",Files.createDirectory(p.resolve("private")).toString(),
                "ATS_11B_RECEIPT",Files.writeString(p.resolve("receipt"),digest).toString(),
                "ATS_11B_PASSWORD", UUID.randomUUID().toString(),"ATS_PC_GMAIL",gmail,
                "ATS_PC_ADULT_ATTESTED","1","ATS_PC_SMTP_PASSWORD",UUID.randomUUID().toString()));
        inputs.put("ATS_PC_USAGE_DATE", today());
        for (String kind : List.of("CLIENT","SECRET")) {
            String key = (kind.equals("CLIENT")?"test_ck_":"test_sk_")+UUID.randomUUID();
            inputs.put("ATS_PC_"+kind+"_KEY",key);
            inputs.put("ATS_PC_"+kind+"_SHA256",pin(key));
        }
        return inputs;
    }

    private MockEnvironment environment(Map<String,Object> p) {
        var environment = new MockEnvironment().withProperty("spring.jpa.hibernate.ddl-auto","validate")
                .withProperty("app.mail.transport","smtp");
        environment.getPropertySources().addLast(new MapPropertySource("trial",p));
        return environment;
    }

    @Test void isolatedSettings() throws Exception {
        var raw = inputs();
        raw.put("SPRING_DATASOURCE_URL","elsewhere");
        raw.put("SERVER_ADDRESS","0.0.0.0");
        raw.put("ATS_18_RENEW_ONCE","1");
        var p = settings(ID,raw);
        validate(environment(p),p);
        assertEquals("jdbc:mysql://127.0.0.1:18829/ats11b_sales",p.get("spring.datasource.url"));
        assertEquals("127.0.0.1",p.get("server.address"));
        assertEquals("19412",p.get("server.port"));
        assertEquals("19125",p.get("spring.mail.port"));
        assertEquals("false",p.get("app.background-tasks.enabled"));
        assertEquals("true",p.get("spring.mail.properties.mail.smtp.auth"));
        assertEquals(ORIGIN,p.get("app.mail.base-url"));
        var billing = new PaymentProperties.Billing();
        assertEquals(billing.getIssueUrl(),p.get("app.payment.billing.issue-url"));
        assertEquals(billing.getChargeUrl(),p.get("app.payment.billing.charge-url"));
        for (String key : List.of("billing.delete-url","billing.payment-lookup-by-order-id-url","toss.cancel-url"))
            assertTrue(p.get("app.payment."+key).toString().startsWith("http://127.0.0.1:1/"));
        for (String key : List.of("server.port","app.background-tasks.enabled","spring.mail.password",
                "spring.mail.host","app.payment.billing.charge-url","app.consent.policy.terms-of-service-text",
                "spring.datasource.hikari.jdbc-url","app.listening.enabled","oauth2.google.client-id"))
            assertThrows(IllegalStateException.class,()->validate(environment(p).withProperty(key,"true"),p),key);
        assertThrows(IllegalStateException.class,()->settings(SalesJourney.ID,raw));
    }

    @ParameterizedTest @ValueSource(strings={"CLIENT_SHA256","SECRET_SHA256","CLIENT_KEY","SECRET_KEY",
            "ADULT_ATTESTED","GMAIL","SMTP_PASSWORD","USAGE_DATE"})
    void inputsAreRequired(String key) throws Exception {
        var raw = inputs();
        raw.remove("ATS_PC_"+key);
        assertThrows(IllegalStateException.class,()->settings(ID,raw));
    }

    @Test void evenMatchingPinsRejectWrongKeyType() throws Exception {
        var raw = inputs();
        for (String key : List.of("live_ck_"+UUID.randomUUID(),"test_ck_local_inert",raw.get("ATS_PC_SECRET_KEY"))) {
            raw.put("ATS_PC_CLIENT_KEY",key);
            raw.put("ATS_PC_CLIENT_SHA256",pin(key));
            assertThrows(IllegalStateException.class,()->settings(ID,raw));
        }
    }

    @Test void policiesAndRegistration() throws Exception {
        var consent = Binder.get(environment(settings(ID,inputs())))
                .bind("app.consent.policy",ConsentPolicyProperties.class).get();
        consent.prepareSignupPolicies();
        var policies = consent.getSignupPolicies();
        for (var doc : List.of(policies.terms(),policies.privacy(),policies.marketing())) {
            assertEquals("pc15-20261220@"+pin(doc.text()),doc.version());
            assertFalse(doc.text().contains("Local rehearsal only"));
        }
        var r = new RegisterRequest();
        r.setEmail(gmail);
        r.setNickname("Maildeadbeef");
        r.setPhonePersonal("010-0000-0015");
        r.setJob(UserJob.EDITOR);
        r.setUserType(UserType.INDIVIDUAL);
        r.setAgeConfirmed(true);
        r.setTermsAgreed(true);
        r.setPrivacyAgreed(true);
        r.setMarketingAgreed(false);
        r.setTermsVersion(policies.terms().version());
        r.setPrivacyVersion(policies.privacy().version());
        r.setMarketingVersion(policies.marketing().version());
        assertFalse(SalesPcAccess.buyer(r,gmail,policies));
        r.setAdultConfirmed(true);
        assertTrue(SalesPcAccess.buyer(r,gmail,policies));
        assertFalse(SalesPcAccess.buyer(r,"admin@example.invalid",policies));
        r.setAdultConfirmed("true");
        assertFalse(SalesPcAccess.buyer(r,gmail,policies));
        r.setAdultConfirmed(true);
        r.setMarketingAgreed(true);
        assertFalse(SalesPcAccess.buyer(r,gmail,policies));
        r.setMarketingAgreed(false);
        r.setPrivacyVersion(policies.terms().version());
        assertFalse(SalesPcAccess.buyer(r,gmail,policies));
    }

    private MockHttpServletRequest request(String method, String path) {
        var req = new MockHttpServletRequest(method,path);
        req.setRemoteAddr("127.0.0.1");
        req.addHeader("Host","127.0.0.1:19412");
        req.addHeader("Origin",ORIGIN);
        req.addHeader("X-ATStudio-App-Mode",SalesPcAccess.MODE);
        return req;
    }

    @Test void ingressIdentity() throws Exception {
        var req = request("GET","/api/utils/public-capabilities");
        var res = new MockHttpServletResponse();
        SalesPcAccess.ingress(today()).getFilter().doFilter(req,res,(a,b)->res.setStatus(204));
        assertEquals(204,res.getStatus());
        assertEquals("PC-TEST ats-pc-15-20261220",res.getHeader("X-ATStudio-Sales-Mode"));
        for (String name : List.of("Origin","Host","X-ATStudio-App-Mode")) {
            var wrong = request("GET","/api/users/me");
            wrong.addHeader(name,"invalid");
            assertFalse(SalesPcAccess.allowed(wrong));
            wrong.removeHeader(name);
            assertEquals(name.equals("Origin"),SalesPcAccess.allowed(wrong));
        }
        req.setRemoteAddr("192.0.2.1");
        assertFalse(SalesPcAccess.allowed(req));
    }

    @Test void expiredCheckCannotStartOrServe() throws Exception {
        var raw = inputs();
        raw.put("ATS_PC_USAGE_DATE", "2000-01-01");
        assertThrows(IllegalStateException.class, () -> settings(ID,raw));
        var req = request("GET","/api/utils/public-capabilities");
        var res = new MockHttpServletResponse();
        SalesPcAccess.ingress("2000-01-01").getFilter().doFilter(req,res,(a,b)->fail());
        assertEquals(403,res.getStatus());
    }

    @Test void strictQueryAndPaths() {
        var plans = request("GET","/api/subscriptions");
        assertFalse(SalesPcAccess.allowed(plans));
        plans.setQueryString("userType=INDIVIDUAL");
        assertTrue(SalesPcAccess.allowed(plans));
        plans.setQueryString("userType=INDIVIDUAL&userType=BUSINESS");
        assertFalse(SalesPcAccess.allowed(plans));
        var verify = request("GET","/api/auth/verify-email");
        verify.setQueryString("token="+UUID.randomUUID());
        assertTrue(SalesPcAccess.allowed(verify));
        verify.setQueryString(verify.getQueryString()+"&token=invalid");
        assertFalse(SalesPcAccess.allowed(verify));
        assertTrue(SalesPcAccess.allowed(request("GET","/api/payments/orders/ATS-BILL-20261220-FA012345/outcome")));
        for (String path : List.of("/api/users","/api/auth/logout","/api/auth/login",
                "/api/payments/billing-agreements/prepare","/api/payments/billing-agreements/consent",
                "/api/payments/billing-agreements/confirm")) {
            assertTrue(SalesPcAccess.allowed(request("POST",path)));
            assertFalse(SalesPcAccess.allowed(request("GET",path)));
        }
    }

    @ParameterizedTest @ValueSource(strings={"/api/auth/refresh","/api/auth/reset-password","/api/auth/resend-verification",
            "/api/users/3","/api/admin/payments","/uploads/tracks/audio/source.wav","/api/tracks/1/stream",
            "/api/tracks/1/download","/api/users/../users/me","/api/payments/orders/other/outcome"})
    void unrelatedRequestsDenied(String path) {
        for (String method : List.of("GET","POST","HEAD","DELETE","OPTIONS","PUT"))
            assertFalse(SalesPcAccess.allowed(request(method,path)));
    }

    @Test void memberIsOnlyTheDesignatedVerifiedPrincipal() {
        try {
            for (long id : List.of(1L,2L,3L,4L)) {
                var user = CustomUserDetails.builder().id(id).role(UserRole.USER).email(gmail).isProfileComplete(true).build();
                SecurityContextHolder.getContext().setAuthentication(new UsernamePasswordAuthenticationToken(
                        user,null,user.getAuthorities()));
                assertEquals(id==3,SalesPcAccess.member(gmail));
                assertFalse(SalesPcAccess.member("user@example.invalid"));
            }
        } finally { SecurityContextHolder.clearContext(); }
    }

    @Test void unrelatedOrAlreadyClaimedMailNeverReachesTransport() throws Exception {
        var sender = new VerificationSender(gmail,UUID.randomUUID().toString(),root.resolve("receipt"));
        var msg = sender.createMimeMessage();
        var helper = new MimeMessageHelper(msg,true,"UTF-8");
        helper.setSubject("[AT.M] 이메일 인증을 완료해주세요");
        helper.setFrom("noreply@atmusic.co.kr");
        helper.setTo("user@example.invalid");
        assertThrows(IllegalStateException.class,()->sender.send(msg));
        Files.createFile(root.resolve("pc-verification"));
        helper.setTo(gmail);
        assertThrows(IllegalStateException.class,()->sender.send(msg));
    }
}
