package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

@Service @RequiredArgsConstructor
public class MarketingPreferenceService {
    private final MarketingChoiceRepository choices;
    private final CampaignRecipientRepository recipients;
    private final UserRepository users;
    private final ConsentPolicyProperties policies;
    private final CampaignAudience audience;
    public record Preference(boolean allowed, ConsentPolicyProperties.Document policy) {}

    @Transactional(readOnly = true)
    public Preference get(long userId) {
        var bound = policies.getSignupPolicies();
        return new Preference(audience.permitsMarketing(userId, CampaignService.now()), bound == null ? null : bound.marketing());
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public Preference change(long userId, boolean allow, String version) {
        var user = users.findByIdForUpdate(userId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (user.isDeleted() || !user.isVerified() || user.getRole() != UserRole.USER) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN);
        }
        var current = get(userId);
        if (allow && (current.policy() == null || !current.policy().version().equals(version))) {
            throw CampaignService.invalid("표시된 광고 수신 동의 내용을 다시 확인해 주세요.");
        }
        if (allow) {
            if (!current.allowed()) {
                var now = CampaignService.now();
                choices.saveAndFlush(new MarketingChoice(userId, true, version, MarketingChoice.Source.PROFILE,
                        now, audience.expiry(now)));
            }
        } else {
            withdraw(userId, MarketingChoice.Source.PROFILE);
        }
        return get(userId);
    }

    @Transactional(isolation = Isolation.READ_COMMITTED)
    public void unsubscribe(String token) {
        if (token == null || !token.matches("[A-Za-z0-9_-]{43}")) throw CampaignService.invalid("유효한 수신거부 링크를 이용해 주세요.");
        long userId = recipients.ownerOfToken(digest(token)).orElseThrow(() -> CampaignService.invalid("수신거부 링크를 확인해 주세요."));
        users.findByIdForUpdate(userId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        withdraw(userId, MarketingChoice.Source.EMAIL_LINK);
    }

    private void withdraw(long userId, MarketingChoice.Source source) {
        if (choices.findFirstByUserIdOrderByIdDesc(userId).map(c -> !c.isAllowed()).orElse(false)) return;
        choices.saveAndFlush(new MarketingChoice(userId, false, null, source, CampaignService.now(), null));
    }

    static String digest(String input) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(input.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
