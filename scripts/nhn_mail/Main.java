import com.fasterxml.jackson.core.JsonFactory;
import com.fasterxml.jackson.core.StreamReadConstraints;
import com.fasterxml.jackson.core.StreamReadFeature;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;

public final class Main {
    private static final ObjectMapper JSON = new ObjectMapper(JsonFactory.builder()
            .streamReadConstraints(StreamReadConstraints.builder().maxNestingDepth(1).maxNumberLength(20).build())
            .enable(StreamReadFeature.STRICT_DUPLICATE_DETECTION).build())
            .enable(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

    public static void main(String[] args) {
        run(System.in, System.out, null);
    }

    static void run(InputStream in, OutputStream out, NhnClient.Exchange exchange) {
        run(in, out, exchange, null);
    }

    static void run(InputStream in, OutputStream out, NhnClient.Exchange exchange, Policy trusted) {
        String attempt = "";
        boolean started = false;
        try {
            byte[] raw = in.readNBytes(65537);
            if (raw.length > 65536) throw new IllegalArgumentException();
            String text = StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(raw)).toString();
            ObjectNode frame = JSON.readValue(text, ObjectNode.class);
            if (!frame.path("attemptId").isTextual()
                    || !frame.path("attemptId").asText().matches("[A-Za-z0-9_-]{16,64}"))
                throw new IllegalArgumentException();
            if (trusted == null) trusted = Policy.fromLauncher(frame, raw);
            trusted.validate(frame);
            if (exchange == null && (trusted.recipient().endsWith(".invalid")
                    || trusted.appKey().startsWith("synthetic_") || trusted.secretKey().equals("offline_fixture_only")))
                throw new IllegalArgumentException();
            attempt = frame.get("attemptId").textValue();
            started = true;
            ObjectNode result = NhnClient.execute(frame, exchange == null ? NhnClient.https() : exchange);
            emit(out, attempt, result);
        } catch (Exception ignored) {
            emit(out, attempt, JSON.createObjectNode().put("status", started ? "UNKNOWN" : "REFUSED"));
        }
    }

    private static void emit(OutputStream out, String attempt, ObjectNode result) {
        try {
            byte[] data = JSON.writeValueAsBytes(result.put("v", 1).put("attemptId", attempt));
            if (data.length > 2048) return;
            out.write(data);
            out.flush();
        } catch (Exception ignored) {
            // A lost or incomplete result is UNKNOWN to the caller. Never write a second frame.
        }
    }
}
