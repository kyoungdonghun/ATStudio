import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.dto.payment.*;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.*;
import com.atstudio.atstudio.service.mail.*;
import com.atstudio.atstudio.service.payment.billing.*;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.service.payment.provider.refund.*;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import jakarta.persistence.EntityManagerFactory;
import javax.sql.DataSource;
import org.springframework.context.annotation.*;
import org.springframework.core.env.MapPropertySource;
import org.springframework.data.jpa.repository.config.EnableJpaRepositories;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.mail.javamail.JavaMailSenderImpl;
import org.springframework.orm.jpa.*;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.annotation.EnableTransactionManagement;

import java.io.*;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.util.*;

/** Non-listening, single-order operator for the isolated sales candidate. Private JSON lines only. */
public final class SalesOrderJourney {
    static final ObjectMapper JSON = new ObjectMapper();
    static final BigDecimal AMOUNT = BigDecimal.valueOf(1000);
    static final String PLAN = "ATStudio isolated TEST";
    static final String ADMIN = "operator@example.invalid";
    static final String ORDER_FORMAT = "ATS-BILL-[0-9]{8}-[A-F0-9]{8}";
    final AnnotationConfigApplicationContext context = new AnnotationConfigApplicationContext();
    final Path directory;
    final String recipient;
    final boolean dry;
    final boolean recovery;
    final boolean freshSchema;
    User member, operator;
    String order, customer;
    boolean preparedHere;
    final BoundedProvider provider;

    static void require(boolean ok) { if (!ok) throw new IllegalStateException("HOLD"); }
    static String sha(String value) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));
    }
    static String field(JsonNode j, String name, String pattern) {
        String v = j.path(name).asText("");
        require(v.matches(pattern));
        return v;
    }

    @Configuration(proxyBeanMethods = false)
    @EnableTransactionManagement(proxyTargetClass = true)
    @EnableJpaRepositories(basePackages = "com.atstudio.atstudio.repository")
    @Import({JpaConfig.class, PaymentCommandKeyFactory.class, BillingCustomerKeyGenerator.class, BillingKeyCrypto.class,
        PaymentCommandTransactionService.class, BillingAgreementApplicationService.class, BillingAgreementPrepareTransactionService.class,
        BillingAgreementCleanupTransactionService.class, BillingAgreementCleanupProviderExecutor.class,
        PaymentReconciliationIncidentService.class, PaymentRefundTransactionService.class, AdminPaymentRefundService.class,
        PaymentOperationAuditLogService.class, PaymentReceiptEvidenceService.class, RenewalNoticeService.class,
        BillingMailOutbox.class, BillingMailDispatcher.class, AuthenticatedBillingRelay.class})
    static class Config {
        @Bean LocalContainerEntityManagerFactoryBean entityManagerFactory(DataSource ds, DbSchema schema) {
            var factory = new LocalContainerEntityManagerFactoryBean();
            factory.setDataSource(ds);
            factory.setPackagesToScan("com.atstudio.atstudio.entity");
            factory.setJpaVendorAdapter(new HibernateJpaVendorAdapter());
            factory.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto", schema.create() ? "create" : "validate"));
            return factory;
        }
        @Bean JpaTransactionManager transactionManager(EntityManagerFactory factory) { return new JpaTransactionManager(factory); }
        @Bean JdbcTemplate jdbcTemplate(DataSource ds) { return new JdbcTemplate(ds); }
        // Only default playlist creation is reachable on checkout. No upload, mutation or pilot services are exposed.
        @Bean PlaylistService playlists(PlaylistRepository p, PlaylistTrackRepository pt, UserRepository u,
                TrackRepository t, UserSubscriptionRepository s) { return new PlaylistService(p,pt,u,t,s,null,null,null); }
        // The legacy reconciliation email branch is disabled by PaymentProperties. It has no usable transport.
        @Bean EmailService legacyMail() { return new EmailService(null,null,null,null,null,null,null); }
    }
    record DbSchema(boolean create) {}

    SalesOrderJourney(JsonNode open) throws Exception {
        require("open".equals(open.path("op").asText()));
        String mode = field(open,"mode","start|recover|dry");
        dry = mode.equals("dry");
        recovery = mode.equals("recover");
        directory = Path.of(open.path("directory").asText()).toRealPath();
        require(!directory.toString().contains(";"));
        String client = field(open,"client","test_ck_[a-zA-Z0-9_-]+");
        String secret = field(open,"secret","test_sk_[a-zA-Z0-9_-]+");
        recipient = field(open,"recipient","[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+");
        if (dry) {
            require(recipient.equals("fixture@example.invalid"));
            require(directory.startsWith(Path.of(System.getProperty("java.io.tmpdir")).toRealPath())
                    && directory.endsWith("dry-state"));
        } else {
            require(sha(client).equals(SensTrialSubmit.routingPin("toss-test-client")) && sha(secret).equals(SensTrialSubmit.routingPin("toss-test-secret")) && sha(recipient).equals(SensTrialSubmit.routingPin("recipient")));
            require(directory.equals(Path.of(System.getenv("LOCALAPPDATA"),"ATStudio","Private","wi009-sales-order-20261202").toAbsolutePath().normalize()));
        }
        String contact = field(open,"contact","[A-Za-z0-9._%+-]{1,64}@gmail\\.com");
        String pass = field(open,"dbPassword","[a-fA-F0-9]{64}");
        String encryption = field(open,"encryptionKey","[A-Za-z0-9+/]{43}=");
        require(Base64.getDecoder().decode(encryption).length == 32);
        String smtpPass = field(open,"smtpPassword","[A-Za-z0-9_-]{24,128}");
        Path db = directory.resolve("sales-order");
        boolean exists = Files.exists(directory.resolve("sales-order.mv.db"));
        require(!recovery || exists);
        freshSchema = !exists;
        if (freshSchema) Files.createFile(directory.resolve("schema.claim"));
        else require(Files.isRegularFile(directory.resolve("schema.claim")));
        var ds = new DriverManagerDataSource();
        ds.setDriverClassName("org.h2.Driver");
        ds.setUrl("jdbc:h2:file:" + db + ";CIPHER=AES;TRACE_LEVEL_FILE=0;IFEXISTS=" + exists);
        ds.setUsername("sa"); ds.setPassword(pass + " " + pass);
        var pp = new PaymentProperties();
        pp.getToss().setClientKey(client); pp.getToss().setSecretKey(secret);
        var key = new PaymentProperties.EncryptionKey(); key.setId("journey"); key.setSecret(encryption);
        pp.getBilling().setActiveKeyId(key.getId()); pp.getBilling().setEncryptionKeys(List.of(key));
        provider = new BoundedProvider(pp,dry ? directory : null);
        var smtp = new JavaMailSenderImpl();
        smtp.setHost("127.0.0.1"); smtp.setPort(19125);
        smtp.setUsername("atstudio-app"); smtp.setPassword(smtpPass);
        var props = smtp.getJavaMailProperties();
        props.setProperty("mail.smtp.auth","true");
        for (String t : List.of("timeout","connectiontimeout","writetimeout")) props.setProperty("mail.smtp." + t,"20000");
        var environment = context.getEnvironment().getPropertySources();
        environment.remove("systemEnvironment"); environment.remove("systemProperties");
        environment.addFirst(new MapPropertySource("private-local", Map.of(
            "app.mail.billing.enabled","true","app.mail.billing.dispatch-enabled","true",
            "app.mail.from","noreply@atmusic.co.kr","app.mail.billing.contact-email",contact,
            "spring.mail.properties.mail.smtp.auth","true","app.mail.smtp-external-delivery","true")));
        context.registerBean(DbSchema.class, () -> new DbSchema(freshSchema));
        context.registerBean(DataSource.class, () -> ds); context.registerBean(PaymentProperties.class, () -> pp);
        context.registerBean(BoundedProvider.class, () -> provider); context.registerBean(JavaMailSenderImpl.class, () -> smtp);
        context.register(Config.class); context.refresh();
        if (freshSchema) {
            // SiteSetting declares a MySQL TEXT @Lob. H2 creates VARCHAR for TEXT, but Hibernate
            // expects a JDBC CLOB on reopen. Align only this column in the new isolated database.
            bean(JdbcTemplate.class).execute("alter table site_settings alter column setting_value clob");
        }
    }
    <T> T bean(Class<T> type) { return context.getBean(type); }
    static CustomUserDetails actor(User u) {
        return CustomUserDetails.builder().id(u.getId()).email(u.getEmail()).role(u.getRole()).isProfileComplete(true).build();
    }
    Map<String,String> open() throws Exception {
        var users = bean(UserRepository.class);
        if (freshSchema) {
            require(users.count()==0);
            member = users.saveAndFlush(User.builder().email(recipient).nickname("JourneyUser").isVerified(true).job(UserJob.ARTIST).build());
            operator = users.saveAndFlush(User.builder().email(ADMIN).nickname("JourneyAdmin").isVerified(true).role(UserRole.ADMIN).build());
            var plan = bean(SubscriptionRepository.class).saveAndFlush(Subscription.builder().name(PLAN)
                .userType(UserType.INDIVIDUAL).priceMonthly(AMOUNT).priceYearly(AMOUNT)
                .downloadPerDay(1).maxPlaylists(1).maxWhitelistChannels(1).build());
            var desc = bean(BillingAgreementApplicationService.class).prepareBillingAgreement(actor(member),
                new BillingAgreementPrepareRequest(plan.getId(),BillingCycle.MONTHLY,PaymentPurpose.SUBSCRIBE),UUID.randomUUID().toString());
            require(AMOUNT.compareTo(desc.amount())==0 && "KRW".equals(desc.currency()));
            preparedHere = true;
        } else {
            member = users.findByEmail(recipient).orElseThrow();
            operator = users.findByEmail(ADMIN).orElseThrow();
        }
        var selected = one(bean(PaymentOrderRepository.class).findAll());
        order = selected.getOrderId();
        customer = one(bean(BillingAgreementRepository.class).findAll()).getProviderCustomerKey();
        require(order.matches(ORDER_FORMAT) && customer.matches("ats_billing_[A-Za-z0-9_-]{32}"));
        require(selected.getUser().getId().equals(member.getId()) && selected.getAmount().compareTo(AMOUNT)==0);
        provider.order=order; provider.customer=customer;
        if (has("cleaned.ok")) { checkCleaned(); return receipt("CLEANED"); }
        if (has("refund.claim") || has("delete.claim")) return receipt("CLEANUP_PENDING");
        if (selected.getStatus()==PaymentOrderStatus.IN_PROGRESS && !has("confirm.claim") && !has("host-confirm.claim")) {
            preparedHere = !recovery;
            return Map.of("status","PREPARED","order",order,"customer",customer);
        }
        if ((recovery || dry) && has("confirm.claim") && selected.getStatus()!=PaymentOrderStatus.DONE)
            finalizeObservedApproval(selected);
        return grantedStatus();
    }
    static <T> T one(List<T> rows) { require(rows.size()==1); return rows.get(0); }
    PaymentOrder orderRow() { return bean(PaymentOrderRepository.class).findByOrderId(order).orElseThrow(); }
    boolean has(String marker) { return Files.exists(directory.resolve(marker)); }
    void claim(String marker) throws IOException { Files.createFile(directory.resolve(marker)); }
    ProviderPaymentLookupResult lookup(String status) throws Exception {
        var r = provider.findPaymentByOrderId(order);
        require(r.found() && order.equals(r.orderId()) && r.transactionId()!=null && !r.transactionId().isBlank()
                && "KRW".equals(r.currency()) && AMOUNT.compareTo(r.totalAmount())==0 && status.equals(r.status()));
        var body = JSON.readTree(r.providerPayload());
        require(order.equals(body.path("orderId").asText()) && status.equals(body.path("status").asText())
                && body.path("totalAmount").asLong(-1)==1000);
        return r;
    }
    void checkLookup(String status) throws Exception {
        var r = lookup(status);
        var payment = one(bean(SubscriptionPaymentRepository.class).findAll());
        require(payment.getPgTransactionId().equals(r.transactionId()));
    }
    void finalizeObservedApproval(PaymentOrder selected) throws Exception {
        var r=lookup("DONE");
        require(selected.getPurpose()==PaymentPurpose.SUBSCRIBE && "KRW".equals(selected.getCurrency()));
        var agreement=one(bean(BillingAgreementRepository.class).findAll());
        require(agreement.getId().equals(selected.getBillingAgreement().getId())
                && agreement.getUser().getId().equals(member.getId()) && agreement.getBillingKeyCiphertext()!=null);
        var tx=bean(PaymentCommandTransactionService.class);
        if(selected.getStatus()==PaymentOrderStatus.PROVIDER_SUCCEEDED) {
            require(r.transactionId().equals(selected.getPgTransactionId()));
        } else {
            require(selected.getStatus()==PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION
                    || selected.getStatus()==PaymentOrderStatus.PROCESSING);
            tx.recordProviderSuccessFromReconciliation(agreement.getId(),order,r.transactionId(),r.providerPayload(),
                    java.time.LocalDateTime.now().minusMinutes(15));
        }
        tx.finalizeInitialCharge(member.getId(),agreement.getId(),order);
    }
    BillingMailNotice paymentNotice() {
        var row = one(bean(BillingMailNoticeRepository.class).findAll().stream()
                .filter(x->x.getKind()==BillingMailEvent.Kind.PAYMENT_SUCCEEDED).toList());
        require(row.getOwner().getId().equals(member.getId()) && order.equals(row.getEventKey()));
        String fingerprint = new BillingMailEvent(member.getId(),BillingMailEvent.Kind.PAYMENT_SUCCEEDED,order,row.getDetails()).fingerprint();
        require(fingerprint.equals(row.getFingerprint()) && row.getDetails().contains(order) && row.getDetails().contains("1,000원"));
        return row;
    }
    void checkGranted() throws Exception {
        var o = orderRow();
        var grant = one(bean(UserSubscriptionRepository.class).findAll());
        var paid = one(bean(SubscriptionPaymentRepository.class).findAll());
        require(o.getStatus()==PaymentOrderStatus.DONE && paid.getPaymentStatus()==PaymentStatus.DONE
                && o.getId().equals(paid.getPaymentOrder().getId()) && paid.getAmount().compareTo(AMOUNT)==0
                && paid.getUser().getId().equals(member.getId()) && grant.getId().equals(paid.getUserSubscription().getId())
                && grant.getUser().getId().equals(member.getId()) && grant.getSubscription().getId().equals(o.getSubscription().getId())
                && grant.getStatus()==SubscriptionStatus.ACTIVE && grant.getExpiresAt().isAfter(grant.getStartedAt()));
        checkLookup("DONE");
    }
    Map<String,String> grantedStatus() throws Exception {
        checkGranted(); var row=paymentNotice();
        if(row.getStatus()==BillingMailNotice.Status.ACCEPTED) return receipt("DISPATCHED");
        if(row.getStatus()!=BillingMailNotice.Status.PENDING || has("dispatch.claim")) return receipt("CLEANUP_PENDING");
        return receipt("GRANTED");
    }
    Map<String,String> receipt(String status) {
        return Map.of("status",status,"order",order,"fingerprint",paymentNotice().getFingerprint());
    }
    Map<String,String> confirm(String auth) throws Exception {
        require(preparedHere && orderRow().getStatus()==PaymentOrderStatus.IN_PROGRESS);
        var previous=provider.findPaymentByOrderId(order);
        require(!previous.found() && "NOT_FOUND_PAYMENT".equals(previous.failureCode()));
        claim("confirm.claim");
        var result=bean(BillingAgreementApplicationService.class).confirmBillingAgreement(actor(member),
            new BillingAgreementConfirmRequest(order,auth,customer,AMOUNT));
        require(order.equals(result.orderId()) && result.orderStatus()==PaymentOrderStatus.DONE);
        return grantedStatus();
    }
    Map<String,String> dispatch() throws Exception {
        require(!has("refund.claim") && !has("delete.claim") && grantedStatus().get("status").equals("GRANTED"));
        require(bean(BillingMailNoticeRepository.class).count()==1);
        claim("dispatch.claim"); bean(BillingMailDispatcher.class).dispatch();
        require(paymentNotice().getStatus()==BillingMailNotice.Status.ACCEPTED);
        return receipt("DISPATCHED");
    }
    void checkCleaned() throws Exception {
        var refund=one(bean(PaymentRefundRepository.class).findAll());
        require(refund.getStatus()==PaymentRefundStatus.SUCCEEDED && refund.getAmount().compareTo(AMOUNT)==0
                && refund.getPaymentOrder().getId().equals(orderRow().getId()));
        var fullRefund=JSON.readTree(refund.getProviderPayload());
        require("CANCELED".equals(fullRefund.path("status").asText()) && order.equals(fullRefund.path("orderId").asText())
                && orderRow().getPgTransactionId().equals(fullRefund.path("paymentKey").asText())
                && fullRefund.path("totalAmount").asLong(-1)==1000 && fullRefund.path("balanceAmount").asLong(-1)==0);
        checkLookup("CANCELED");
        var agreement=one(bean(BillingAgreementRepository.class).findAll());
        require(agreement.getStatus()==BillingAgreementStatus.CANCELLED && agreement.getBillingKeyCiphertext()==null
                && agreement.getBillingKeyCleanupStatus()==BillingKeyCleanupStatus.NONE);
    }
    Map<String,String> cleanup() throws Exception {
        var refunds=bean(PaymentRefundRepository.class);
        if(!has("refund.claim")) {
            checkGranted(); paymentNotice(); require(refunds.count()==0);
            var payment=one(bean(SubscriptionPaymentRepository.class).findAll());
            claim("refund.claim");
            var service=bean(AdminPaymentRefundService.class);
            var admin=actor(operator);
            var ref=service.createRefund(admin,new AdminPaymentRefundCreateRequest(payment.getId(),AMOUNT,
                    PaymentRefundReasonCode.ADMIN_ADJUSTMENT,"TEST full reversal")).getData();
            service.approveRefund(ref.id(),admin,new AdminPaymentRefundApproveRequest("TEST full reversal"));
            require(service.executeRefund(ref.id(),admin,new AdminPaymentRefundExecuteRequest("TEST full reversal"))
                .getData().status()==PaymentRefundStatus.SUCCEEDED);
        }
        var refund=one(refunds.findAll());
        require(refund.getStatus()==PaymentRefundStatus.SUCCEEDED && refund.getAmount().compareTo(AMOUNT)==0
                && refund.getPaymentOrder().getId().equals(orderRow().getId()));
        checkLookup("CANCELED");
        if(!has("delete.claim")) {
            claim("delete.claim");
            bean(BillingAgreementApplicationService.class).cancelMyBillingAgreement(actor(member));
        }
        checkCleaned();
        if(!has("cleaned.ok")) claim("cleaned.ok");
        return receipt("CLEANED");
    }
    public static void main(String[] args) {
        PrintStream output=System.out;
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        System.setErr(new PrintStream(OutputStream.nullOutputStream()));
        String step="OPEN";
        try(var reader=new BufferedReader(new InputStreamReader(System.in,StandardCharsets.UTF_8))) {
            var journey=new SalesOrderJourney(JSON.readTree(reader.readLine()));
            try(var app=journey.context) {
                output.println(JSON.writeValueAsString(journey.open())); output.flush();
                for(String line; (line=reader.readLine())!=null;) {
                    JsonNode command=JSON.readTree(line);
                    step=field(command,"op","confirm|dispatch|cleanup|close").toUpperCase(Locale.ROOT);
                    if(step.equals("CLOSE")) return;
                    Map<String,String> result;
                    try { result=switch(step) {
                        case "CONFIRM" -> journey.confirm(field(command,"auth","[A-Za-z0-9_=~.\\-]{1,300}"));
                        case "DISPATCH" -> journey.dispatch();
                        case "CLEANUP" -> journey.cleanup();
                        default -> throw new IllegalStateException();
                    }; } catch (Exception e) {
                        // A failed mail attempt must not prevent financial cleanup. Never re-dispatch this claim.
                        if(!step.equals("DISPATCH")) throw e;
                        result=journey.receipt("CLEANUP_PENDING");
                    }
                    output.println(JSON.writeValueAsString(result)); output.flush();
                }
            }
        } catch(Exception e) {
            output.println("{\"status\":\"HOLD\",\"stage\":\""+step+"\"}"); output.flush();
        }
    }

    static class BoundedProvider extends TossBillingProvider {
        final Path syntheticState;
        String order, customer;
        BoundedProvider(PaymentProperties p, Path syntheticState) { super(p); this.syntheticState=syntheticState; }
        void syntheticEffect(String name) {
            try {
                Files.writeString(syntheticState.resolve(name),order,StandardOpenOption.CREATE_NEW);
            } catch(IOException e) { throw new UncheckedIOException(e); }
        }
        boolean hasSyntheticEffect(String name) {
            var file=syntheticState.resolve(name);
            if (!Files.exists(file)) return false;
            try {
                require(order.equals(Files.readString(file)));
                return true;
            } catch(IOException e) { throw new UncheckedIOException(e); }
        }
        @Override public BillingAgreementConfirmResult confirmAgreement(BillingAgreementConfirmCommand cmd) {
            require(customer.equals(cmd.providerCustomerKey()));
            if(syntheticState==null) return super.confirmAgreement(cmd);
            syntheticEffect("dry-issued");
            return BillingAgreementConfirmResult.success("synthetic-key","CARD","1234","{}");
        }
        @Override public BillingChargeResult charge(BillingChargeCommand cmd) {
            require(order.equals(cmd.orderId()) && customer.equals(cmd.providerCustomerKey()) && AMOUNT.compareTo(cmd.amount())==0);
            if(syntheticState!=null) {
                require(hasSyntheticEffect("dry-issued"));
                syntheticEffect("dry-charged");
                return BillingChargeResult.success("synthetic-pay","CARD","1234","{}");
            }
            // Optional buyer contact metadata is unnecessary for this isolated TEST charge.
            return super.charge(new BillingChargeCommand(cmd.billingKey(),customer,order,cmd.orderName(),AMOUNT,null,null,cmd.idempotencyKey()));
        }
        @Override public PaymentRefundProviderResult cancelPayment(PaymentRefundProviderCommand cmd) {
            require(order.equals(cmd.orderId()) && AMOUNT.compareTo(cmd.amount())==0);
            if(syntheticState!=null) {
                require(hasSyntheticEffect("dry-charged"));
                syntheticEffect("dry-refunded");
                String payload=JSON.createObjectNode().put("orderId",order).put("status","CANCELED")
                        .put("paymentKey",cmd.providerPaymentKey()).put("totalAmount",1000).put("balanceAmount",0).toString();
                return PaymentRefundProviderResult.success("dry-refund",payload);
            }
            return super.cancelPayment(cmd);
        }
        @Override public ProviderPaymentLookupResult findPaymentByOrderId(String id) {
            require(order.equals(id));
            if(syntheticState==null) return super.findPaymentByOrderId(id);
            if(!hasSyntheticEffect("dry-charged")) return ProviderPaymentLookupResult.notFound(PaymentProviderType.TOSS,id,"NOT_FOUND_PAYMENT","");
            String dryStatus=hasSyntheticEffect("dry-refunded") ? "CANCELED" : "DONE";
            String payload=JSON.createObjectNode().put("orderId",id).put("status",dryStatus)
                    .put("totalAmount",1000).put("currency","KRW").toString();
            return ProviderPaymentLookupResult.found(PaymentProviderType.TOSS,id,"synthetic-pay",dryStatus,AMOUNT,"KRW",payload);
        }
        @Override public BillingAgreementCancelResult cancelAgreement(BillingAgreementCancelCommand cmd) {
            if(syntheticState==null) return super.cancelAgreement(cmd);
            require(hasSyntheticEffect("dry-issued"));
            syntheticEffect("dry-deleted");
            return BillingAgreementCancelResult.success("{}");
        }
    }
}
