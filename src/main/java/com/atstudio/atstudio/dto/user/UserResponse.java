package com.atstudio.atstudio.dto.user;

import java.time.LocalDateTime;

public record UserResponse(
        Long id,
        String nickname,
        String email,
        String phonePersonal,
        String phoneCompany,
        String job,
        String companyName,
        String userType,
        String role,
        boolean isVerified,
        LocalDateTime createdAt,
        @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
        Boolean trialConsentRequired
) {
    public UserResponse(Long id, String nickname, String email, String phonePersonal, String phoneCompany,
                        String job, String companyName, String userType, String role, boolean isVerified,
                        LocalDateTime createdAt) {
        this(id, nickname, email, phonePersonal, phoneCompany, job, companyName, userType, role,
                isVerified, createdAt, null);
    }
}
