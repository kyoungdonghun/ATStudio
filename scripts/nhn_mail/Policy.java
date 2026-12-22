import com.fasterxml.jackson.databind.node.ObjectNode;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.ResolverStyle;
import java.util.HexFormat;
import java.util.Set;
import java.util.regex.Pattern;

record Policy(String route, int kind, String appKey, String secretKey, String senderAddress,
              String senderName, String recipient, String adminRecipient, String title,
              String body, String linkPrefix) {
    private static final Set<String> BASE = Set.of("v", "action", "route", "kind", "attemptId",
            "senderGroupingKey", "appKey", "secretKey", "senderAddress", "senderName", "recipient");
    private static final Set<String> QUERY = Set.of("startRequestDate", "endRequestDate", "requestId", "mailSeq");
    private static final DateTimeFormatter TIME = DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss")
            .withResolverStyle(ResolverStyle.STRICT);
    private static final String DOMAIN = "https://atmusic.co.kr/";
    private static final String LOOPBACK = "http://127.0.0.1:19413/";
    private static final String[] NOTICES = {
            "결제가 완료되었습니다", "구독 변경이 확정되었습니다", "구독 결제 3일 전 안내", "구독 갱신 결제 실패 안내",
            "구독 자동 갱신이 중단되었습니다", "구독 해지 신청이 접수되었습니다", "환불이 완료되었습니다", "관리자 결제 점검 요청",
            "구독 요금 변경 동의 요청", "문의 접수 안내", "문의 처리 안내", "관리자 문의 접수 안내",
            "백업 점검 요청", "이용약관 변경 안내", "개인정보처리방침 변경 안내"
    };

    @Override public String toString() { return "Policy[redacted]"; }

    private static void require(boolean valid) {
        if (!valid) throw new IllegalArgumentException();
    }

    private static boolean pinned(String name, byte[] bytes) throws Exception {
        String hash = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        return hash.equals(System.getenv(name));
    }

    static Policy fromLauncher(ObjectNode f, byte[] raw) throws Exception {
        require(pinned("NHN_FRAME_SHA256", raw));
        String route = f.path("route").asText();
        String binding = String.join("\n", "v1", route, f.path("appKey").asText(), f.path("secretKey").asText());
        require(pinned("NHN_ROUTE_SHA256", binding.getBytes(StandardCharsets.UTF_8)));
        String recipient = f.path("recipient").asText();
        byte[] target = recipient.getBytes(StandardCharsets.UTF_8);
        if (route.equals("TRIAL")) require(pinned("NHN_TRIAL_SHA256", target));
        return new Policy(route, f.path("kind").asInt(), f.path("appKey").asText(), f.path("secretKey").asText(),
                "noreply@atmusic.co.kr", "AT.M", recipient, pinned("NHN_ADMIN_SHA256", target) ? recipient : "",
                f.path("title").asText(), f.path("body").asText(), route.equals("TRIAL") ? LOOPBACK : DOMAIN);
    }

    void validate(ObjectNode f) throws Exception {
        boolean lookup = f.path("action").asText().equals("LOOKUP");
        require(lookup || f.path("action").asText().equals("SUBMIT"));
        require(f.has("v") && f.path("v").isInt() && f.get("v").intValue() == 1);
        require(f.path("kind").isInt() && kind == f.get("kind").intValue());
        f.properties().forEach(entry -> {
            String key = entry.getKey();
            require(BASE.contains(key) || (lookup ? QUERY.contains(key) : Set.of("title", "body").contains(key)));
            if (!Set.of("v", "kind", "mailSeq").contains(key)) {
                String s = entry.getValue().textValue();
                require(s != null && !s.isBlank() && StandardCharsets.UTF_8.newEncoder().canEncode(s));
            }
        });
        require(BASE.stream().allMatch(f::has));
        require(route.equals(f.get("route").textValue()) && switch (route) {
            case "B2" -> kind == 1 || kind == 3 || kind >= 10 && kind <= 24;
            case "TRIAL" -> kind == 1 || kind == 10;
            case "OPERATOR" -> kind == 22 || kind == 26;
            case "PC" -> kind == 22;
            default -> false;
        });
        require(appKey.equals(f.get("appKey").textValue()) && appKey.matches("[A-Za-z0-9_-]{8,128}"));
        require(secretKey.equals(f.get("secretKey").textValue()) && secretKey.matches("[!-~]{16,256}"));
        require(f.get("senderGroupingKey").asText().matches("[A-Za-z0-9]{32}"));
        String attempt = f.get("attemptId").asText();
        String grouping = f.get("senderGroupingKey").asText();
        require(!attempt.equals(grouping) && !attempt.contains(appKey) && !attempt.contains(secretKey)
                && !grouping.contains(appKey) && !grouping.contains(secretKey));
        require(senderAddress.equals(f.get("senderAddress").textValue()) && address(senderAddress));
        require(senderName.equals(f.get("senderName").textValue()) && senderName.matches("[\\p{L}0-9 ._-]{1,64}"));
        require(recipient.equals(f.get("recipient").textValue()) && address(recipient) && recipient.length() <= 100);
        boolean admin = Set.of(17, 21, 22, 26).contains(kind);
        if (admin) require(recipient.equals(adminRecipient));
        if (route.equals("TRIAL") || (admin && route.equals("B2")))
            require(recipient.matches("[a-z0-9._%+-]{1,64}@gmail\\.com"));
        if (route.equals("OPERATOR")) require(recipient.endsWith("@gmail.com"));
        if (lookup) {
            LocalDateTime start = LocalDateTime.parse(f.path("startRequestDate").asText(), TIME);
            LocalDateTime end = LocalDateTime.parse(f.path("endRequestDate").asText(), TIME);
            require(!end.isBefore(start) && !end.isAfter(start.plusDays(1)));
            if (f.has("requestId")) {
                String id = f.get("requestId").asText();
                require(id.matches("[A-Za-z0-9_-]{1,128}") && !id.contains(appKey) && !id.contains(secretKey));
            }
            if (f.has("mailSeq")) {
                var seq = f.get("mailSeq");
                require(seq.isIntegralNumber() && seq.canConvertToLong() && seq.longValue() >= 0);
            }
        } else {
            require(title.equals(f.path("title").textValue()) && body.equals(f.path("body").textValue()));
            require(body.getBytes(StandardCharsets.UTF_8).length <= 32768);
            validateContent();
        }
    }

    private static boolean address(String s) {
        return s.length() <= 254 && !s.startsWith(".") && !s.contains("..") && !s.contains(".@")
                && s.matches("[a-zA-Z0-9._%+-]{1,64}@(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\\.)+[a-z]{2,63}");
    }

    // Match SalesMailSubmit and SensTrialSubmit without loading the application JAR.
    private static final Pattern NICKNAME = Pattern.compile(
            "<strong>(?:[^<>&\"'\\p{Cntrl}]|&(?:lt|gt|amp|quot|#39);){1,100}</strong>");
    private static final String ESCAPED = "(?:[^<>&\\\"'\\p{Cntrl}]|<br>|&(?:lt|gt|amp|quot|#39);){1,3200}+";
    private static final String CONTACT = "[A-Za-z0-9._%+-]{1,64}@gmail\\.com</p></div>";
    private static final Pattern POLICY = Pattern.compile(ESCAPED + "</p><p><a href=\"https://atmusic\\.co\\.kr/notices/[1-9][0-9]{0,18}\">변경 공지 보기</a></p><p>문의: " + CONTACT);
    private static final Pattern INQUIRY = Pattern.compile("관리자 문의 관리에서 접수번호 [1-9][0-9]{0,18}번을 확인해 주세요\\.</p></div>");
    private static final String BACKUP_CODE = "(?:CAPTURE_FAILED|CAPTURE_INCOMPLETE|MAINTENANCE_REQUIRES_OPERATOR|CAPTURE_26H_STALE|CAPTURE_MISSED|SCHEDULE_NOT_CONFIGURED|INDEPENDENT_COPY_8D_STALE|DISPATCH_REQUIRES_OPERATOR)";
    private static final Pattern BACKUP = Pattern.compile("(?:시험 알림<br>)?백업 점검 항목<br>" + BACKUP_CODE + "(?:<br>" + BACKUP_CODE + "){0,7}</p></div>");
    private static final Pattern CONTENT = Pattern.compile(
            "(?:[^<>&\"'\\p{Cntrl}]|<br>|&(?:lt|gt|amp|quot|#39);){1,1500}+"
            + "</p><p>결제 문의 및 권리행사 접수처: [A-Za-z0-9._%+-]{1,64}@gmail\\.com</p></div>");
    private static final Pattern INCIDENT = Pattern.compile("관리자 결제 점검 화면에서 이슈 [1-9][0-9]{0,18}번을 확인해 주세요\\.</p></div>");

    private void validateContent() throws Exception {
        String heading = switch (kind) {
            case 1 -> "이메일 인증을 완료해주세요";
            case 3 -> "비밀번호 재설정 안내";
            case 26 -> "관리자 알림 수신 시험";
            default -> NOTICES[kind - 10];
        };
        require(title.equals("[AT.M] " + heading));
        if (kind == 1 || kind == 3) {
            require(linkPrefix.equals(route.equals("TRIAL") ? LOOPBACK : DOMAIN));
            String suffix = (kind == 1 ? "email-verify" : "password-reset")
                    + "\\?token=[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}";
            var anchor = Pattern.compile("<a href=\"(" + Pattern.quote(linkPrefix) + suffix + ")\"").matcher(body);
            require(anchor.find());
            String link = anchor.group(1);
            var nick = NICKNAME.matcher(body);
            require(nick.find());
            if (route.equals("TRIAL")) require(nick.group().equals("<strong>Maildeadbeef</strong>"));
            String normalized = nick.replaceFirst("<strong>NICK</strong>");
            require(!normalized.contains("LINK"));
            normalized = normalized.replace(link, "LINK").replace("\r\n", "\n").strip();
            String expected = kind == 1 ? "1e816409b06f7c9dd486640a04db2e330cffe7e524f96b5a6bad67a15ec5989d"
                    : "4e7c1310b432f02b32325ab199bff3b8c6694f35c5bf075ccb89e7055449490e";
            require(expected.equals(HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(normalized.getBytes(StandardCharsets.UTF_8)))));
            return;
        }
        String prefix = "<div><h2>" + heading + "</h2><p>";
        require(body.startsWith(prefix));
        String tail = body.substring(prefix.length());
        if (kind == 26) {
            require(tail.equals("운영 메일 발송 경로에서 보낸 시험 알림입니다. 별도 조치는 필요하지 않습니다.</p></div>"));
        } else if (route.equals("TRIAL")) {
            require(tail.matches("\\[TEST\\] 시험 결제이며 실제 청구나 자동 갱신은 발생하지 않습니다\\."
                    + "<br>개인 STANDARD 월간 9,900원<br>주문번호 ATS-BILL-[0-9]{8}-[A-F0-9]{8}</p>"
                    + "<p>결제 문의 및 권리행사 접수처: " + Pattern.quote(recipient) + "</p></div>"));
        } else {
            Pattern pattern = switch (kind) {
                case 17 -> INCIDENT;
                case 21 -> INQUIRY;
                case 22 -> BACKUP;
                case 23, 24 -> POLICY;
                default -> CONTENT;
            };
            require(pattern.matcher(tail).matches());
        }
    }
}
