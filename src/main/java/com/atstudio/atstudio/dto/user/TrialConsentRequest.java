package com.atstudio.atstudio.dto.user;

import jakarta.validation.constraints.Size;

/** JSON boolean declarations. A number or string must never count as an affirmative choice. */
public record TrialConsentRequest(
        Object ageConfirmed,
        Object termsAgreed,
        Object privacyAgreed,
        Object marketingAgreed,
        @Size(max = 100) String termsVersion,
        @Size(max = 100) String privacyVersion,
        @Size(max = 100) String marketingVersion
) {
    public boolean valid() {
        return Boolean.TRUE.equals(ageConfirmed) && Boolean.TRUE.equals(termsAgreed)
                && Boolean.TRUE.equals(privacyAgreed)
                && (marketingAgreed == null || marketingAgreed instanceof Boolean);
    }
}
