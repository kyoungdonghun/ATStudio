package com.atstudio.atstudio.dto.user;

import com.atstudio.atstudio.common.validation.ValidRegisterProfile;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserType;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.AssertTrue;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Pattern;
import jakarta.validation.constraints.Size;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import static com.atstudio.atstudio.common.validation.ValidationConstants.*;

@Getter
@Setter
@NoArgsConstructor
@ValidRegisterProfile
public class RegisterRequest {

    @NotBlank
    @Size(min = NICKNAME_MIN, max = NICKNAME_MAX)
    @Pattern(regexp = NICKNAME_PATTERN)
    private String nickname;

    public void setNickname(String nickname) {
        this.nickname = normalizeNickname(nickname);
    }

    @NotBlank
    @Email
    private String email;

    @NotBlank
    @Size(min = PASSWORD_MIN, max = PASSWORD_MAX)
    private String password;

    @NotBlank
    @Size(max = PHONE_MAX)
    @Pattern(regexp = PHONE_PATTERN)
    private String phonePersonal;

    @Size(max = PHONE_MAX)
    @Pattern(regexp = PHONE_PATTERN)
    private String phoneCompany;

    private UserJob job;

    @Size(max = 100)
    private String companyName;

    @NotNull
    private UserType userType;

    @NotNull
    @AssertTrue
    private Boolean termsAgreed;

    @NotNull
    @AssertTrue
    private Boolean privacyAgreed;

    private Boolean marketingAgreed;

    // Avoid Jackson coercing numbers and strings into affirmative consent in the trial.
    public void setTermsAgreed(Object value) { this.termsAgreed = declaration(value); }
    public void setPrivacyAgreed(Object value) { this.privacyAgreed = declaration(value); }
    public void setMarketingAgreed(Object value) { this.marketingAgreed = declaration(value); }

    private static Boolean declaration(Object value) {
        if (value == null || value instanceof Boolean) return (Boolean) value;
        throw new IllegalArgumentException("Expected a boolean declaration");
    }

    // Sales rehearsal only. This self-declaration is neither age proof nor purchase consent.
    private Boolean adultConfirmed;

    public void setAdultConfirmed(Object declaration) {
        this.adultConfirmed = Boolean.TRUE.equals(declaration);
    }

    // Self-declaration for the rehearsal only. Accept only the JSON boolean true.
    private Boolean ageConfirmed;

    public void setAgeConfirmed(Object declaration) {
        this.ageConfirmed = Boolean.TRUE.equals(declaration);
    }

    @Size(max = 100)
    private String termsVersion;
    @Size(max = 100)
    private String privacyVersion;
    @Size(max = 100)
    private String marketingVersion;
}
