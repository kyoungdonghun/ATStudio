package com.atstudio.atstudio.config;

import com.atstudio.atstudio.dto.payment.BillingAgreementConfirmRequest;
import com.atstudio.atstudio.dto.payment.BillingAgreementPrepareRequest;
import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.BillingAgreementApplicationService;
import org.junit.jupiter.api.Test;
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.RowMapper;
import org.springframework.jdbc.datasource.SingleConnectionDataSource;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.core.io.FileSystemResource;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.web.server.ResponseStatusException;

import java.math.BigDecimal;
import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Path;
import java.time.LocalDate;
import java.util.List;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SalesJourneyTest {
    @Test void onlyPricingReleaseCanRecordAPersonalPriceDecision() throws Exception {
        var url = Path.of("src/salesRelease/resources").toUri().toURL();
        String path = SalesJourney.DECISION.replace("{changeId}", "1");
        try (var loader = new URLClassLoader(new URL[]{url}, null)) {
            for (String id : List.of(SalesJourney.ID, SalesJourney.ANNUAL_ID, SalesJourney.PRICING_ID)) {
                var routes = IntegratedRoutes.loadJourney(id, loader);
                assertEquals(id.equals(SalesJourney.PRICING_ID), routes.allows("POST", SalesJourney.DECISION, path));
                assertEquals(id.equals(SalesJourney.PRICING_ID), routes.allows("DELETE",SalesJourney.SELF,SalesJourney.SELF));
                assertEquals(id.equals(SalesJourney.PRICING_ID), routes.allows("POST",SalesJourney.RESUME,SalesJourney.RESUME));
                assertFalse(routes.allows("POST",SalesJourney.SELF,SalesJourney.SELF));
                assertFalse(routes.allows("DELETE",SalesJourney.RESUME,SalesJourney.RESUME));
                assertFalse(routes.allows("POST", SalesJourney.DECISION, path.replace("/1/", "/0/")));
                assertFalse(routes.allows("GET", SalesJourney.DECISION, path));
                assertFalse(routes.allows("POST","/api/admin/subscriptions/{planId}/price-changes",
                        "/api/admin/subscriptions/1/price-changes"));
            }
        }
    }

    @Test void writesCannotUseMemberReadFallbackOrUnpaidAccess() throws Exception {
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(),eq(Integer.class),eq(false),anyLong())).thenReturn(2,1);
        try {
            for (String path : List.of(SalesJourney.SELF,SalesJourney.RESUME)) {
                var request = new MockHttpServletRequest(path.equals(SalesJourney.SELF) ? "DELETE" : "POST",path);
                request.addHeader("Authorization","Bearer fixture");
                for (String email : List.of("other@example.invalid","buyer@example.invalid")) {
                    var user = new CustomUserDetails(3L,email,"",UserRole.USER,false,true);
                    SecurityContextHolder.getContext().setAuthentication(
                            new UsernamePasswordAuthenticationToken(user,null,user.getAuthorities()));
                    var response = new MockHttpServletResponse();
                    assertFalse(SalesJourney.admit(SalesJourney.PRICING_ID,request,response,path,null,db,null));
                    assertEquals(403,response.getStatus());
                }
            }
            verify(db,times(2)).queryForObject(anyString(),eq(Integer.class),eq(false),eq(3L));
            verify(db,times(2)).query(contains("JOIN sales_entitlement"),any(RowMapper.class),eq(3L),any(LocalDate.class));
        } finally {
            SecurityContextHolder.clearContext();
        }
    }

    @Test void decisionOnlyTakesOneExplicitMemberChoiceAndExactVersion() {
        for (var choice : List.of("ACCEPT","DECLINE","WITHDRAW")) {
            assertTrue(LocalDecisionBody.valid(("{\"choice\":\"" + choice + "\",\"decisionVersion\":0}").getBytes()));
            assertTrue(LocalDecisionBody.valid(("{\"decisionVersion\":55,\"choice\":\"" + choice + "\"}").getBytes()));
        }
        for (var body : List.of("{}", "null", "{\"choice\":\"ACCEPT\"}", "{\"choice\":0,\"decisionVersion\":0}",
                "{\"choice\":\"NEW_CHECKOUT\",\"decisionVersion\":0}", "{\"choice\":\"PLAN_SELECTION\",\"decisionVersion\":0}",
                "{\"choice\":\"ACCEPT\",\"userId\":3,\"decisionVersion\":0}",
                "{\"choice\":\"ACCEPT\",\"decisionVersion\":0,\"decisionVersion\":1}",
                "{\"choice\":\"ACCEPT\",\"choice\":\"DECLINE\",\"decisionVersion\":0}",
                "{\"choice\":\"ACCEPT\",\"decisionVersion\":0}{}")) {
            assertFalse(LocalDecisionBody.valid(body.getBytes()));
        }
        for (var version : List.of("-1","1.0","1e0","null","true","\"1\"","9007199254740992","9223372036854775808")) {
            assertFalse(LocalDecisionBody.valid(("{\"choice\":\"ACCEPT\",\"decisionVersion\":" + version + "}").getBytes()));
        }
    }

    @Test void priceChangeRequiresPaidProofButCannotOpenCheckout() {
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(),eq(Integer.class),eq(false),anyLong())).thenReturn(2);
        when(db.query(contains("JOIN sales_entitlement"),any(RowMapper.class),eq(3L),
                any(LocalDate.class))).thenReturn(List.of(new SalesJourney.Purchase("order","local",8,4,
                        "YEARLY",LocalDate.MAX,LocalDate.MAX,null,true)));
        assertTrue(SalesJourney.allowedCatalog(db,3L,SalesJourney.PRICING_ID,false,true));
        assertFalse(SalesJourney.allowedCatalog(db,4L,SalesJourney.PRICING_ID,false,true));
        assertFalse(SalesJourney.allowedCatalog(db,3L,SalesJourney.PRICING_ID,false,false));
    }

    @Test void renewalRequiresPricingOptInAndExactSignal() throws Exception {
        var input = Map.of("ATS_18_RENEW_ONCE","1");
        assertTrue(RestrictedSales.renewalEnabled(true,SalesJourney.PRICING_ID,input));
        assertFalse(RestrictedSales.renewalEnabled(false,SalesJourney.PRICING_ID,input));
        assertFalse(RestrictedSales.renewalEnabled(true,SalesJourney.PRICING_ID,Map.of()));
        for (var id : List.of(SalesJourney.ID,SalesJourney.ANNUAL_ID,"other"))
            assertFalse(RestrictedSales.renewalEnabled(true,id,input));
        for (var value : List.of("","ATS18_RENEW_ONCE","ATS18_RENEW_ONCE extra\n","ATS18_RENEW_ONCE\n",
                "ATS18_RENEW_ONCE\nX","ATS18_RENEW_ONCE\nATS18_RENEW_ONCE\n"))
            assertEquals(value.equals("ATS18_RENEW_ONCE\n"),RestrictedSales.signal(
                    new java.io.ByteArrayInputStream(value.getBytes(java.nio.charset.StandardCharsets.US_ASCII))));
    }

    @Test void paidAccessRequiresConsistentEvidenceThroughTheFinalPaidDay() {
        var source = new SingleConnectionDataSource("jdbc:h2:mem:" + UUID.randomUUID() + ";MODE=MySQL", true);
        try {
            new ResourceDatabasePopulator(
                    new FileSystemResource("src/salesCandidate/resources/sales-order-evidence.sql"),
                    new FileSystemResource("src/salesCandidate/resources/sales-license-evidence.sql")).execute(source);
            var db = new JdbcTemplate(source);
            LocalDate start = LocalDate.of(2024, 2, 29);
            LocalDate end = start.plusYears(1);
            db.update("""
                    INSERT INTO sales_order_quote VALUES ('q','order',3,1,'STANDARD','INDIVIDUAL','own','r1','t1',
                    'p1',9900,5,1,1,'YEARLY',99000,'KRW',?,99000,'account','five','auto',?,?)
                    """, end, start.atTime(0, 10), start.atStartOfDay());
            db.update("INSERT INTO sales_order_consent VALUES ('q',?,31,TRUE)", start.atTime(0, 1));
            db.update("INSERT INTO sales_order_period VALUES ('q',4,?,?)", start, end);
            db.update("INSERT INTO sales_entitlement VALUES ('order',4,?,?,?,NULL,FALSE)", start, start, end);
            db.update("""
                    INSERT INTO sales_payment_period SELECT order_id,'SUBSCRIBE',4,?,?,'2024-02-29T00:02:00+09:00',?,
                    user_id,subscription_id,plan_name,user_type,rights_scope,rights_version,terms_version,
                    price_version,monthly_list_price,download_per_day,billing_cycle,amount,currency FROM sales_order_quote
                    """, start, end, start.atTime(0, 3));
            db.execute("""
                    CREATE TABLE payment_orders AS SELECT 7 AS id, 'order' AS order_id, 3 AS user_id, 4 AS user_subscription_id,
                    1 AS subscription_id, 'SUBSCRIBE' AS purpose,'DONE' AS status,'YEARLY' AS billing_cycle,
                    99000 AS amount,'KRW' AS currency,'TOSS' AS provider, 8 AS billing_agreement_id,
                    'local' AS pg_transaction_id, CAST(NULL AS VARCHAR(500)) AS provider_payload
                    """);
            db.execute("""
                    CREATE TABLE subscription_payments AS SELECT id AS payment_order_id,user_subscription_id,
                    user_id,subscription_id,billing_cycle,status AS payment_status,amount,provider,billing_agreement_id,
                    pg_transaction_id FROM payment_orders
                    """);
            db.execute("""
                    CREATE TABLE user_subscriptions AS SELECT 4 AS id, 3 AS user_id, 1 AS subscription_id,
                    CAST('ACTIVE' AS VARCHAR(20)) AS status,billing_cycle, starts_on AS started_at, ends_on AS expires_at
                    FROM sales_payment_period
                    """);
            db.execute("ALTER TABLE user_subscriptions ADD pending_subscription_id BIGINT");
            db.execute("ALTER TABLE user_subscriptions ADD pending_billing_cycle VARCHAR(10)");
            db.execute("""
                    CREATE TABLE billing_agreements AS SELECT 8 AS id, user_id, status, expires_at AS next_billing_at,
                    'TOSS' AS provider, 'NONE' AS billing_key_cleanup_status, 'mock' AS billing_key_ciphertext
                    FROM user_subscriptions
                    """);
            assertFalse(SalesJourney.eligibleRenewalChange(db,3,false));
            // Model the case-insensitive comparison on the MySQL payment_orders column.
            db.execute("ALTER TABLE payment_orders ALTER COLUMN pg_transaction_id VARCHAR_IGNORECASE(60)");
            db.update("UPDATE payment_orders SET pg_transaction_id='LOCAL-PAYMENT-14'");
            assertFalse(SalesJourney.eligibleRenewalChange(db,3,false));
            db.update("UPDATE payment_orders SET pg_transaction_id='local-payment-14'");
            assertTrue(SalesJourney.eligibleRenewalChange(db,3,false));
            assertFalse(SalesJourney.eligibleRenewalChange(db,3,true));
            assertFalse(SalesJourney.eligibleRenewalChange(db,4,false));
            db.update("UPDATE user_subscriptions SET status='CANCELLED'");
            assertFalse(SalesJourney.eligibleRenewalChange(db,3,true));
            db.update("UPDATE billing_agreements SET status='CANCELLED'");
            assertTrue(SalesJourney.eligibleRenewalChange(db,3,true));
            db.update("UPDATE payment_orders SET pg_transaction_id='LOCAL-PAYMENT-14'");
            assertFalse(SalesJourney.eligibleRenewalChange(db,3,true));
            db.update("UPDATE payment_orders SET pg_transaction_id='local-payment-14'");
            db.update("UPDATE user_subscriptions SET pending_subscription_id=2");
            assertFalse(SalesJourney.eligibleRenewalChange(db,3,true));
            db.update("UPDATE user_subscriptions SET status='ACTIVE',pending_subscription_id=NULL");
            db.update("UPDATE payment_orders SET pg_transaction_id='local'");
            var receipt = """
                    {"status":"DONE","method":"CARD","paymentKey":"local","orderId":"order","totalAmount":99000,
                     "approvedAt":"2024-02-28T15:02:00Z"}
                    """;
            var lookup = receipt.replace("\"paymentKey\":\"local\"", "\"currency\":\"KRW\"");
            db.update("UPDATE payment_orders SET provider_payload=?", lookup);
            assertTrue(SalesJourney.paidAccess(db, 3, start));
            db.update("UPDATE subscription_payments SET pg_transaction_id='alt'");
            assertFalse(SalesJourney.paidAccess(db, 3, start));
            db.update("UPDATE subscription_payments SET pg_transaction_id='local'");
            for (String invalid : List.of("{}", "invalid", receipt.replace("99000","9900"),
                    receipt.replace("order\"", "other\""), receipt.replace("local", "LOCAL"),
                    lookup.replace("KRW","USD"), lookup.replace("DONE","PENDING"),
                    lookup.replace("\"currency\":\"KRW\",",""),
                    lookup.replace("\"currency\"", "\"paymentKey\":null,\"currency\""),
                    lookup.replace("\"currency\"", "\"paymentKey\":\"alt\",\"currency\""),
                    receipt.replace("15:02", "15:03"))) {
                db.update("UPDATE payment_orders SET provider_payload=?", invalid);
                assertFalse(SalesJourney.paidAccess(db, 3, start));
            }
            db.update("UPDATE payment_orders SET provider_payload=?", receipt);
            assertTrue(SalesJourney.paidAccess(db, 3, start));
            db.update("UPDATE sales_payment_period SET confirmed_kst=?", LocalDate.now().plusDays(3).atStartOfDay());
            assertFalse(SalesJourney.paidAccess(db, 3, start));
            db.update("UPDATE sales_payment_period SET confirmed_kst=?", start.atTime(0, 2));
            assertTrue(SalesJourney.paidAccess(db, 3, start));
            assertTrue(SalesJourney.decisionProof(db, 3, end.plusDays(1)));
            assertTrue(SalesJourney.decisionProof(db, 3, end.plusDays(3)));
            assertFalse(SalesJourney.decisionProof(db, 3, end.plusDays(4)));
            assertFalse(SalesJourney.paidAccess(db, 3, end.plusDays(1)));
            db.update("UPDATE user_subscriptions SET status='CANCELLED'");
            assertTrue(SalesJourney.paidAccess(db, 3, end));
            assertFalse(SalesJourney.paidAccess(db, 3, end.plusDays(1)));
            assertFalse(SalesJourney.paidAccess(db, 4, end));
            db.update("UPDATE sales_entitlement SET revoked=TRUE");
            assertFalse(SalesJourney.paidAccess(db, 3, end));
            assertFalse(SalesJourney.decisionProof(db, 3, end.plusDays(1)));
            db.update("UPDATE sales_entitlement SET revoked=FALSE");
            db.update("UPDATE subscription_payments SET pg_transaction_id='alt'");
            assertFalse(SalesJourney.paidAccess(db, 3, end));
            db.update("UPDATE subscription_payments SET pg_transaction_id='local'");
            db.update("UPDATE sales_order_consent SET accepted_at=?", start.atTime(0, 4));
            assertFalse(SalesJourney.paidAccess(db, 3, end));
            db.update("UPDATE sales_order_consent SET accepted_at=?", start.atTime(0, 1));
            verifyRenewal(db,end,receipt);
        } finally {
            source.destroy();
        }
    }

    private static void verifyRenewal(JdbcTemplate db,LocalDate due,String receipt) {
        var end = due.plusYears(1);
        var approved = due.plusDays(1);
        db.execute("ALTER TABLE payment_orders ADD billing_period_start DATE");
        db.execute("ALTER TABLE payment_orders ADD provider_attempt INT");
        db.update("UPDATE user_subscriptions SET status='ACTIVE',started_at=?,expires_at=?",due,end);
        db.update("UPDATE sales_entitlement SET replaced_by='renew'");
        db.update("INSERT INTO sales_entitlement VALUES ('renew',4,?,?,?,NULL,FALSE)",due,approved,end);
        db.update("""
                INSERT INTO sales_order_terms VALUES ('renew','RENEWAL',4,?,3,1,'STANDARD','INDIVIDUAL','own','r1','t1',
                'p1',9900,5,1,1,'YEARLY',99000,'KRW')
                """,due);
        db.update("""
                INSERT INTO sales_payment_period SELECT order_id,purpose,4,?,?,'2025-03-01T00:02:00+09:00',?,
                user_id,subscription_id,plan_name,user_type,rights_scope,rights_version,terms_version,
                price_version,monthly_list_price,download_per_day,billing_cycle,amount,currency FROM sales_order_terms
                """,due,end,approved.atTime(0,3));
        var renewed = receipt.replace("local","other").replace("2024-02-28","2025-02-28")
                .replace("\"order\"","\"renew\"");
        db.update("""
                INSERT INTO payment_orders VALUES (8,'renew',3,4,1,'RENEWAL','DONE','YEARLY',99000,'KRW',
                'TOSS',8,'other',?,?,2)
                """,renewed,due);
        db.update("INSERT INTO subscription_payments VALUES (8,4,3,1,'YEARLY','DONE',99000,'TOSS',8,'other')");
        assertFalse(SalesJourney.paidAccess(db,3,due,true));
        assertFalse(SalesJourney.paidAccess(db,3,approved));
        assertTrue(SalesJourney.paidAccess(db,3,approved,true));
        assertTrue(SalesJourney.paidAccess(db,3,end,true));
        assertFalse(SalesJourney.paidAccess(db,3,end.plusDays(1),true));
        db.update("UPDATE sales_payment_period SET confirmed_kst=? WHERE order_id='renew'", LocalDate.now().plusDays(3).atStartOfDay());
        assertFalse(SalesJourney.paidAccess(db,3,approved,true));
        db.update("UPDATE sales_payment_period SET confirmed_kst=? WHERE order_id='renew'",approved.atTime(0,3));
        for (String invalid : List.of("{}",renewed+"{}",renewed.replace("99000","99001"),
                renewed.replace("other","local"),renewed.replace("15:02","15:04"))) {
            db.update("UPDATE payment_orders SET provider_payload=? WHERE id=8",invalid);
            assertFalse(SalesJourney.paidAccess(db,3,approved,true));
        }
        db.update("UPDATE payment_orders SET provider_payload=? WHERE id=8",renewed);
        db.update("UPDATE payment_orders SET provider_payload='{}' WHERE id=7");
        assertFalse(SalesJourney.paidAccess(db,3,approved,true));
        db.update("UPDATE payment_orders SET provider_payload=? WHERE id=7",receipt);
        db.update("UPDATE sales_order_terms SET price_version='other'");
        assertFalse(SalesJourney.paidAccess(db,3,approved,true));
    }

    @Test void changedCatalogIsNotAPurchaseOrLegacyPermission() {
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(), eq(Integer.class), anyBoolean(), eq(3L))).thenReturn(2);
        for (String release : new String[]{SalesJourney.ID, SalesJourney.ANNUAL_ID, "other"}) {
            assertFalse(SalesJourney.allowedCatalog(db,3L,release,false,false));
            if (!SalesJourney.ANNUAL_ID.equals(release)) {
                assertFalse(SalesJourney.allowedCatalog(db,3L,release,false,true));
            }
        }
        verify(db,never()).query(anyString(),any(RowMapper.class),anyLong(),any(LocalDate.class));
    }

    @Test void changedCatalogNeedsPaidProofForSameUserOnBothReadAndDelivery() {
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(),eq(Integer.class),eq(false),anyLong())).thenReturn(2);
        when(db.query(contains("JOIN sales_entitlement"),any(RowMapper.class),eq(3L),
                any(LocalDate.class))).thenReturn(List.of(new SalesJourney.Purchase("order","local",8,4,
                        "YEARLY",LocalDate.MAX,LocalDate.MAX,null,true)));
        for (boolean download : new boolean[]{false,true}) {
            assertTrue(SalesJourney.allowedCatalog(db,3L,SalesJourney.ANNUAL_ID,!download,download));
            assertFalse(SalesJourney.allowedCatalog(db,4L,SalesJourney.ANNUAL_ID,!download,download));
        }
    }

    @Test void absentOrInvalidPlanNeverFallsBackToHistoricalAccess() {
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(),eq(Integer.class),eq(false),eq(3L))).thenReturn(0,null,3);
        for (int i=0;i<3;i++) {
            assertFalse(SalesJourney.allowedCatalog(db,3L,SalesJourney.ANNUAL_ID,false,true));
        }
        verify(db,never()).query(anyString(),any(RowMapper.class),anyLong(),any(LocalDate.class));
    }

    @Test void baselineAllowsPurchaseButNeedsProofToDeliverInAnnualFixture() {
        var db = mock(JdbcTemplate.class);
        when(db.queryForObject(anyString(),eq(Integer.class),anyBoolean(),eq(3L))).thenReturn(1);
        when(db.queryForObject(contains("COUNT(*)=0 FROM user_subscriptions"),eq(Boolean.class),eq(3L)))
                .thenReturn(true,false);
        assertTrue(SalesJourney.allowedCatalog(db,3L,SalesJourney.ANNUAL_ID,false,false));
        assertTrue(SalesJourney.allowedCatalog(db,3L,SalesJourney.ANNUAL_ID,true,false));
        assertFalse(SalesJourney.allowedCatalog(db,3L,SalesJourney.ANNUAL_ID,true,false));
        assertFalse(SalesJourney.allowedCatalog(db,3L,SalesJourney.ANNUAL_ID,false,true));
        assertTrue(SalesJourney.allowedCatalog(db,3L,SalesJourney.ID,false,true));
    }

    @Test void annualJourneyRequiresItsOwnIdentityAndRejectsUnknownVersions() throws Exception {
        var url = Path.of("src/salesRelease/resources").toUri().toURL();
        try (var loader = new URLClassLoader(new URL[]{url}, null)) {
            assertTrue(IntegratedRoutes.loadJourney(SalesJourney.ANNUAL_ID, loader).journey);
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.loadJourney("ats-local-other", loader));
            assertThrows(IllegalStateException.class, () -> IntegratedRoutes.load(SalesJourney.ANNUAL_ID, loader));
        }
        assertThrows(IllegalArgumentException.class, () -> SalesJourney.commandGuard(IntegratedRoutes.RELEASE));
        for (String release : new String[]{SalesJourney.ID, SalesJourney.ANNUAL_ID}) {
            var filter = IntegratedRoutes.identityFilter(release).getFilter();
            for (String header : new String[]{SalesJourney.ID, SalesJourney.ANNUAL_ID}) {
                var req = new MockHttpServletRequest("POST", "/api/payments/billing-agreements/prepare");
                req.addHeader("X-ATStudio-App-Mode", "JOURNEY " + header);
                var res = new MockHttpServletResponse();
                filter.doFilter(req, res, (request, response) -> res.setStatus(204));
                assertEquals(release.equals(header) ? 204 : 409, res.getStatus());
                assertEquals("JOURNEY " + release, res.getHeader("X-ATStudio-App-Mode"));
            }
        }
    }

    @Test void annualPriceAndCycleAreEligibleOnlyInTheAnnualBuild() {
        var buyer = CustomUserDetails.builder().id(3L).role(UserRole.USER).email("buyer@example.invalid").build();
        var prepare = new BillingAgreementPrepareRequest(1L, BillingCycle.YEARLY, PaymentPurpose.SUBSCRIBE);
        var confirm = new BillingAgreementConfirmRequest("order", "mock-journey-14", "customer",
                new BigDecimal("99000.00"), "quote");
        for (String release : new String[]{SalesJourney.ID, SalesJourney.ANNUAL_ID}) {
            var target = mock(BillingAgreementApplicationService.class);
            var factory = new ProxyFactory(target);
            factory.setProxyTargetClass(true);
            factory.addAdvisor(SalesJourney.commandGuard(release));
            var service = (BillingAgreementApplicationService) factory.getProxy();
            var key = UUID.randomUUID().toString();
            assertThrows(ResponseStatusException.class, () -> service.prepareBillingAgreement(buyer,
                    new BillingAgreementPrepareRequest(2L, BillingCycle.YEARLY, PaymentPurpose.SUBSCRIBE), key));
            for (String amount : new String[]{"99000.01", "8250", "118800", "0"}) {
                assertThrows(ResponseStatusException.class, () -> service.confirmBillingAgreement(buyer,
                        new BillingAgreementConfirmRequest("order", "mock-journey-14", "customer",
                                new BigDecimal(amount), "quote")));
            }
            if (SalesJourney.ID.equals(release)) {
                assertThrows(ResponseStatusException.class, () -> service.prepareBillingAgreement(buyer, prepare, key));
                assertThrows(ResponseStatusException.class, () -> service.confirmBillingAgreement(buyer, confirm));
                verifyNoInteractions(target);
            } else {
                service.prepareBillingAgreement(buyer, prepare, key);
                service.confirmBillingAgreement(buyer, confirm);
                verify(target).prepareBillingAgreement(buyer, prepare, key);
                verify(target).confirmBillingAgreement(buyer, confirm);
                verifyNoMoreInteractions(target);
            }
        }
    }

    @Test void restrictsIntegrationAndKeepsOldRoutesClosed() throws Exception {
        var url = Path.of("src/salesRelease/resources").toUri().toURL();
        try (var loader = new URLClassLoader(new URL[]{url}, null)) {
            var sales = IntegratedRoutes.loadJourney(SalesJourney.ID,loader);
            var old = IntegratedRoutes.load(IntegratedRoutes.RELEASE,loader);
            for (String row : new String[]{"POST /api/users", "GET /api/auth/verify-email",
                    "POST /api/payments/billing-agreements/confirm","GET /api/tracks/{trackId}/download"}) {
                String[] pair = row.split(" ");
                String uri = pair[1].replace("{trackId}","1");
                assertTrue(sales.allows(pair[0],pair[1],uri));
                assertFalse(old.allows(pair[0],pair[1],uri));
            }
            assertThrows(IllegalStateException.class,()->IntegratedRoutes.loadJourney(IntegratedRoutes.RELEASE,loader));
            assertThrows(IllegalStateException.class,()->IntegratedRoutes.load(SalesJourney.ID,loader));
        }
    }

    @Test void requiresFixedBuyerAndExplicitTrialDeclaration() {
        var r = new RegisterRequest();
        r.setEmail("buyer@example.invalid");
        r.setNickname("Buyer14");
        r.setUserType(UserType.INDIVIDUAL);
        r.setJob(UserJob.EDITOR);
        r.setPhonePersonal("010-0000-0014");
        r.setMarketingAgreed(false);
        assertFalse(SalesJourney.buyer(r));
        r.setAgeConfirmed(true);
        assertFalse(SalesJourney.buyer(r));
        r.setAdultConfirmed(true);
        assertTrue(SalesJourney.buyer(r));
        r.setEmail("other@example.invalid");
        assertFalse(SalesJourney.buyer(r));
    }

    @Test void requiresLoopbackPorts() {
        var map = new HashMap<String,Object>();
        for (String bad : new String[]{"25","0","65536","2020/extra","external"}) {
            assertThrows(IllegalArgumentException.class,()->SalesJourney.port(bad));
        }
        SalesJourney.configure(map,Map.of("ATS_14_MAIL_PORT","1026","ATS_14_TOSS_PORT","34433"));
        MockEnvironment env = new MockEnvironment();
        map.forEach((k,v)->env.setProperty(k,v.toString()));
        assertTrue(SalesJourney.local(env));
        String delete = env.getProperty("app.payment.billing.delete-url");
        env.setProperty("app.payment.billing.delete-url","http://127.0.0.1:34434/delete/{billingKey}");
        assertFalse(SalesJourney.local(env));
        env.setProperty("app.payment.billing.delete-url",delete);
        env.setProperty("spring.mail.port","34433");
        assertFalse(SalesJourney.local(env));
        env.setProperty("spring.mail.port","1026");
        env.setProperty("app.payment.billing.issue-url","https://external.invalid/issue");
        assertFalse(SalesJourney.local(env));
    }

    @Test void onlyCapabilitiesCanBootstrapWithoutTheReleaseMarker() throws Exception {
        var filter = IntegratedRoutes.identityFilter(SalesJourney.ID).getFilter();
        String header = "X-ATStudio-App-Mode";
        String expected = "JOURNEY " + SalesJourney.ID;
        for (String route : new String[]{"/api/auth/verify-email","/api/tracks/1/download",
                "/api/payments/billing-agreements/confirm","/api/users"}) {
            String method = route.endsWith("email") || route.endsWith("download") ? "GET" : "POST";
            for (String[] headers : new String[][]{{},{"INTEGRATED "+IntegratedRoutes.RELEASE},{expected,expected}}) {
                var req = new MockHttpServletRequest(method,route);
                for (String value : headers) req.addHeader(header,value);
                var res = new MockHttpServletResponse();
                filter.doFilter(req,res,(request,response) -> fail("unbound request passed"));
                assertEquals(409,res.getStatus());
            }
            var req = new MockHttpServletRequest(method,route);
            req.addHeader(header,expected);
            var res = new MockHttpServletResponse();
            filter.doFilter(req,res,(request,response) -> res.setStatus(204));
            assertEquals(204,res.getStatus());
        }
        var bootstrap = new MockHttpServletRequest("GET","/api/utils/public-capabilities");
        var res = new MockHttpServletResponse();
        filter.doFilter(bootstrap,res,(request,response) -> res.setStatus(204));
        assertEquals(204,res.getStatus());
        assertEquals(expected,res.getHeader(header));
    }

    @Test void verificationAcceptsOnlyOneCanonicalToken() throws Exception {
        String route = "/api/auth/verify-email";
        String token = UUID.randomUUID().toString();
        for (String[] values : new String[][]{{},{"invalid"},{token,token},{token}}) {
            var req = new MockHttpServletRequest("GET",route);
            for (String value : values) req.addParameter("token",value);
            var res = new MockHttpServletResponse();
            assertEquals(values.length==1 && values[0].equals(token), SalesJourney.admit(SalesJourney.ID, req,res,route,null,null,null));
            assertEquals("no-store",res.getHeader("Cache-Control"));
        }
    }

    @Test void deniesAnonymousBeforeCatalogOrFileAccess() throws Exception {
        var response = new MockHttpServletResponse();
        assertFalse(SalesJourney.admit(SalesJourney.ID, new MockHttpServletRequest(),response,
                "/api/tracks/{trackId}/download",null,null,null));
        assertEquals(403,response.getStatus());
    }

    @Test void fixtureCommandsMustMatchTheStorefrontBeforeTheServiceIsCalled() {
        var target = mock(BillingAgreementApplicationService.class);
        var factory = new ProxyFactory(target);
        factory.setProxyTargetClass(true);
        factory.addAdvisor(SalesJourney.commandGuard(SalesJourney.ID));
        var service = (BillingAgreementApplicationService) factory.getProxy();
        var buyer = CustomUserDetails.builder().id(3L).role(UserRole.USER).email("buyer@example.invalid").build();
        var key = UUID.randomUUID().toString();
        var monthly = BillingCycle.MONTHLY;
        var subscribe = PaymentPurpose.SUBSCRIBE;
        for (var denied : new BillingAgreementPrepareRequest[]{
                new BillingAgreementPrepareRequest(2L, monthly, subscribe),
                new BillingAgreementPrepareRequest(1L, BillingCycle.YEARLY, subscribe),
                new BillingAgreementPrepareRequest(1L, monthly, PaymentPurpose.BILLING_AGREEMENT)}) {
            assertEquals(403, assertThrows(ResponseStatusException.class,
                    () -> service.prepareBillingAgreement(buyer, denied, key)).getStatusCode().value());
        }
        var quote = UUID.randomUUID().toString();
        var auth = "mock-journey-14";
        var price = new BigDecimal("9900.00");
        for (var denied : new BillingAgreementConfirmRequest[]{
                new BillingAgreementConfirmRequest("order", "other", "customer", price, quote),
                new BillingAgreementConfirmRequest("order", auth, "customer", price, null),
                new BillingAgreementConfirmRequest("order", auth, "customer", price, " "),
                new BillingAgreementConfirmRequest("order", auth, "customer", new BigDecimal("9900.01"), quote)}) {
            assertEquals(403, assertThrows(ResponseStatusException.class,
                    () -> service.confirmBillingAgreement(buyer, denied)).getStatusCode().value());
        }
        verifyNoInteractions(target);
        var prepare = new BillingAgreementPrepareRequest(1L, monthly, subscribe);
        var confirm = new BillingAgreementConfirmRequest("order", auth, "customer", price, quote);
        service.prepareBillingAgreement(buyer, prepare, key);
        service.confirmBillingAgreement(buyer, confirm);
        verify(target).prepareBillingAgreement(buyer, prepare, key);
        verify(target).confirmBillingAgreement(buyer, confirm);
    }

    @Test void refusesMismatchedPrincipalsBeforeReadingTheCatalog() throws Exception {
        try {
            for (var user : new CustomUserDetails[]{
                    new CustomUserDetails(3L, "buyer@example.invalid", "", UserRole.ADMIN, false, true),
                    new CustomUserDetails(3L, "buyer@example.invalid", "", UserRole.USER, true, true),
                    new CustomUserDetails(3L, "buyer@example.invalid", "", UserRole.USER, false, false),
                    new CustomUserDetails(2L, "user@example.invalid", "", UserRole.USER, false, true)}) {
                SecurityContextHolder.getContext().setAuthentication(
                        new UsernamePasswordAuthenticationToken(user, null, user.getAuthorities()));
                for (String route : new String[]{"/api/payments/billing-agreements/prepare",
                        "/api/payments/billing-agreements/consent", "/api/payments/billing-agreements/confirm",
                        "/api/tracks/{trackId}/download"}) {
                    var request = new MockHttpServletRequest(route.endsWith("/download") ? "GET" : "POST", route);
                    var response = new MockHttpServletResponse();
                    assertFalse(SalesJourney.admit(SalesJourney.ID, request, response, route, null, null, null));
                    assertEquals(403, response.getStatus());
                }
            }
        } finally {
            SecurityContextHolder.clearContext();
        }
    }
}
