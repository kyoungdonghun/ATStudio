import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadConstraints;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.io.IOException;
import java.net.URI;
import java.net.URLEncoder;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.ByteBuffer;
import java.time.Duration;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.time.format.ResolverStyle;
import java.util.List;
import java.util.concurrent.CompletionStage;
import java.util.concurrent.Flow;

import static java.nio.charset.StandardCharsets.UTF_8;

final class NhnClient {
    private static final String BASE = "https://email.api.nhncloudservice.com/email/v2.1/appKeys/";
    private static final int LIMIT = 262144;
    private static final DateTimeFormatter DATE = DateTimeFormatter.ofPattern("uuuu-MM-dd HH:mm:ss")
            .withResolverStyle(ResolverStyle.STRICT);
    private static final ObjectMapper JSON = new ObjectMapper(JsonFactory.builder()
            .streamReadConstraints(StreamReadConstraints.builder().maxNestingDepth(16).maxNumberLength(32).build())
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build())
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

    record Reply(int status, byte[] body) {}

    interface Exchange {
        Reply send(String method, URI uri, String secret, byte[] body) throws Exception;
    }

    static HttpRequest request(String method, URI uri, String secret, byte[] body) throws IOException {
        // JDK 17은 기본 설정에서 연결 오류가 발생하면 연결을 다시 시도한다.
        if (!"true".equals(System.getProperty("jdk.httpclient.disableRetryConnect"))
                || !"1".equals(System.getProperty("jdk.httpclient.redirects.retrylimit"))
                || System.getProperty("jdk.httpclient.enableAllMethodRetry") != null
                || System.getProperty("jdk.httpclient.HttpClient.log") != null
                || System.getProperty("javax.net.debug") != null) {
            throw new IOException();
        }
        return HttpRequest.newBuilder(uri).timeout(Duration.ofSeconds(10))
                .header("X-Secret-Key", secret).header("Content-Type", "application/json;charset=UTF-8")
                .method(method, body.length == 0 ? HttpRequest.BodyPublishers.noBody()
                        : HttpRequest.BodyPublishers.ofByteArray(body)).build();
    }

    static Exchange https() {
        return (method, uri, secret, body) -> {
            HttpRequest request = request(method, uri, secret, body);
            HttpClient client = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)
                    .proxy(HttpClient.Builder.NO_PROXY).followRedirects(HttpClient.Redirect.NEVER)
                    .connectTimeout(Duration.ofSeconds(4)).build();
            var future = client.sendAsync(request, info -> new LimitedBody());
            try {
                var response = future.get(11, java.util.concurrent.TimeUnit.SECONDS);
                return new Reply(response.statusCode(), response.body());
            } finally {
                future.cancel(true);
            }
        };
    }

    // Check each chunk before accumulation, including responses without Content-Length.
    static final class LimitedBody implements HttpResponse.BodySubscriber<byte[]> {
        private final HttpResponse.BodySubscriber<byte[]> sink = HttpResponse.BodySubscribers.ofByteArray();
        private Flow.Subscription subscription;
        private int remaining = LIMIT;

        public CompletionStage<byte[]> getBody() { return sink.getBody(); }
        public void onComplete() { sink.onComplete(); }
        public void onError(Throwable error) { sink.onError(error); }
        public void onSubscribe(Flow.Subscription source) {
            subscription = source;
            sink.onSubscribe(source);
        }
        public void onNext(List<ByteBuffer> buffers) {
            for (ByteBuffer buffer : buffers) {
                if (buffer.remaining() > remaining) {
                    subscription.cancel();
                    sink.onError(new IOException());
                    return;
                }
                remaining -= buffer.remaining();
            }
            sink.onNext(buffers);
        }
    }

    static ObjectNode execute(ObjectNode frame, Exchange exchange) throws Exception {
        String path = BASE + frame.required("appKey").textValue() + "/sender/";
        String secret = frame.required("secretKey").textValue();
        boolean submit = "SUBMIT".equals(frame.required("action").textValue());
        Reply reply;
        if (submit) {
            int kind = frame.required("kind").intValue();
            boolean auth = kind == 1 || kind == 3;
            ObjectNode payload = JSON.createObjectNode();
            for (String field : List.of("senderAddress", "senderName", "title", "body", "senderGroupingKey")) {
                payload.set(field, frame.required(field));
            }
            ObjectNode receiver = auth ? payload.putObject("receiver") : payload.putArray("receiverList").addObject();
            receiver.set("receiveMailAddr", frame.required("recipient"));
            if (!auth) receiver.put("receiveType", "MRT0");
            reply = exchange.send("POST", URI.create(path + (auth ? "auth-mail" : "mail")),
                    secret, JSON.writeValueAsBytes(payload));
        } else {
            String query = frame.has("requestId") ? "requestId=" + frame.get("requestId").textValue()
                    : "senderGroupingKey=" + frame.required("senderGroupingKey").textValue()
                    + "&startSendDate=" + encodeDate(frame, "startRequestDate")
                    + "&endSendDate=" + encodeDate(frame, "endRequestDate");
            reply = exchange.send("GET", URI.create(path + "mails?" + query + "&pageNum=1&pageSize=10"),
                    secret, new byte[0]);
        }
        if (reply.status() < 200 || reply.status() >= 300 || reply.body().length > LIMIT) return unknown();
        JsonNode root = JSON.readTree(UTF_8.newDecoder().decode(ByteBuffer.wrap(reply.body())).toString());
        JsonNode header = root.path("header"), body = root.path("body");
        JsonNode success = header.path("isSuccessful"), code = header.path("resultCode");
        ObjectNode ambiguous = unknown();
        JsonNode id = body.path("data").path("requestId");
        if (submit && validId(frame, id)) ambiguous.set("requestId", id);
        if (!success.isBoolean() || !code.isInt()) return ambiguous;
        if (!success.booleanValue() || code.intValue() != 0) {
            if (submit && !success.booleanValue() && (code.intValue() == -2001 || code.intValue() == -2002)
                    && (body.isMissingNode() || body.isNull() || (body.isObject() && body.isEmpty()))) {
                return JSON.createObjectNode().put("status", "REJECTED");
            }
            return ambiguous;
        }
        return submit ? submission(frame, body.path("data"), ambiguous) : lookup(frame, body);
    }

    private static String encodeDate(ObjectNode frame, String field) {
        return URLEncoder.encode(frame.required(field).textValue(), UTF_8).replace("+", "%20");
    }

    private static ObjectNode unknown() {
        return JSON.createObjectNode().put("status", "UNKNOWN");
    }

    private static boolean validId(ObjectNode frame, JsonNode id) {
        return id.isTextual() && id.textValue().matches("[A-Za-z0-9_-]{1,128}")
                && !id.textValue().contains(frame.required("secretKey").textValue())
                && !id.textValue().contains(frame.required("appKey").textValue())
                && !id.textValue().contains(frame.required("senderGroupingKey").textValue())
                && !(id.textValue().length() >= 16 && frame.path("body").asText().contains(id.textValue()));
    }

    private static boolean matches(ObjectNode frame, JsonNode row, JsonNode id) {
        return validId(frame, id)
                && frame.required("recipient").equals(row.path("receiveMailAddr"))
                && "MRT0".equals(row.path("receiveType").textValue())
                && (!row.has("mailSeq") || (row.get("mailSeq").isIntegralNumber()
                && row.get("mailSeq").canConvertToLong() && row.get("mailSeq").longValue() >= 0));
    }

    private static ObjectNode submission(ObjectNode frame, JsonNode data, ObjectNode ambiguous) {
        JsonNode results = data.path("results"), id = data.path("requestId");
        if (!results.isArray() || results.size() != 1) return ambiguous;
        JsonNode row = results.get(0), code = row.path("resultCode");
        // 수신자별 코드에서 접수 성공(0) 외의 결과는 대조 전까지 보류한다.
        if (!matches(frame, row, id) || !code.isInt() || code.intValue() != 0) return ambiguous;
        ObjectNode out = JSON.createObjectNode().put("status", "ACCEPTED")
                .put("requestId", id.textValue()).put("resultCode", 0);
        if (row.has("mailSeq")) out.set("mailSeq", row.get("mailSeq"));
        return out;
    }

    private static ObjectNode lookup(ObjectNode frame, JsonNode body) {
        // A second page already proves non-uniqueness. No later page can make this match safe.
        JsonNode rows = body.path("data"), size = body.path("pageSize");
        if (!body.path("pageNum").equals(JSON.getNodeFactory().numberNode(1))
                || !size.isInt() || size.intValue() < 1 || size.intValue() > 15
                || !body.path("totalCount").equals(JSON.getNodeFactory().numberNode(1))
                || !rows.isArray() || rows.size() != 1) return unknown();
        JsonNode row = rows.get(0), id = row.path("requestId");
        if (!matches(frame, row, id) || !row.has("mailSeq")
                || !frame.required("senderAddress").equals(row.path("senderAddress"))
                || !frame.required("senderGroupingKey").equals(row.path("senderGroupingKey"))
                || (frame.has("requestId") && !frame.get("requestId").equals(id))
                || (frame.has("mailSeq") && !frame.get("mailSeq").equals(row.get("mailSeq")))
                || !row.path("mailStatusCode").asText().matches("SST[01237]")
                || (row.has("isReceived") && !row.get("isReceived").isBoolean())) return unknown();
        LocalDateTime date = LocalDateTime.parse(row.path("requestDate").asText(), DATE);
        if (date.isBefore(LocalDateTime.parse(frame.required("startRequestDate").asText(), DATE))
                || date.isAfter(LocalDateTime.parse(frame.required("endRequestDate").asText(), DATE))) return unknown();
        ObjectNode out = JSON.createObjectNode().put("status", "MATCHED");
        for (String field : List.of("requestId", "mailSeq", "mailStatusCode", "isReceived")) {
            if (row.has(field)) out.set(field, row.get(field));
        }
        return out;
    }
}
