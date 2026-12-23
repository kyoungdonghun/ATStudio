package com.atstudio.atstudio.dto.license;

import com.atstudio.atstudio.entity.License;
import com.fasterxml.jackson.annotation.JsonInclude;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

@JsonInclude(JsonInclude.Include.NON_NULL)
public record LicenseResponse(
        Long id,
        TrackDetail track,
        String licenseCode,
        LocalDateTime issuedAt,
        UserSummary user,
        List<Period> periods
) {
    public record Period(String orderId, String planName, String userType, String rightsScope,
                         String rightsVersion, String termsVersion, LocalDate startsOn, LocalDate endsOn,
                         String title, String isrc, long audioGeneration, String audioSha256,
                         LocalDateTime recordedAt, LocalDate validUntil, boolean revoked,
                         LocalDateTime supersededAtKst) {}
    public record TrackDetail(Long id, String title, Integer bpm, String tonality) {}
    public record UserSummary(Long id, String nickname) {}

    public static LicenseResponse unpublished(License license) {
        return new LicenseResponse(license.getId(), new TrackDetail(license.getTrack().getId(), "비공개 음원", null, null),
                license.getLicenseCode(), license.getCreatedAt(), new UserSummary(license.getUser().getId(), license.getUser().getNickname()), null);
    }

    public static LicenseResponse from(License license) {
        return from(license, null);
    }

    public static LicenseResponse from(License license, List<Period> periods) {
        return new LicenseResponse(
                license.getId(),
                new TrackDetail(
                        license.getTrack().getId(),
                        license.getTrack().getTitle(),
                        license.getTrack().getBpm(),
                        license.getTrack().getTonality()
                ),
                license.getLicenseCode(),
                license.getCreatedAt(),
                new UserSummary(license.getUser().getId(), license.getUser().getNickname()), periods
        );
    }
}
