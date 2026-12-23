import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;

import java.io.ByteArrayInputStream;
import java.io.OutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;

/** PC trial only. Let the pinned worker construct and classify requests without HTTP I/O. */
public final class TrialExchange {
    public static void main(String[] args) throws Exception {
        byte[] raw = System.in.readNBytes(65537);
        ObjectMapper json = new ObjectMapper();
        ObjectNode frame = json.readValue(raw, ObjectNode.class);
        if (!frame.path("route").asText().equals("TRIAL")
                || !frame.path("appKey").asText().equals("synthetic_TRIAL")
                || !frame.path("secretKey").asText().equals("offline_fixture_only")) return;

        String mode = args[0];
        int target = Integer.parseInt(args[1]);
        int kind = frame.required("kind").asInt();
        boolean fault = target == kind && frame.required("action").asText().equals("SUBMIT");
        NhnClient.Exchange fake = (method, uri, secret, payload) -> {
            var request = NhnClient.request(method, uri, secret, payload);
            if (!request.timeout().orElseThrow().equals(Duration.ofSeconds(10))) throw new AssertionError();
            boolean post = method.equals("POST");
            String address = frame.required("recipient").asText();
            if (post) {
                var data = json.readTree(payload);
                if (kind == 1) {
                    if (!uri.getPath().endsWith("/auth-mail") || data.has("receiverList")
                            || !address.equals(data.path("receiver").path("receiveMailAddr").asText()))
                        throw new AssertionError();
                } else if (kind != 10 || !uri.getPath().endsWith("/mail") || data.has("receiver")
                        || data.path("receiverList").size() != 1
                        || !address.equals(data.path("receiverList").path(0).path("receiveMailAddr").asText()))
                    throw new AssertionError();
            }
            // No addresses, identifiers or message contents in the independent call counter.
            Files.writeString(Path.of(args[2]), method + " " + kind + "\n", StandardOpenOption.APPEND);
            ObjectNode reply = json.createObjectNode();
            if (fault && mode.equals("reject")) {
                reply.putObject("header").put("isSuccessful", false).put("resultCode", -2001);
                return new NhnClient.Reply(200, json.writeValueAsBytes(reply));
            }
            if (fault && mode.equals("outage")) return new NhnClient.Reply(503, new byte[0]);
            if (fault && mode.equals("stall")) Thread.sleep(35_000);
            reply.putObject("header").put("isSuccessful", true).put("resultCode", 0);
            ObjectNode body = reply.putObject("body");
            ObjectNode row = json.createObjectNode().put("receiveMailAddr", address)
                    .put("receiveType", "MRT0").put("mailSeq", kind);
            String id = "offline-" + kind;
            if (post) {
                var results = body.putObject("data").put("requestId", id).putArray("results");
                results.add(row.put("resultCode", 0));
                if (fault && mode.equals("duplicate")) results.add(row.deepCopy());
            } else {
                body.put("pageNum", 1).put("pageSize", 10).put("totalCount", 1)
                        .putArray("data").add(row.put("requestId", id)
                        .put("senderAddress", frame.required("senderAddress").asText())
                        .put("mailStatusCode", frame.has("requestId") ? "SST2" : "SST7")
                        .put("senderGroupingKey", frame.required("senderGroupingKey").asText())
                        .put("requestDate", frame.required("startRequestDate").asText()));
            }
            return new NhnClient.Reply(200, json.writeValueAsBytes(reply));
        };
        var output = fault && mode.equals("lost") ? OutputStream.nullOutputStream() : System.out;
        Main.run(new ByteArrayInputStream(raw), output, fake);
    }
}
