package com.atstudio.atstudio.service;

import com.atstudio.atstudio.dto.license.LicenseResponse.Period;
import com.atstudio.atstudio.entity.License;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import org.springframework.core.io.Resource;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;

/** Implemented only in the isolated sales candidate. */
public interface LicenseEvidence {
    record Terms(String planName, String userType, String rightsScope, String rightsVersion,
                 String termsVersion, LocalDate startsOn, LocalDate endsOn) {
        boolean matches(Period period) {
            return planName.equals(period.planName()) && userType.equals(period.userType())
                    && rightsScope.equals(period.rightsScope()) && rightsVersion.equals(period.rightsVersion())
                    && termsVersion.equals(period.termsVersion()) && startsOn.equals(period.startsOn())
                    && endsOn.equals(period.validUntil()) && !period.revoked();
        }
    }

    record Grant(long userId, String quoteId, String orderId, int dailyLimit, int maxWhitelistChannels,
                 int maxPlaylists, LocalDate accessDate, Terms terms) {}

    /** Read-only projections must not acquire write locks or authorize a later mutation. */
    Optional<Grant> inspect(User user, UserSubscription subscription, LocalDate accessDate);
    Grant grant(User user, UserSubscription subscription, LocalDate accessDate);
    void record(License license, Grant grant, Resource original, boolean repeat);
    List<Period> history(License license);
}
