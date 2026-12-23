package com.atstudio.atstudio.config;

import com.atstudio.atstudio.AtStudioApplication;
import com.atstudio.atstudio.service.EmailService;
import com.atstudio.atstudio.service.UserService;
import com.atstudio.atstudio.service.auth.AuthService;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import jakarta.mail.MessagingException;
import jakarta.mail.internet.MimeMessage;
import org.springframework.aop.framework.Advised;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.beans.factory.SmartInitializingSingleton;
import org.springframework.beans.factory.config.BeanDefinition;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.web.servlet.FilterRegistrationBean;
import org.springframework.context.support.GenericApplicationContext;
import org.springframework.core.env.ConfigurableEnvironment;
import org.springframework.core.env.MapPropertySource;
import org.springframework.core.env.StandardEnvironment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSenderImpl;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;

/** Original stage 15. Explicit launch only, one new disposable fixture per comparison. */
final class SalesPcTest {
    static final String ID = "ats-pc-15-20261220";
    static final String ORIGIN = "http://127.0.0.1:19413";
    private static final String FROM = "noreply@atmusic.co.kr";
    private static final String POLICY = "app.consent.policy.";
    private static final String TERMS = """
            운영자가 성인임을 확인한 1명이 이 PC에서 회원가입, 이메일 인증, 로그인, 정기결제 동의 화면과
            토스페이먼츠 TEST 승인 및 안내 메일을 확인합니다. 월 9,900원과 다음 결제일은 시험 표시입니다.
            실제 청구나 자동 갱신은 없으며 음원 원본 다운로드와 이용 권한은 제공하지 않습니다.""";
    private static final String PRIVACY = """
            가입과 인증, 시험 결과 대조에 지정된 Gmail 한 개, 시험용 비밀번호의 해시, 가상 닉네임·전화번호·
            직업과 개인회원 구분, 동의 이력, 인증 및 TEST 주문 기록을 사용합니다. 실제 전화번호나 다른 서비스의
            비밀번호를 입력하지 마세요. 지정한 Gmail로 인증 메일과 시험 결제 안내만 보냅니다.
            결과가 불명확하면 재시도 없이 대조를 위해 보류합니다. 대조가 끝나면 PC의 시험 계정, 연락처,
            인증 및 주문 자료를 삭제하고 익명 결과만 보관합니다. 동의를 거부하면 시험에 참여할 수 없습니다.""";
    private static final String MARKETING = "이 시험에서는 마케팅 수신에 동의하지 않으며 광고성 정보를 보내지 않습니다.";

    static SpringApplication application(String id, Map<String,String> input) throws IOException {
        var p = settings(id, input);
        var receipt = Path.of(input.get("ATS_11B_RECEIPT"));
        var gmail = input.get("ATS_PC_GMAIL");
        var environment = new StandardEnvironment();
        var sources = environment.getPropertySources();
        sources.remove("systemEnvironment");
        sources.remove("systemProperties");
        sources.addFirst(new MapPropertySource("pcTrial", p));
        var app = new SpringApplication(AtStudioApplication.class);
        app.setEnvironment(environment);
        app.setAddCommandLineProperties(false);
        app.addInitializers(context -> {
            validate(context.getEnvironment(), p);
            var generic = (GenericApplicationContext) context;
            SalesPcOrders.register(generic, gmail, "1".equals(input.get("ATS_PC_ADULT_ATTESTED")),
                    input.get("ATS_PC_CLIENT_SHA256"), input.get("ATS_PC_SECRET_SHA256"));
            generic.registerBean("mailSender", VerificationSender.class,
                    () -> new VerificationSender(gmail, input.get("ATS_PC_SMTP_PASSWORD"), receipt));
            generic.registerBean("pcIngress", FilterRegistrationBean.class,
                    () -> SalesPcAccess.ingress((String) p.get("sales.pc.usage-date")));
            var memberGuard = SalesPcAccess.guard(() -> generic.getBean(SalesPcAccess.class));
            generic.registerBean("pcMemberGuard", DefaultPointcutAdvisor.class, () -> memberGuard,
                    bean -> bean.setRole(BeanDefinition.ROLE_INFRASTRUCTURE));
            generic.registerBean("pcMemberStartup", SmartInitializingSingleton.class, () -> () -> {
                for (var type : List.of(UserService.class, EmailService.class, AuthService.class))
                    require(generic.getBean(type) instanceof Advised proxy
                            && java.util.Arrays.asList(proxy.getAdvisors()).contains(memberGuard));
                require(generic.getBean(org.springframework.mail.javamail.JavaMailSender.class)
                        instanceof VerificationSender);
            }, bean -> bean.setLazyInit(false));
            generic.registerBean(SalesPcAccess.class, () -> new SalesPcAccess(gmail,
                    input.get("ATS_PC_CLIENT_KEY"), (String)p.get("sales.local.digest"), receipt,
                    generic.getBean(JdbcTemplate.class), generic.getBean(ConsentPolicyProperties.class).getSignupPolicies()),
                    bean -> bean.setLazyInit(false));
        });
        return app;
    }

    static String today() { return LocalDate.now(ZoneId.of("Asia/Seoul")).toString(); }

    static Map<String,Object> settings(String id, Map<String,String> input) throws IOException {
        require(ID.equals(id) && "1".equals(input.get("ATS_PC_ADULT_ATTESTED")));
        String usageDate = input.get("ATS_PC_USAGE_DATE");
        require(today().equals(usageDate));
        var p = RestrictedSales.settings(id, input);
        p.put("sales.pc.usage-date", usageDate);
        String gmail = input.getOrDefault("ATS_PC_GMAIL","");
        String password = input.getOrDefault("ATS_PC_SMTP_PASSWORD","");
        require(gmail.matches("[a-z0-9._%+-]{1,64}@gmail\\.com") && password.matches("[A-Za-z0-9_-]{16,128}"));
        p.put("server.port", "19412");
        p.put("cors.allowed-origins", ORIGIN);
        p.put("server.forward-headers-strategy", "none");
        p.put("logging.level.root", "OFF");
        p.put("logging.level.org.hibernate.SQL", "OFF");
        p.put("logging.level.org.hibernate.type.descriptor.sql.BasicBinder", "OFF");
        p.put("spring.servlet.multipart.enabled", "false");
        p.put("spring.jackson.deserialization.fail-on-unknown-properties", "true");
        p.put("spring.jackson.deserialization.fail-on-trailing-tokens", "true");
        p.put("spring.mail.port","19125");
        p.put("spring.mail.username","atstudio-app");
        p.put("spring.mail.password",password);
        p.put("spring.mail.properties.mail.smtp.auth","true");
        p.put("app.mail.from",FROM);
        p.put("app.mail.base-url",ORIGIN);
        p.put("app.mail.smtp-external-delivery","true");
        p.put("app.mail.billing.enabled","true");
        p.put("app.mail.billing.dispatch-enabled","true");
        p.put("app.mail.billing.contact-email",gmail);
        p.put(POLICY+"terms-of-service-text",TERMS);
        p.put(POLICY+"privacy-collection-and-use-text",PRIVACY);
        p.put(POLICY+"marketing-text",MARKETING);
        for (String field : List.of("terms-of-service","privacy-collection-and-use","marketing"))
            p.put(POLICY+field+"-version","pc15-20261220");
        p.put("app.payment.toss.client-key", pinned(input, "CLIENT", "ck"));
        p.put("app.payment.toss.secret-key", pinned(input, "SECRET", "sk"));
        var billing = new PaymentProperties.Billing();
        p.put("app.payment.billing.issue-url", billing.getIssueUrl());
        p.put("app.payment.billing.charge-url", billing.getChargeUrl());
        for (String path : List.of("success","fail"))
            p.put("app.payment.billing.auth-"+path+"-url", ORIGIN+"/subscriptions/checkout/"+path);
        return Map.copyOf(p);
    }

    private static String pinned(Map<String,String> input, String name, String type) {
        String key = input.getOrDefault("ATS_PC_"+name+"_KEY","");
        require(key.matches("test_"+type+"_[A-Za-z0-9_-]+") && !key.endsWith("_local_inert"));
        try {
            var hash = MessageDigest.getInstance("SHA-256").digest(key.getBytes(StandardCharsets.US_ASCII));
            require(HexFormat.of().formatHex(hash).equals(input.get("ATS_PC_"+name+"_SHA256")));
            return key;
        } catch (NoSuchAlgorithmException e) { throw new IllegalStateException(e); }
    }

    static void validate(ConfigurableEnvironment env, Map<String,Object> expected) {
        expected.forEach((k,v) -> require(v.equals(env.getProperty(k))));
        var settings = Binder.get(env);
        RestrictedSales.validateDatabase(settings);
        RestrictedSales.validateStorage(env);
        require(env.getActiveProfiles().length == 0 && "validate".equals(env.getProperty("spring.jpa.hibernate.ddl-auto"))
                && "smtp".equals(env.getProperty("app.mail.transport"))
                && !BackgroundTasksEnabledCondition.isEnabled(env));
        for (String key : List.of("app.audio.worker-enabled","app.background-tasks.capture-control-only",
                "app.sales.downloads-enabled","app.listening.enabled","app.listening.pilot-enabled",
                "app.storage.capture-control-enabled","app.acceptance.enabled","app.bootstrap.test-users.enabled",
                "app.mail.campaigns.dispatch-enabled","app.payment.operations.reconciliation-notification-enabled",
                "spring.mail.test-connection","spring.jpa.generate-ddl","spring.jpa.show-sql"))
            require(!BackgroundTasksEnabledCondition.readBoolean(env,key,"false"));
        for (String key : List.of("app.mail.ncp.access-key","app.mail.ncp.secret-key","app.storage.continuity-state-path",
                "app.storage.capture-control-path","oauth2.google.client-id","oauth2.google.client-secret",
                "oauth2.kakao.client-id","oauth2.kakao.client-secret","oauth2.naver.client-id","oauth2.naver.client-secret"))
            require(settings.bind(key,String.class).orElse("").isEmpty());
    }

    static void require(boolean ok) {
        if (!ok) throw new IllegalStateException("PC trial refused");
    }

    // EmailService uses JavaMailSender for ordinary signup. Preserve that transaction, but send
    // only its one message via the existing same-connection AUTH 235 check. No retry on ambiguity.
    static final class VerificationSender extends JavaMailSenderImpl {
        private final String gmail;
        private final Path receipt;

        VerificationSender(String gmail, String password, Path receipt) {
            this.gmail = gmail;
            this.receipt = receipt;
            setHost("127.0.0.1");
            setPort(19125);
            setUsername("atstudio-app");
            setPassword(password);
            getJavaMailProperties().putAll(Map.of("mail.smtp.auth","true","mail.smtp.connectiontimeout","5000",
                    "mail.smtp.timeout","45000","mail.smtp.writetimeout","10000"));
        }

        @Override protected void doSend(MimeMessage[] messages, Object[] originals) {
            require(messages.length == 1);
            MimeMessage message = messages[0];
            try {
                var recipients = message.getAllRecipients();
                var from = message.getFrom();
                require(recipients != null && recipients.length == 1 && gmail.equals(recipients[0].toString())
                        && from != null && from.length == 1 && FROM.equals(from[0].toString())
                        && "[AT.M] 이메일 인증을 완료해주세요".equals(message.getSubject()));
                Files.createFile(receipt.resolveSibling("pc-verification"));
            } catch (MessagingException | IOException rejected) {
                throw new IllegalStateException("PC verification held");
            }
            new AuthenticatedBillingRelay(this).send(message);
        }
    }
}
