import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.ByteArrayInputStream;

public final class OfflineBridge {
    public static void main(String[] args) throws Exception {
        byte[] raw = System.in.readNBytes(65537);
        ObjectMapper json = new ObjectMapper();
        ObjectNode f = json.readValue(raw, ObjectNode.class);
        String route = f.path("route").asText();
        if (!f.path("appKey").asText().equals("synthetic_" + route)
                || !f.path("secretKey").asText().equals("offline_fixture_only")) return;
        String to = f.path("recipient").asText();
        NhnClient.Exchange fake = (method, uri, secret, payload) -> {
            var request = NhnClient.request(method, uri, secret, payload);
            if (!request.headers().allValues("X-Secret-Key").equals(java.util.List.of(secret))
                    || !request.headers().allValues("Content-Type").equals(java.util.List.of("application/json;charset=UTF-8"))
                    || !request.timeout().orElseThrow().equals(java.time.Duration.ofSeconds(10))
                    || request.bodyPublisher().orElseThrow().contentLength() != payload.length
                    || !request.method().equals(method) || !request.uri().equals(uri))
                throw new AssertionError();
            ObjectNode reply = json.createObjectNode();
            reply.putObject("header").put("isSuccessful", true).put("resultCode", 0);
            ObjectNode body = reply.putObject("body");
            ObjectNode row = json.createObjectNode().put("receiveMailAddr", to)
                    .put("receiveType", "MRT0").put("mailSeq", 1);
            if (method.equals("POST")) {
                body.putObject("data").put("requestId", "offline-id").putArray("results")
                        .add(row.put("resultCode", 0));
            } else {
                body.put("pageNum", 1).put("pageSize", 1).put("totalCount", 1)
                        .putArray("data").add(row.put("requestId", "offline-id")
                        .put("senderAddress", f.path("senderAddress").asText()).put("mailStatusCode", "SST1")
                        .put("senderGroupingKey", f.path("senderGroupingKey").asText())
                        .put("requestDate", f.path("startRequestDate").asText()));
            }
            return new NhnClient.Reply(200, json.writeValueAsBytes(reply));
        };
        Main.run(new ByteArrayInputStream(raw), System.out, fake);
    }
}
