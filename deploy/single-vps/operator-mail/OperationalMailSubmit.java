import java.io.DataInputStream;

/** Only the operator connectivity test and the existing backup-health message are admitted. */
public final class OperationalMailSubmit {
    static final String SUBJECT = "[AT.M] 관리자 알림 수신 시험";
    static final String HTML = "<div><h2>관리자 알림 수신 시험</h2><p>운영 메일 발송 경로에서 보낸 시험 알림입니다. 별도 조치는 필요하지 않습니다.</p></div>";

    public static void main(String[] args) {
        if (args.length == 1 && args[0].equals("render")) {
            System.out.print(HTML);
            return;
        }
        if (args.length == 2 && args[1].equals("22")) {
            SalesMailSubmit.main(args);
            return;
        }
        if (args.length != 2 || !args[1].equals("26") || !(args[0].equals("dry") || args[0].equals("operator"))) {
            System.exit(1);
        }
        try (var in = new DataInputStream(System.in)) {
            String to = SensTrialSubmit.field(in), subject = SensTrialSubmit.field(in), html = SensTrialSubmit.field(in);
            String event = SensTrialSubmit.field(in), access = SensTrialSubmit.field(in), secret = SensTrialSubmit.field(in);
            String service = SensTrialSubmit.field(in);
            boolean allowed = in.read() == -1 && subject.equals(SUBJECT) && html.equals(HTML)
                    && to.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com") && event.matches("[0-9a-f]{64}");
            if (!allowed) System.exit(1);
            SensTrialSubmit.submit(args[0].equals("operator"), to, subject, html, access, secret, service);
        } catch (Exception ignored) {
            System.exit(1);
        }
    }
}
