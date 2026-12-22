import com.fasterxml.jackson.databind.*;
import com.fasterxml.jackson.databind.node.*;
import java.io.*;
import java.net.*;
import java.nio.ByteBuffer;
import java.nio.file.Path;
import java.util.*;
import java.util.concurrent.Flow;
import java.util.concurrent.TimeUnit;

import static java.nio.charset.StandardCharsets.UTF_8;

/** Synthetic fixtures only. No exchange delegates to the network. */
public final class OfflineTest {
    static final ObjectMapper JSON = new ObjectMapper()
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS)
            .enable(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY);
    static final String APP = "A".repeat(32), SECRET = "S".repeat(32), GROUP = "G".repeat(32);
    static final String ATTEMPT = "e462fa2a-862e-432c-9ad7-178707a06886", ID = "202612220000000000001";
    static final String FROM = "sender@example.invalid", TO = "member@example.invalid";
    static final String ADMIN = "offline_admin_fixture@gmail.com", TRIAL_TARGET = "offline_trial_fixture@gmail.com";
    static final String ORIGIN = "https://atmusic.co.kr/", TRIAL = "http://127.0.0.1:19413/";
    static final String TOKEN = "01234567-0123-4123-8123-012345678901";
    static final String START = "2026-12-22 12:00:00", END = "2026-12-22 12:10:00";
    static int cases;

    static void check(boolean ok, String reason) {
        if (!ok) throw new AssertionError("Case " + cases + " " + reason);
    }

    static ObjectNode frame(String route, int kind) {
        String url = (route.equals("TRIAL") ? TRIAL : ORIGIN)
                + (kind == 3 ? "password-reset" : "email-verify") + "?token=" + TOKEN;
        String title = switch (kind) {
            case 10 -> "[AT.M] 결제가 완료되었습니다";
            case 17 -> "[AT.M] 관리자 결제 점검 요청";
            case 21 -> "[AT.M] 관리자 문의 접수 안내";
            case 23 -> "[AT.M] 이용약관 변경 안내";
            case 3 -> "[AT.M] 비밀번호 재설정 안내";
            case 26 -> "[AT.M] 관리자 알림 수신 시험";
            case 22 -> "[AT.M] 백업 점검 요청";
            default -> "[AT.M] 이메일 인증을 완료해주세요";
        };
        String member = route.equals("TRIAL") ? TRIAL_TARGET : TO;
        String contact = route.equals("TRIAL") ? member : "offline_fixture_only@gmail.com";
        String body = switch (kind) {
            case 10 -> "<div><h2>결제가 완료되었습니다</h2><p>[TEST] 시험 결제이며 실제 청구나 자동 갱신은 발생하지 않습니다."
                    + "<br>개인 STANDARD 월간 9,900원<br>주문번호 ATS-BILL-20261220-192AC36F</p><p>결제 문의 및 권리행사 접수처: "
                    + contact + "</p></div>";
            case 17 -> "<div><h2>관리자 결제 점검 요청</h2><p>관리자 결제 점검 화면에서 이슈 1번을 확인해 주세요.</p></div>";
            case 21 -> "<div><h2>관리자 문의 접수 안내</h2><p>관리자 문의 관리에서 접수번호 1번을 확인해 주세요.</p></div>";
            case 23 -> "<div><h2>이용약관 변경 안내</h2><p>안내</p><p><a href=\"https://atmusic.co.kr/notices/1\">"
                    + "변경 공지 보기</a></p><p>문의: " + contact + "</p></div>";
            case 22 -> "<div><h2>백업 점검 요청</h2><p>시험 알림<br>백업 점검 항목<br>CAPTURE_MISSED</p></div>";
            case 26 -> "<div><h2>관리자 알림 수신 시험</h2><p>운영 메일 발송 경로에서 보낸 시험 알림입니다. 별도 조치는 필요하지 않습니다.</p></div>";
            case 3 -> """
                <div style="max-width:480px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
                  <h2 style="color:#333;">비밀번호 재설정</h2>
                  <p>안녕하세요, <strong>%s</strong>님!</p>
                  <p>아래 버튼을 클릭하여 비밀번호를 재설정해주세요.</p>
                  <a href="%s"
                     style="display:inline-block;padding:12px 24px;background:#6366f1;color:#fff;
                            border-radius:6px;text-decoration:none;font-weight:600;margin:16px 0;">
                    비밀번호 재설정
                  </a>
                  <p style="color:#888;font-size:13px;">이 링크는 1시간 후 만료됩니다.</p>
                  <p style="color:#888;font-size:13px;">본인이 요청하지 않은 경우 이 이메일을 무시해주세요.</p>
                </div>
                """.formatted("Maildeadbeef", url);
            default -> """
                <div style="max-width:480px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
                  <h2 style="color:#333;">이메일 인증</h2>
                  <p>안녕하세요, <strong>%s</strong>님!</p>
                  <p>아래 버튼을 클릭하여 이메일 인증을 완료해주세요.</p>
                  <a href="%s"
                     style="display:inline-block;padding:12px 24px;background:#6366f1;color:#fff;
                            border-radius:6px;text-decoration:none;font-weight:600;margin:16px 0;">
                    이메일 인증하기
                  </a>
                  <p style="color:#888;font-size:13px;">이 링크는 24시간 후 만료됩니다.</p>
                  <p style="color:#888;font-size:13px;">버튼이 작동하지 않으면 아래 URL을 브라우저에 복사해주세요:<br/>%s</p>
                </div>
                """.formatted("Maildeadbeef", url, url);
        };
        return JSON.createObjectNode().put("v", 1).put("action", "SUBMIT").put("route", route)
                .put("kind", kind).put("attemptId", ATTEMPT).put("senderGroupingKey", GROUP)
                .put("appKey", APP).put("secretKey", SECRET).put("senderAddress", FROM).put("senderName", "AT.M")
                .put("recipient", Set.of(17, 21, 22, 26).contains(kind) ? ADMIN : member).put("title", title).put("body", body);
    }

    static Policy pin(ObjectNode f) {
        String route = f.path("route").asText();
        return new Policy(route, f.path("kind").asInt(), APP, SECRET, FROM, "AT.M",
                f.path("recipient").asText(), ADMIN, f.path("title").asText(), f.path("body").asText(),
                route.equals("TRIAL") ? TRIAL : ORIGIN);
    }

    static ObjectNode header() {
        ObjectNode root = JSON.createObjectNode();
        root.putObject("header").put("isSuccessful", true).put("resultCode", 0)
                .put("resultMessage", "private-provider-message");
        return root;
    }

    static ObjectNode receipt(ObjectNode frame) {
        ObjectNode root = header();
        root.putObject("body").putObject("data").put("requestId", ID).putArray("results")
                .addObject().put("receiveMailAddr", frame.path("recipient").asText())
                .put("receiveType", "MRT0").put("resultCode", 0);
        return root;
    }

    static ObjectNode result(ObjectNode receipt) {
        return (ObjectNode) receipt.at("/body/data/results/0");
    }

    static ObjectNode page() {
        ObjectNode root = header();
        root.putObject("body").put("pageNum", 1).put("pageSize", 10).put("totalCount", 1)
                .putArray("data").addObject().put("requestId", ID).put("mailSeq", 0)
                .put("requestDate", "2026-12-22 12:05:00").put("senderAddress", FROM)
                .put("receiveMailAddr", TO).put("receiveType", "MRT0").put("senderGroupingKey", GROUP)
                .put("mailStatusCode", "SST2").put("isReceived", false);
        return root;
    }

    static void wire(ObjectNode f, String method, URI uri, String secret, byte[] bytes) throws Exception {
        String base = "https://email.api.nhncloudservice.com/email/v2.1/appKeys/" + APP + "/sender/";
        check(secret.equals(SECRET), "secret");
        if (f.path("action").asText().equals("LOOKUP")) {
            check(method.equals("GET") && (bytes == null || bytes.length == 0), "lookup");
            check(uri.toString().startsWith(base + "mails?"), "endpoint");
            String[] params = URLDecoder.decode(uri.getRawQuery(), UTF_8).split("&");
            Set<String> query = new HashSet<>(List.of("pageNum=1", "pageSize=10"));
            if (f.has("requestId")) query.add("requestId=" + ID);
            else query.addAll(List.of("senderGroupingKey=" + GROUP, "startSendDate=" + START, "endSendDate=" + END));
            check(query.size() == params.length && query.equals(Set.of(params)), "query");
            return;
        }
        boolean auth = f.path("kind").asInt() <= 3;
        check(method.equals("POST") && uri.toString().equals(base + (auth ? "auth-mail" : "mail")), "endpoint");
        ObjectNode expected = JSON.createObjectNode();
        for (String field : List.of("senderGroupingKey", "senderAddress", "senderName", "title", "body"))
            expected.set(field, f.get(field));
        ObjectNode target = auth ? expected.putObject("receiver") : expected.putArray("receiverList").addObject();
        if (!auth) target.put("receiveType", "MRT0");
        target.put("receiveMailAddr", f.path("recipient").asText());
        check(expected.equals(JSON.readTree(new String(bytes, UTF_8))), "wire payload");
    }

    static JsonNode run(byte[] input, ObjectNode pinned, int http, String response, String expected) throws Exception {
        cases++;
        int[] calls = {0};
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        Main.run(new ByteArrayInputStream(input), out, (method, uri, secret, bytes) -> {
            check(++calls[0] == 1, "retry");
            wire(pinned, method, uri, secret, bytes);
            if (response == null) throw new SocketTimeoutException(SECRET);
            return new NhnClient.Reply(http, response.getBytes(UTF_8));
        }, pin(pinned));
        String raw = out.toString(UTF_8);
        check(raw.length() <= 1024, "output bound");
        for (String forbidden : List.of(APP, SECRET, GROUP, FROM, TO, ADMIN, TRIAL_TARGET, TOKEN, "https:", "private-provider-message", "<"))
            check(!raw.contains(forbidden), "private output");
        JsonNode reply = JSON.readTree(raw);
        check(reply.path("status").asText().equals(expected), "expected " + expected);
        check(reply.path("v").asInt() == 1, "version");
        check(calls[0] == (expected.equals("REFUSED") ? 0 : 1), "call count");
        if (!expected.equals("REFUSED")) check(ATTEMPT.equals(reply.path("attemptId").textValue()), "attempt");
        Set<String> safe = Set.of("status","v","attemptId","requestId","resultCode","mailSeq","mailStatusCode","isReceived");
        reply.fieldNames().forEachRemaining(name -> check(safe.contains(name), "output field"));
        return reply;
    }

    static JsonNode expect(ObjectNode f, ObjectNode response, String status) throws Exception {
        return run(JSON.writeValueAsBytes(f), f, 200, response.toString(), status);
    }

    static void refuse(ObjectNode f) throws Exception {
        run(JSON.writeValueAsBytes(f), f, 200, null, "REFUSED");
    }

    static void submissions() throws Exception {
        ObjectNode f = frame("B2", 1);
        for (ObjectNode request : List.of(f, frame("B2", 3), frame("PC", 22), frame("OPERATOR", 22), frame("OPERATOR", 26), frame("TRIAL", 1),
                frame("TRIAL", 10), frame("B2", 10), frame("B2", 17), frame("B2", 21), frame("B2", 23))) {
            JsonNode reply = expect(request, receipt(request), "ACCEPTED");
            check(ID.equals(reply.path("requestId").textValue()) && reply.path("resultCode").isInt()
                    && reply.get("resultCode").intValue() == 0 && !reply.has("mailSeq"), "acceptance metadata");
        }
        ObjectNode good = receipt(f);
        ObjectNode reflected = receipt(f);
        ((ObjectNode) reflected.at("/body/data")).put("requestId", SECRET);
        expect(f, reflected, "UNKNOWN");
        result(good).put("mailSeq", 0);
        check(expect(f, good, "ACCEPTED").path("mailSeq").asInt(-1) == 0, "mailSeq zero");
        ObjectNode bad = receipt(f);
        for (int code : List.of(-1, 777, -2043)) {
            result(bad).put("resultCode", code);
            JsonNode pending = expect(f, bad, "UNKNOWN");
            check(ID.equals(pending.path("requestId").asText()) && !pending.has("resultCode"), "ambiguous code");
        }
        bad = header();
        ((ObjectNode) bad.get("header")).put("isSuccessful", false).put("resultCode", -1);
        expect(f, bad, "UNKNOWN");
        ((ObjectNode) bad.get("header")).put("resultCode", -2001);
        expect(f, bad, "REJECTED");
        ((ObjectNode) bad.get("header")).put("resultCode", -2002);
        expect(f, bad, "REJECTED");
        bad.set("body", good.get("body"));
        expect(f, bad, "UNKNOWN");
        for (String field : List.of("receiveMailAddr", "receiveType", "resultCode")) {
            bad = receipt(f);
            result(bad).put(field, "0");
            expect(f, bad, "UNKNOWN");
            result(bad).remove(field);
            expect(f, bad, "UNKNOWN");
        }
        bad = receipt(f);
        ((ArrayNode) bad.at("/body/data/results")).add(result(bad));
        expect(f, bad, "UNKNOWN");
        bad = receipt(f);
        ((ObjectNode) bad.at("/body/data")).remove("requestId");
        expect(f, bad, "UNKNOWN");
        bad = receipt(f);
        ((ObjectNode) bad.get("header")).put("resultCode", "0");
        expect(f, bad, "UNKNOWN");
        bad = receipt(f);
        ((ObjectNode) bad.at("/body/data")).remove("results");
        check(ID.equals(expect(f, bad, "UNKNOWN").path("requestId").asText()), "ambiguous id");
        byte[] input = JSON.writeValueAsBytes(f);
        for (int code : List.of(301, 403, 429, 503))
            run(input, f, code, good.toString(), "UNKNOWN");
        for (String data : Arrays.asList(null, "", "{", good + "{}", good + " ".repeat(1048576),
                good.toString().replaceFirst("\"header\":", "\"header\":null,\"header\":")))
            run(input, f, 200, data, "UNKNOWN");
    }

    static void lookups() throws Exception {
        ObjectNode f = frame("B2", 1).put("action", "LOOKUP").put("startRequestDate", START).put("endRequestDate", END);
        refuse(f);
        f.remove(List.of("title", "body"));
        for (String status : List.of("SST0", "SST1", "SST2", "SST3", "SST7")) {
            ObjectNode p = page();
            ((ObjectNode) p.at("/body/data/0")).put("mailStatusCode", status);
            JsonNode out = expect(f, p, "MATCHED");
            check(out.path("mailSeq").asInt(-1) == 0 && out.path("mailStatusCode").asText().equals(status)
                    && out.path("isReceived").isBoolean() && !out.path("isReceived").booleanValue(), "lookup metadata");
        }
        f.put("requestId", ID).put("mailSeq", 0);
        expect(f, page(), "MATCHED");
        for (long seq : List.of(2147483648L, Long.MAX_VALUE)) {
            ObjectNode one = page();
            ((ObjectNode) one.at("/body/data/0")).put("mailSeq", seq);
            ObjectNode submitted = frame("B2", 1);
            ObjectNode response = receipt(submitted);
            result(response).put("mailSeq", seq);
            check(expect(submitted, response, "ACCEPTED").path("mailSeq").longValue() == seq, "stored sequence");
            expect(f.deepCopy().put("mailSeq", seq), one, "MATCHED");
            expect(f, one, "UNKNOWN");
        }
        refuse(f.deepCopy().put("mailSeq", -1));
        refuse(f.deepCopy().put("mailSeq", java.math.BigInteger.ONE.shiftLeft(63)));
        ObjectNode missingKey = page();
        ((ObjectNode) missingKey.at("/body/data/0")).remove("senderGroupingKey");
        expect(f, missingKey, "UNKNOWN");
        ObjectNode optionalRead = page();
        ((ObjectNode) optionalRead.at("/body/data/0")).remove("isReceived");
        check(!expect(f, optionalRead, "MATCHED").has("isReceived"), "absent receipt flag");
        for (String field : List.of("requestId", "mailSeq", "requestDate", "senderAddress", "receiveMailAddr",
                "receiveType", "senderGroupingKey", "mailStatusCode", "isReceived")) {
            ObjectNode p = page();
            ((ObjectNode) p.at("/body/data/0")).put(field, "other");
            expect(f, p, "UNKNOWN");
        }
        ObjectNode p = page();
        ((ObjectNode) p.at("/body/data/0")).put("requestDate", "2026-12-22 12:11:00");
        expect(f, p, "UNKNOWN");
        p = page();
        ((ObjectNode) p.at("/body/data/0")).put("mailSeq", 1);
        expect(f, p, "UNKNOWN");
        for (int count : List.of(0,2,11)) {
            p = page();
            ((ObjectNode) p.get("body")).put("totalCount", count);
            ArrayNode rows = (ArrayNode) p.at("/body/data");
            if (count == 0) rows.removeAll();
            while (rows.size() < Math.min(10, count)) rows.add(rows.get(0));
            expect(f, p, "UNKNOWN");
        }
        p = page();
        ((ObjectNode) p.get("body")).put("pageNum", 2);
        expect(f, p, "UNKNOWN");
        refuse(f.put("endRequestDate", "2026-12-22 11:00:00"));
    }

    static void preflight() throws Exception {
        ObjectNode f = frame("B2", 1);
        for (String key : List.of("recipient", "senderAddress", "senderName", "appKey", "secretKey", "route",
                "body", "title", "url", "attemptId", "senderGroupingKey", "action", "kind", "v"))
            run(JSON.writeValueAsBytes(f.deepCopy().put(key, "other")), f, 200, null, "REFUSED");
        for (String route : List.of("B2","PC","OPERATOR","TRIAL")) refuse(frame(route,25));
        refuse(frame("B2",1).put("attemptId", SECRET));
        refuse(frame("B2",1).put("senderGroupingKey", APP));
        refuse(frame("B2",1).put("body", "x".repeat(32769)));
        String boundary = "a".repeat(64) + "@" + "b".repeat(27) + ".invalid";
        ObjectNode max = frame("B2", 1).put("recipient", boundary);
        expect(max, receipt(max), "ACCEPTED");
        refuse(frame("B2", 1).put("recipient", boundary.replace("@", "@b")));
        refuse(frame("B2",17).put("recipient", TRIAL_TARGET));
        refuse(frame("B2",21).put("recipient", TRIAL_TARGET));
        refuse(frame("B2",22).put("recipient", TRIAL_TARGET));
        refuse(frame("OPERATOR",26).put("recipient", TRIAL_TARGET));
        refuse(frame("TRIAL",1).put("recipient", TO));
        refuse(frame("PC",1));
        refuse(frame("OPERATOR",1));
        refuse(frame("TRIAL",3));
        refuse(frame("B2",1).put("body", f.get("body").textValue().replace("atmusic.co.kr", "example.invalid")));
        String text = f.toString();
        for (String invalid : List.of(text + "{}", text.substring(0, text.length()-1), "{\"v\":1," + text.substring(1),
                text + " ".repeat(65537 - text.getBytes(UTF_8).length)))
            run(invalid.getBytes(UTF_8), f, 200, null, "REFUSED");
        run(new byte[]{(byte) 0xff}, f, 200, null, "REFUSED");
        run((text + " ".repeat(65536 - text.getBytes(UTF_8).length)).getBytes(UTF_8), f, 200,
                receipt(f).toString(), "ACCEPTED");
    }

    static void noPins() throws Exception {
        ObjectNode f = frame("B2", 1);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        Main.run(new ByteArrayInputStream(JSON.writeValueAsBytes(f)), out, (method, uri, secret, body) -> {
            throw new AssertionError("untrusted input reached exchange");
        });
        check(JSON.readTree(out.toByteArray()).path("status").asText().equals("REFUSED"), "untrusted input");
    }

    static void lostOutput() throws Exception {
        ObjectNode f = frame("B2", 1);
        int[] sends = {0}, writes = {0};
        OutputStream broken = new OutputStream() {
            @Override public void write(int b) throws IOException {
                writes[0]++;
                throw new IOException("lost result");
            }
        };
        Main.run(new ByteArrayInputStream(JSON.writeValueAsBytes(f)), broken, (method, uri, secret, body) -> {
            sends[0]++;
            return new NhnClient.Reply(200, JSON.writeValueAsBytes(receipt(f)));
        }, pin(f));
        check(sends[0] == 1 && writes[0] == 1, "no retry after lost output");
    }

    static void bodyLimit() throws Exception {
        for (int extra : List.of(0, 1)) {
            var reader = new NhnClient.LimitedBody();
            var source = new Flow.Subscription() {
                boolean cancelled;
                public void request(long n) { check(n > 0, "response requested"); }
                public void cancel() { cancelled = true; }
            };
            reader.onSubscribe(source);
            reader.onNext(List.of(ByteBuffer.allocate(262140)));
            reader.onNext(List.of(ByteBuffer.allocate(3), ByteBuffer.allocate(1 + extra)));
            var future = reader.getBody().toCompletableFuture();
            if (extra == 0) {
                reader.onComplete();
                check(!source.cancelled && future.get(1, TimeUnit.SECONDS).length == 262144, "response at limit");
            } else {
                check(source.cancelled && future.isCompletedExceptionally(), "response over limit");
            }
        }
    }

    static void smoke(String classpath) throws Exception {
        // Missing required fields guarantee rejection before transport, even with a configured launcher.
        ProcessBuilder builder = new ProcessBuilder(Path.of(System.getProperty("java.home"), "bin", "java").toString(),
                "-cp", classpath, "Main");
        builder.environment().keySet().removeIf(name -> !name.equalsIgnoreCase("SystemRoot"));
        Process process = builder.start();
        try {
            try (OutputStream stdin = process.getOutputStream()) {
                stdin.write(("{\"attemptId\":\"" + ATTEMPT + "\",\"secretKey\":\"" + SECRET + "\"}").getBytes(UTF_8));
            }
            check(process.waitFor(10, TimeUnit.SECONDS) && process.exitValue() == 0, "process");
            check(process.getErrorStream().read() == -1, "stderr");
            String stdout = new String(process.getInputStream().readAllBytes(), UTF_8);
            check(!stdout.contains(SECRET) && JSON.readTree(stdout).path("status").asText().equals("REFUSED"), "process refusal");
        } finally {
            process.destroyForcibly();
        }
    }

    public static void main(String[] args) throws Exception {
        PrintStream stdout = System.out, stderr = System.err;
        ByteArrayOutputStream capture = new ByteArrayOutputStream();
        try (PrintStream sink = new PrintStream(capture, true, UTF_8)) {
            System.setOut(sink);
            System.setErr(sink);
            submissions();
            lookups();
            preflight();
            noPins();
            lostOutput();
            bodyLimit();
            smoke(args[0]);
            check(capture.size() == 0, "unexpected logging");
        } finally {
            System.setOut(stdout);
            System.setErr(stderr);
        }
        System.out.println("PASS " + cases + " offline frames + untrusted input + lost output + body limits + process refusal");
    }
}
