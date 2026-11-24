package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.SubscriptionScheduler;
import com.atstudio.atstudio.service.RecurringRenewalService;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.testfixture.SyntheticAudioFixtures;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.convention.TestBean;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.math.BigDecimal;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.*;
import java.util.*;
import java.util.regex.Pattern;
import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

/** Opt-in live local fixture for exercising the built SPA through a loopback proxy. */
@EnabledIfEnvironmentVariable(named="ATSTUDIO_BROWSER_FIXTURE", matches="local-only")
@SpringBootTest(webEnvironment=SpringBootTest.WebEnvironment.DEFINED_PORT, properties={
    "server.port=19412","server.address=127.0.0.1","server.ssl.enabled=false",
    "spring.datasource.url=jdbc:h2:mem:salesBrowserFixture","spring.jpa.hibernate.ddl-auto=create-drop",
    "app.listening.enabled=false","app.bootstrap.test-users.enabled=false","app.background-tasks.enabled=false",
    "app.audio.worker-enabled=false","app.security.trusted-client-identity.enabled=true",
    "app.mail.transport=ncp","app.mail.base-url=http://127.0.0.1:19413","app.consent.policy.bind-at-signup=true",
    "app.consent.policy.terms-of-service-text=Local terms fixture","app.consent.policy.privacy-collection-and-use-text=Local privacy fixture",
    "app.consent.policy.marketing-text=Local marketing fixture"
})
class SalesBrowserFixtureTest {
    private static final String ORIGIN="http://127.0.0.1:19413";
    @TempDir static Path storage;
    @DynamicPropertySource static void storagePaths(DynamicPropertyRegistry props) {
        props.add("app.storage.public-path", ()->storage.resolve("public").toString());
        props.add("app.storage.private-path", ()->storage.resolve("private").toString());
    }
    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired TrackRepository tracks;
    @Autowired JdbcTemplate jdbc;
    @Autowired SubscriptionScheduler scheduler;
    @Autowired RecurringRenewalService renewals;
    @MockitoBean NcpMailTransport mail;
    @MockitoBean JavaMailSender smtp;
    @TestBean TossBillingProvider toss;

    static TossBillingProvider toss() {
        var fake=mock(TossBillingProvider.class);
        when(fake.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        when(fake.supportsPureDeterministicPrepare()).thenReturn(true);
        when(fake.prepareAgreement(any())).thenAnswer(call-> {
            BillingAgreementPrepareCommand cmd=call.getArgument(0);
            return new BillingAgreementPrepareResult(PaymentProviderType.TOSS,"TOSS_BILLING_AUTH","{}",Map.of(
                "customerKey",cmd.providerCustomerKey(),"clientKey","test_ck_fixture","method","CARD",
                "successUrl",ORIGIN+"/subscriptions/checkout/success","failUrl",ORIGIN+"/subscriptions/checkout/fail"));
        });
        when(fake.confirmAgreement(any())).thenAnswer(call->BillingAgreementConfirmResult.success(
            "fixture-agreement-"+UUID.randomUUID(),"CARD","****","{}"));
        when(fake.charge(any())).thenAnswer(call->BillingChargeResult.success(
            "fixture-charge-"+UUID.randomUUID(),"CARD","****","{}"));
        return fake;
    }

    private static void put(Path dir,String name,String data) throws Exception {
        Path tmp=Files.createTempFile(dir,"local-",".tmp");
        Files.writeString(tmp,data);
        Files.move(tmp,dir.resolve(name),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
    }

    @Test void serveTwoBrowserJourneys() throws Exception {
        Path dir=Path.of("build/WI-20261124-ATS-012/run").toAbsolutePath();
        Files.createDirectories(dir);
        try(var existing=Files.list(dir)) {assertThat(existing.toList()).isEmpty();}
        when(mail.isEnabled()).thenReturn(true);
        when(mail.submit(anyString(),anyString(),anyString(),anyString())).thenAnswer(call->{
            String email=call.getArgument(1),body=call.getArgument(3);
            if(!Set.of("desktop@example.invalid","mobile@example.invalid").contains(email))
                throw new IllegalArgumentException("unexpected local recipient");
            var match=Pattern.compile("/email-verify\\?token=[a-fA-F0-9-]+").matcher(body);
            assertThat(match.find()).isTrue();
            put(dir,"verify-"+email.split("@")[0]+".txt",match.group());
            return null;
        });
        var uploader=users.saveAndFlush(User.builder().nickname("Local Creator").role(UserRole.ADMIN)
            .email("artist@example.invalid").password("unused").isVerified(true).build());
        var plan=plans.saveAndFlush(Subscription.builder().name("STANDARD").userType(UserType.INDIVIDUAL)
            .priceMonthly(BigDecimal.TEN).priceYearly(BigDecimal.valueOf(100)).downloadPerDay(1).maxPlaylists(1).build());
        byte[] audio=SyntheticAudioFixtures.mp3Cbr(128,6);
        String key="tracks/audio/journey.mp3";
        Path target=storage.resolve("public").resolve(key);
        Files.createDirectories(target.getParent()); Files.write(target,audio);
        var track=tracks.saveAndFlush(Track.builder().title("Journey").bpm(90).tonality("C").duration(6)
            .audioFile(key).user(uploader).isActive(true).build());
        String digest=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(audio));
        put(dir,"ready.json","{\"trackId\":"+track.getId()+",\"planId\":"+plan.getId()+",\"sha256\":\""+digest+"\"}");
        Instant deadline=Instant.now().plus(Duration.ofMinutes(45));
        while(!Files.exists(dir.resolve("stop")) && Instant.now().isBefore(deadline)){
            for (String device:List.of("desktop","mobile")) {
                if(Files.exists(dir.resolve("expire-"+device)) && !Files.exists(dir.resolve("expired-"+device))){
                    Long id=users.findByEmail(device+"@example.invalid").orElseThrow().getId();
                    LocalDate yesterday=LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1);
                    assertThat(jdbc.update("update user_subscriptions set started_at=?,expires_at=? where user_id=? and status='CANCELLED'",yesterday.minusMonths(1),yesterday,id)).isOne();
                    assertThat(jdbc.update("update billing_agreements set next_billing_at=? where user_id=? and status='CANCELLED'",yesterday,id)).isOne();
                    renewals.processDueRenewals(); scheduler.processExpiredSubscriptions();
                    verifyAccount(id);
                    put(dir,"expired-"+device,"verified");
                }
            }
            Thread.sleep(200);
        }
        for(String device:List.of("desktop","mobile")) {
            assertThat(Files.exists(dir.resolve("expired-"+device))).isTrue();
            verifyAccount(users.findByEmail(device+"@example.invalid").orElseThrow().getId());
            Files.deleteIfExists(dir.resolve("verify-"+device+".txt"));
        }
        verify(toss,times(2)).charge(any()); verifyNoInteractions(smtp);
        put(dir,"receipt.json","{\"verifiedAccounts\":2,\"charges\":2,\"additionalCharges\":0}");
    }

    private void verifyAccount(long id) {
        for(String table:List.of("payment_orders","subscription_payments","licenses","track_downloads")) {
            assertThat(jdbc.queryForObject("select count(*) from "+table+" where user_id=?",Long.class,id)).isEqualTo(1L);
        }
        assertThat(jdbc.queryForObject("select status from user_subscriptions where user_id=?",String.class,id)).isEqualTo("EXPIRED");
        assertThat(jdbc.queryForObject("select count(*) from user_consents where user_id=?",Long.class,id)).isGreaterThanOrEqualTo(2L);
    }
}
