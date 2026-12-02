import java.io.DataInputStream;
import java.util.Map;
import java.util.regex.Pattern;

/** Non-listening native sender for explicitly activated sales mail policy. */
public final class SalesMailSubmit {
    // EmailService escapes the five HTML metacharacters. Do not accept markup,
    // unescaped metacharacters or arbitrary HTML entities in this one variable.
    private static final Pattern NICKNAME = Pattern.compile(
            "<strong>(?:[^<>&\"'\\p{Cntrl}]|&(?:lt|gt|amp|quot|#39);){1,100}</strong>");
    private static final Map<String, String> BILLING = Map.ofEntries(
            Map.entry("10", "결제가 완료되었습니다"), Map.entry("11", "구독 변경이 확정되었습니다"),
            Map.entry("12", "구독 결제 3일 전 안내"), Map.entry("13", "구독 갱신 결제 실패 안내"),
            Map.entry("14", "구독 자동 갱신이 중단되었습니다"), Map.entry("15", "구독 해지 신청이 접수되었습니다"),
            Map.entry("16", "환불이 완료되었습니다"), Map.entry("17", "관리자 결제 점검 요청"),
            Map.entry("18", "구독 요금 변경 동의 요청"), Map.entry("19", "문의 접수 안내"),
            Map.entry("20", "문의 처리 안내"), Map.entry("21", "관리자 문의 접수 안내"),
            Map.entry("22", "백업 점검 요청"), Map.entry("23", "이용약관 변경 안내"),
            Map.entry("24", "개인정보처리방침 변경 안내"), Map.entry("25", "이벤트 안내"));
    private static final String ESCAPED = "(?:[^<>&\\\"'\\p{Cntrl}]|<br>|&(?:lt|gt|amp|quot|#39);){1,3200}+";
    private static final String CONTACT = "[A-Za-z0-9._%+-]{1,64}@gmail\\.com</p></div>";
    private static final Pattern POLICY = Pattern.compile(ESCAPED + "</p><p><a href=\"https://atmusic\\.co\\.kr/notices/[1-9][0-9]{0,18}\">변경 공지 보기</a></p><p>문의: " + CONTACT);
    private static final Pattern MARKETING = Pattern.compile(ESCAPED + "</p><p><a href=\"https://atmusic\\.co\\.kr/marketing/unsubscribe#token=[A-Za-z0-9_-]{43}\">무료 수신거부</a></p><p>발신자: AT.M · 문의: " + CONTACT);
    private static final Pattern INQUIRY = Pattern.compile("관리자 문의 관리에서 접수번호 [1-9][0-9]{0,18}번을 확인해 주세요\\.</p></div>");
    private static final String BACKUP_CODE = "(?:CAPTURE_FAILED|CAPTURE_INCOMPLETE|MAINTENANCE_REQUIRES_OPERATOR|CAPTURE_26H_STALE|CAPTURE_MISSED|SCHEDULE_NOT_CONFIGURED|INDEPENDENT_COPY_8D_STALE|DISPATCH_REQUIRES_OPERATOR)";
    private static final Pattern BACKUP = Pattern.compile("(?:시험 알림<br>)?백업 점검 항목<br>" + BACKUP_CODE + "(?:<br>" + BACKUP_CODE + "){0,7}</p></div>");
    private static final Pattern CONTENT = Pattern.compile(
            "(?:[^<>&\"'\\p{Cntrl}]|<br>|&(?:lt|gt|amp|quot|#39);){1,1500}+"
            + "</p><p>결제 문의 및 권리행사 접수처: [A-Za-z0-9._%+-]{1,64}@gmail\\.com</p></div>");
    private static final Pattern INCIDENT = Pattern.compile("관리자 결제 점검 화면에서 이슈 [1-9][0-9]{0,18}번을 확인해 주세요\\.</p></div>");

    public static void main(String[] args) {
        if (args.length == 2 && BILLING.containsKey(args[1])) {
            System.exit(billing(args[0], args[1]));
        }
        System.exit(SensTrialSubmit.run(args, "https://atmusic.co.kr/", null, NICKNAME));
    }

    private static int billing(String mode, String stage) {
        String title = BILLING.get(stage);
        try (var in = new DataInputStream(System.in)) {
            boolean live = mode.equals("operator");
            if (!live && !mode.equals("dry")) return 1;
            String to = SensTrialSubmit.field(in), subject = SensTrialSubmit.field(in);
            String html = SensTrialSubmit.field(in, 24000);
            String key = SensTrialSubmit.field(in), access = SensTrialSubmit.field(in), secret = SensTrialSubmit.field(in);
            String service = SensTrialSubmit.field(in);
            String prefix = "<div><h2>" + title + "</h2><p>";
            if (in.read() != -1 || !to.matches("[^\\s,@;<>\\p{Cntrl}]+@[^\\s,@;<>\\p{Cntrl}]+\\.[^\\s,@;<>\\p{Cntrl}]+")
                    || !key.matches("[0-9a-f]{64}") || !subject.equals((stage.equals("25") ? "(광고) [AT.M] " : "[AT.M] ") + title)
                    || !html.startsWith(prefix)) return 1;
            Pattern content = switch (stage) {
                case "17" -> INCIDENT;
                case "21" -> INQUIRY;
                case "22" -> BACKUP;
                case "23", "24" -> POLICY;
                case "25" -> MARKETING;
                default -> CONTENT;
            };
            if (!content.matcher(html.substring(prefix.length())).matches()) return 1;
            SensTrialSubmit.submit(live, to, subject, html, access, secret, service, stage.equals("25"));
            return 0;
        } catch (Exception ignored) {
            return 1;
        }
    }
}
