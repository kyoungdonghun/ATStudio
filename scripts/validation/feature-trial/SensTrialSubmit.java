import java.io.DataInputStream;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;
import java.util.regex.Pattern;

/** WI-20261201-ATS-002. One application submission, with no web or database listener. */
public final class SensTrialSubmit {
    static String routingPin(String name) {
        var directory = System.getProperty("os.name").startsWith("Windows")
                ? java.nio.file.Path.of(System.getenv("LOCALAPPDATA"), "ATStudio", "Private", "routing-pins")
                : java.nio.file.Path.of("/etc/atstudio/routing-pins");
        try {
            return java.nio.file.Files.readString(directory.resolve(name + ".sha256"), StandardCharsets.US_ASCII).strip();
        } catch (java.io.IOException missing) {
            return ""; // An absent approval cannot match a digest.
        }
    }
    private static final String ORIGIN = "http://127.0.0.1:19413/";
    private static final Pattern UUID = Pattern.compile("[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}");
    private static final Pattern NICK = Pattern.compile("<strong>Mail[a-f0-9]{8}</strong>");
    private static final String VERIFY_TEMPLATE = "1e816409b06f7c9dd486640a04db2e330cffe7e524f96b5a6bad67a15ec5989d";
    private static final String RESET_TEMPLATE = "4e7c1310b432f02b32325ab199bff3b8c6694f35c5bf075ccb89e7055449490e";

    static String field(DataInputStream input) throws Exception {
        return field(input, 8192);
    }

    static String field(DataInputStream input, int maximumBytes) throws Exception {
        int size = input.readInt();
        if (size < 1 || size > maximumBytes) throw new IllegalArgumentException();
        byte[] bytes = input.readNBytes(size);
        if (bytes.length != size) throw new IllegalArgumentException();
        return new String(bytes, StandardCharsets.UTF_8);
    }

    public static void main(String[] args) {
        System.exit(run(args, ORIGIN, null));
    }

    static int run(String[] args, String origin, String recipientHash) {
        return run(args, origin, recipientHash, NICK);
    }

    static int run(String[] args, String origin, String recipientHash, Pattern nickname) {
        int outcome = 1;
        try (var in = new DataInputStream(System.in)) {
            if (args.length != 2 || !args[1].matches("[123]")) throw new IllegalArgumentException();
            boolean live = args[0].equals("operator");
            if (!live && !args[0].equals("dry")) throw new IllegalArgumentException();
            String to = field(in), subject = field(in), html = field(in), link = field(in);
            String access = field(in), secret = field(in), service = field(in);
            if (in.read() != -1 || !to.matches("[^\\s,@;<>]+@[^\\s,@;<>]+\\.[^\\s,@;<>]+")) throw new IllegalArgumentException();
            if (live && recipientHash != null && !HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(to.getBytes(StandardCharsets.UTF_8))).equals(recipientHash)) throw new IllegalArgumentException();
            boolean reset = args[1].equals("3");
            String prefix = origin + (reset ? "password-reset" : "email-verify") + "?token=";
            if (!link.startsWith(prefix) || !UUID.matcher(link.substring(prefix.length())).matches()
                    || !subject.equals(reset ? "[AT.M] 비밀번호 재설정 안내" : "[AT.M] 이메일 인증을 완료해주세요")) {
                throw new IllegalArgumentException();
            }
            var displayName = nickname.matcher(html);
            if (!displayName.find()) throw new IllegalArgumentException();
            String normalizedName = html.substring(0, displayName.start()) + "<strong>NICK</strong>"
                    + html.substring(displayName.end());
            if (displayName.find() || !normalizedName.contains(link) || normalizedName.contains("LINK")) {
                throw new IllegalArgumentException();
            }
            String normal = normalizedName.replace(link, "LINK").replace("\r\n", "\n").strip();
            String digest = HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(normal.getBytes(StandardCharsets.UTF_8)));
            if (!digest.equals(reset ? RESET_TEMPLATE : VERIFY_TEMPLATE)) throw new IllegalArgumentException();
            submit(live, to, subject, html, access, secret, service);
            outcome = 0;
        } catch (Exception ignored) {
            // Errors may include mail contents or recipients. A live claim is never replayed.
        }
        return outcome;
    }

    static void submit(boolean live, String to, String subject, String html, String access, String secret,
                       String service) throws Exception {
        submit(live, to, subject, html, access, secret, service, false);
    }

    static void submit(boolean live, String to, String subject, String html, String access, String secret,
                       String service, boolean advertising) throws Exception {
        if (live && !HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                .digest(service.getBytes(StandardCharsets.UTF_8))).equals(routingPin("service"))) throw new IllegalArgumentException();
        var transport = Class.forName("com.atstudio.atstudio.service.mail.NcpMailTransport");
        var configured = transport.getConstructor(String.class,String.class,String.class,String.class)
                .newInstance("ncp", service, access, secret);
        if (live && advertising) {
            transport.getMethod("submit", String.class,String.class,String.class,String.class,boolean.class)
                    .invoke(configured, "noreply@atmusic.co.kr", to, subject, html, true);
        } else if (live) {
            transport.getMethod("submit", String.class,String.class,String.class,String.class)
                    .invoke(configured, "noreply@atmusic.co.kr", to, subject, html);
        }
    }
}
