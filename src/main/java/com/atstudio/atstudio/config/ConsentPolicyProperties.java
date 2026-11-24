package com.atstudio.atstudio.config;

import com.atstudio.atstudio.entity.enums.UserConsentType;
import jakarta.annotation.PostConstruct;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import lombok.Getter;
import lombok.Setter;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.stereotype.Component;

@Getter
@Setter
@Component
@ConfigurationProperties(prefix = "app.consent.policy")
public class ConsentPolicyProperties {

    private String termsOfServiceVersion = "v1";
    private String privacyCollectionAndUseVersion = "v1";
    private String marketingVersion = "v1";

    private boolean bindAtSignup;
    private String termsOfServiceText;
    private String privacyCollectionAndUseText;
    private String marketingText;
    @Setter(lombok.AccessLevel.NONE)
    private SignupPolicies signupPolicies;

    public record Document(String version, String text) {}
    public record SignupPolicies(Document terms, Document privacy, Document marketing) {}

    @PostConstruct
    void prepareSignupPolicies() {
        if (bindAtSignup) {
            signupPolicies = new SignupPolicies(
                    document(termsOfServiceVersion, termsOfServiceText),
                    document(privacyCollectionAndUseVersion, privacyCollectionAndUseText),
                    document(marketingVersion, marketingText));
        }
    }

    private Document document(String label, String text) {
        if (label == null || !label.matches("[A-Za-z0-9._-]{1,35}") || text == null || text.isBlank()) {
            throw new IllegalStateException("Approved signup policy version and text required");
        }
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(text.getBytes(StandardCharsets.UTF_8));
            return new Document(label + "@" + HexFormat.of().formatHex(digest), text);
        } catch (NoSuchAlgorithmException ex) {
            throw new IllegalStateException(ex);
        }
    }

    public String versionFor(UserConsentType consentType) {
        String version = switch (consentType) {
            case TERMS_OF_SERVICE -> termsOfServiceVersion;
            case PRIVACY_COLLECTION_AND_USE -> privacyCollectionAndUseVersion;
            case MARKETING -> marketingVersion;
        };

        if (version == null || version.isBlank()) {
            throw new IllegalStateException("Consent policy version must be configured");
        }
        return version;
    }
}
