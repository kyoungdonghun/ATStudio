package com.atstudio.atstudio.config;

import com.atstudio.atstudio.controller.SubscriptionPricingController;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.core.MethodParameter;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpInputMessage;
import org.springframework.http.converter.HttpMessageConverter;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.servlet.mvc.method.annotation.RequestBodyAdviceAdapter;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.lang.reflect.Type;
import java.util.Set;

@ControllerAdvice(assignableTypes = SubscriptionPricingController.class)
@ConditionalOnProperty(name = "sales.local.decision", havingValue = "true")
final class LocalDecisionBody extends RequestBodyAdviceAdapter {
    private static final Set<String> CHOICES = Set.of("ACCEPT", "DECLINE", "WITHDRAW");
    private static final com.fasterxml.jackson.databind.ObjectReader JSON = new ObjectMapper().reader()
            .with(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
            .with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);

    @Override
    public boolean supports(MethodParameter parameter, Type target, Class<? extends HttpMessageConverter<?>> converter) {
        return target == SubscriptionPricingController.Decision.class;
    }

    @Override
    public HttpInputMessage beforeBodyRead(HttpInputMessage message, MethodParameter parameter, Type type,
                                           Class<? extends HttpMessageConverter<?>> converter) throws IOException {
        byte[] bytes = message.getBody().readNBytes(257);
        if (!valid(bytes)) throw new HttpMessageNotReadableException("Invalid price decision", message);
        return new HttpInputMessage() {
            public HttpHeaders getHeaders() { return message.getHeaders(); }
            public InputStream getBody() { return new ByteArrayInputStream(bytes); }
        };
    }

    static boolean valid(byte[] bytes) {
        if (bytes.length > 256) return false;
        try {
            var node = JSON.readTree(bytes);
            if (node == null || !node.isObject() || node.size() != 2 || !node.path("choice").isTextual()
                    || !CHOICES.contains(node.path("choice").textValue())) return false;
            var version = node.path("decisionVersion");
            return version.isIntegralNumber() && version.canConvertToLong()
                    && version.longValue() >= 0 && version.longValue() <= 9_007_199_254_740_991L;
        } catch (IOException malformed) {
            return false;
        }
    }
}
