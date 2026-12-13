package com.atstudio.atstudio.security;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.entity.key.TrackTagId;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.SubscriptionScheduler;
import com.atstudio.atstudio.service.RecurringRenewalService;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.testfixture.SyntheticAudioFixtures;
import jakarta.mail.Multipart;
import jakarta.mail.Part;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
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
    @DynamicPropertySource static void storagePaths(DynamicPropertyRegistry props) throws java.io.IOException {
        props.add("app.storage.public-path", ()->storage.resolve("public").toString());
        props.add("app.storage.private-path", ()->storage.resolve("private").toString());
        if (B2TestRelease.packaged()) {
            var ledger = storage.resolve("trial-exclusions");
            Files.writeString(ledger, "ATSTUDIO-B2-EXCLUSIONS-V1\n", StandardOpenOption.CREATE_NEW);
            props.add("app.b2.trial-ledger", () -> ledger.toString());
            props.add("spring.datasource.url", () -> "jdbc:h2:mem:salesBrowserFixture;MODE=MySQL");
            props.add("spring.sql.init.mode", () -> "always");
            props.add("spring.sql.init.schema-locations", () -> "file:./scripts/database/manual-wi20261212-011-b2-trial.sql");
            props.add("spring.jpa.defer-datasource-initialization", () -> "true");
            // Exercise the release's real startup and signup checks. Both network transports
            // and the provider are replaced with in-process doubles in this fixture.
            assertThat(System.getenv("ATSTUDIO_B2_QA_RUN")).matches("b2-[0-9]{14}");
            String base = "https://atmusic.co.kr";
            props.add("app.background-tasks.enabled", () -> "true");
            props.add("app.payment.toss.client-key", () -> "test_ck_fixture");
            props.add("app.payment.toss.secret-key", () -> "test_sk_fixture");
            props.add("app.payment.billing.auth-success-url", () -> base + "/subscriptions/checkout/success");
            props.add("app.payment.billing.auth-fail-url", () -> base + "/subscriptions/checkout/fail");
            props.add("app.mail.base-url", () -> base);
            props.add("app.mail.from", () -> "noreply@atmusic.co.kr");
            props.add("app.mail.transport", () -> "smtp");
            props.add("app.mail.smtp-external-delivery", () -> "true");
            props.add("spring.mail.properties.mail.smtp.auth", () -> "true");
            props.add("app.mail.billing.enabled", () -> "true");
            props.add("app.mail.billing.dispatch-enabled", () -> "true");
            props.add("app.mail.billing.contact-email", () -> "local.automation.fixture@gmail.com");
            props.add("app.mail.billing.poll-ms", () -> "500");
        }
    }
    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired TrackRepository tracks;
    @Autowired TagRepository tags;
    @Autowired TrackTagRepository trackTags;
    @Autowired JdbcTemplate jdbc;
    @Autowired SubscriptionScheduler scheduler;
    @Autowired RecurringRenewalService renewals;
    @MockitoBean NcpMailTransport mail;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;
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
        when(fake.cancelAgreement(any())).thenReturn(BillingAgreementCancelResult.success("{}"));
        return fake;
    }

    private static void put(Path dir,String name,String data) throws Exception {
        Path tmp=Files.createTempFile(dir,"local-",".tmp");
        Files.writeString(tmp,data);
        Files.move(tmp,dir.resolve(name),StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
    }

    private static String content(Part part) throws Exception {
        Object body=part.getContent();
        if (body instanceof String text) return text;
        if (body instanceof Multipart parts) {
            StringBuilder text=new StringBuilder();
            for(int i=0;i<parts.getCount();i++) text.append(content(parts.getBodyPart(i)));
            return text.toString();
        }
        throw new IllegalArgumentException("Unexpected fixture payload");
    }

    private static void captureVerification(Path dir, String email, String body) throws Exception {
        if(!Set.of("desktop@example.invalid","mobile@example.invalid").contains(email))
            throw new IllegalArgumentException("Unexpected fixture recipient");
        var match=Pattern.compile("/email-verify\\?token=[a-fA-F0-9-]+").matcher(body);
        assertThat(match.find()).isTrue();
        put(dir,"verify-"+email.split("@")[0]+".txt",match.group());
    }

    @Test void serveTwoBrowserJourneys() throws Exception {
        String b2Run=System.getenv("ATSTUDIO_B2_QA_RUN");
        boolean lifecycle="yes".equals(System.getenv("ATSTUDIO_TRIAL_LIFECYCLE"));
        if (lifecycle) {
            assertThat(B2TestRelease.packaged()).isTrue();
            assertThat(b2Run).isNotNull();
        }
        if(b2Run!=null) assertThat(b2Run).matches("b2-[0-9]{14}");
        Path dir=(b2Run==null ? Path.of("build/WI-20261124-ATS-012/run")
            : Path.of(lifecycle ? "build/WI-20261212-ATS-014" : "build/WI-20261212-ATS-004",b2Run,"run")).toAbsolutePath();
        Files.createDirectories(dir);
        try(var existing=Files.list(dir)) {assertThat(existing.toList()).isEmpty();}
        if (B2TestRelease.packaged()) {
            when(smtp.createMimeMessage()).thenAnswer(call -> new MimeMessage(Session.getInstance(new Properties())));
            doAnswer(call -> {
                MimeMessage message=call.getArgument(0);
                String body=content(message);
                String recipient=message.getAllRecipients()[0].toString();
                assertThat(Set.of("desktop@example.invalid","mobile@example.invalid").contains(recipient)).isTrue();
                if (message.getHeader("X-ATStudio-Billing-Event") == null) {
                    assertThat(body.contains("https://atmusic.co.kr/email-verify?token=")).isTrue();
                    captureVerification(dir,recipient,body);
                } else {
                    assertThat(body.contains("가오픈 시험 결제")).isTrue();
                }
                return null;
            }).when(relay).send(any());
            put(dir,"marker","enabled");
        } else {
            when(mail.isEnabled()).thenReturn(true);
            when(mail.submit(anyString(),anyString(),anyString(),anyString())).thenAnswer(call->{
                captureVerification(dir,call.getArgument(1),call.getArgument(3));
                return null;
            });
        }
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
        if (b2Run != null && "yes".equals(System.getenv("ATSTUDIO_B2_CATALOG"))) {
            seedSyntheticCatalog(uploader, target);
            put(dir,"catalog.json","{\"activeTracks\":210,\"tags\":40,\"albums\":0}");
        }
        String digest=HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(audio));
        put(dir,"ready.json","{\"trackId\":"+track.getId()+",\"planId\":"+plan.getId()+",\"sha256\":\""+digest+"\"}");
        Instant deadline=Instant.now().plus(Duration.ofMinutes(45));
        var prior = new HashMap<String,Long>();
        while(!Files.exists(dir.resolve("stop")) && Instant.now().isBefore(deadline)){
            for (String device:List.of("desktop","mobile")) {
                if (lifecycle && Files.exists(dir.resolve("review-"+device)) && !prior.containsKey(device)) {
                    Long id=users.findByEmail(device+"@example.invalid").orElseThrow().getId();
                    prior.put(device,id);
                    assertThat(jdbc.update("UPDATE b2_trial_members SET terms_version='old' WHERE user_id=? AND accepted_at IS NOT NULL",id)).isOne();
                    put(dir,"reviewing-"+device,"verified");
                }
                if(Files.exists(dir.resolve("expire-"+device)) && !Files.exists(dir.resolve("expired-"+device))){
                    Long id=users.findByEmail(device+"@example.invalid").orElseThrow().getId();
                    LocalDate yesterday=LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1);
                    assertThat(jdbc.update("update user_subscriptions set started_at=?,expires_at=? where user_id=? and status='CANCELLED'",yesterday.minusMonths(1),yesterday,id)).isOne();
                    assertThat(jdbc.update("update billing_agreements set next_billing_at=? where user_id=? and status='CANCELLED'",yesterday,id)).isOne();
                    renewals.processDueRenewals(); scheduler.processExpiredSubscriptions();
                    verifyAccount(id);
                    if (lifecycle) {
                        assertThat(prior.get(device)).isEqualTo(id);
                        assertThat(jdbc.queryForObject("select count(*) from billing_mail_notices where user_id=? and kind in ('PAYMENT_SUCCEEDED','CANCELLATION_REQUESTED') and status='ACCEPTED'",Long.class,id)).isEqualTo(2L);
                        assertThat(jdbc.queryForObject("select count(*) from b2_trial_members where user_id=? and terms_version<>'old' and accepted_at is not null",Long.class,id)).isOne();
                        assertThat(jdbc.queryForObject("select count(*) from marketing_choices where user_id=? and allowed=false",Long.class,id)).isPositive();
                    }
                    put(dir,"expired-"+device,"verified");
                }
                if (lifecycle && Files.exists(dir.resolve("withdrawn-"+device)) && !Files.exists(dir.resolve("erased-"+device))) {
                    long id=prior.get(device);
                    assertThat(users.findById(id)).isEmpty();
                    for(String table:List.of("users","b2_trial_members","billing_agreements","payment_orders","subscription_payments",
                            "user_subscriptions","licenses","track_downloads","user_consents","marketing_choices","billing_mail_notices",
                            "campaign_recipients","email_verification_tokens","password_reset_tokens")) {
                        String keyColumn="users".equals(table) ? "id" : "user_id";
                        assertThat(jdbc.queryForObject("SELECT count(*) FROM "+table+" WHERE "+keyColumn+"=?",Long.class,id)).as(table).isZero();
                    }
                    Files.deleteIfExists(dir.resolve("verify-"+device+".txt"));
                    put(dir,"erased-"+device,"verified");
                }
            }
            Thread.sleep(200);
        }
        for(String device:List.of("desktop","mobile")) {
            assertThat(Files.exists(dir.resolve("expired-"+device))).isTrue();
            var user=users.findByEmail(device+"@example.invalid").orElseThrow();
            if (lifecycle) {
                assertThat(Files.exists(dir.resolve("erased-"+device))).isTrue();
                assertThat(user.getId()).isNotEqualTo(prior.get(device));
                for(String table:List.of("billing_agreements","payment_orders","subscription_payments","user_subscriptions","licenses",
                        "track_downloads","marketing_choices","billing_mail_notices","campaign_recipients")) {
                    assertThat(jdbc.queryForObject("SELECT count(*) FROM "+table+" WHERE user_id=?",Long.class,user.getId())).as(table).isZero();
                }
                assertThat(jdbc.queryForObject("SELECT count(*) FROM user_consents WHERE user_id=? AND consent_type='MARKETING'",Long.class,user.getId())).isZero();
            } else verifyAccount(user.getId());
            Files.deleteIfExists(dir.resolve("verify-"+device+".txt"));
        }
        verify(toss,times(2)).charge(any());
        if (B2TestRelease.packaged()) {
            if (lifecycle) {
                verify(toss,times(2)).cancelAgreement(any());
                assertThat(users.findById(uploader.getId())).isPresent();
                assertThat(tracks.count()).isEqualTo(210L);
                assertThat(tags.count()).isEqualTo(40L);
                assertThat(Files.readAllBytes(target)).isEqualTo(audio);
                put(dir,"lifecycle.json","{\"priorIdentityChecks\":2,\"verifiedErasedAccounts\":2,\"freshAccounts\":2,\"fakeKeyRevocations\":2,\"catalogIntact\":true}");
            } else for (String kind:List.of("PAYMENT_SUCCEEDED","CANCELLATION_REQUESTED")) {
                assertThat(jdbc.queryForObject("select count(distinct user_id) from billing_mail_notices where kind=? and status='ACCEPTED'",Long.class,kind)).isEqualTo(2L);
            }
            verify(relay,times(lifecycle ? 8 : 6)).send(any());
            verify(smtp,never()).send(any(MimeMessage.class));
            verify(mail,never()).submit(anyString(),anyString(),anyString(),anyString());
            put(dir,"mail.json","{\"verification\":"+(lifecycle ? 4 : 2)+",\"payment\":2,\"cancellation\":2,\"external\":0}");
        } else verifyNoInteractions(smtp);
        put(dir,"receipt.json","{\"verifiedAccounts\":2,\"charges\":2,\"additionalCharges\":0}");
    }

    // Local sample size only. The fixture never imports user media, album art or catalog titles.
    private void seedSyntheticCatalog(User uploader, Path audio) throws Exception {
        List<Tag> labels = new ArrayList<>();
        for (TagType type : List.of(TagType.USAGE, TagType.GENRE, TagType.MOOD, TagType.INSTRUMENT)) {
            for (int i = 1; i <= 10; i++) {
                labels.add(tags.save(Tag.builder().name("Sample " + type + " " + i).type(type).build()));
            }
        }
        List<Track> items = new ArrayList<>();
        for (int i = 2; i <= 210; i++) {
            String key = "tracks/audio/sample-" + i + ".mp3";
            Files.copy(audio, storage.resolve("public").resolve(key));
            items.add(Track.builder().title("Sample track " + i).bpm(90).tonality("C").duration(6)
                    .audioFile(key).user(uploader).isActive(true).build());
        }
        tracks.saveAllAndFlush(items);
        List<TrackTag> links = new ArrayList<>();
        for (int i = 0; i < items.size(); i++) {
            Track item = items.get(i);
            Tag label = labels.get(i % labels.size());
            links.add(TrackTag.builder().id(new TrackTagId(item.getId(), label.getId()))
                    .track(item).tag(label).build());
        }
        trackTags.saveAllAndFlush(links);
        assertThat(tracks.count()).isEqualTo(210);
        assertThat(tags.count()).isEqualTo(40);
        assertThat(jdbc.queryForObject("select count(*) from albums", Long.class)).isZero();
    }

    private void verifyAccount(long id) {
        for(String table:List.of("payment_orders","subscription_payments","licenses","track_downloads")) {
            assertThat(jdbc.queryForObject("select count(*) from "+table+" where user_id=?",Long.class,id)).isEqualTo(1L);
        }
        assertThat(jdbc.queryForObject("select status from user_subscriptions where user_id=?",String.class,id)).isEqualTo("EXPIRED");
        assertThat(jdbc.queryForObject("select count(*) from user_consents where user_id=?",Long.class,id)).isGreaterThanOrEqualTo(2L);
    }
}
