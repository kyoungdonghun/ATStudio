package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.SalesDomain;
import com.atstudio.atstudio.entity.Notice;
import com.atstudio.atstudio.repository.NoticeRepository;
import com.atstudio.atstudio.repository.SubscriptionRepository;
import com.atstudio.atstudio.repository.UserRepository;
import jakarta.validation.constraints.*;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

@Service @RequiredArgsConstructor
public class CampaignService {
    static LocalDateTime now() { return LocalDateTime.now(ZoneId.of("Asia/Seoul")); }
    static ResponseStatusException invalid(String message) {
        return new ResponseStatusException(HttpStatus.BAD_REQUEST, message);
    }
    static boolean blockedInTrial(MailCampaign.Kind kind) {
        return kind == MailCampaign.Kind.MARKETING
                && (B2TestRelease.packaged() || SalesDomain.enabled(CampaignService.class.getClassLoader()));
    }

    private static void requireAllowed(MailCampaign.Kind kind) {
        if (blockedInTrial(kind)) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, B2TestRelease.packaged()
                    ? "가오픈 기간에는 광고를 발송할 수 없습니다." : "광고 캠페인을 사용할 수 없습니다.");
        }
    }

    private final MailCampaignRepository campaigns;
    private final CampaignRecipientRepository recipients;
    private final CampaignAudience audience;
    private final UserRepository users;
    private final SubscriptionRepository plans;
    private final NoticeRepository notices;

    public record Draft(@NotNull MailCampaign.Kind kind, @NotNull MailCampaign.Audience audience, @Positive Long planId,
                        @NotBlank @Pattern(regexp = "[A-Za-z0-9._-]{1,80}") String revision,
                        @NotBlank @Size(max = 120) String title, @NotBlank @Size(max = 600) String reason,
                        @Size(max = 600) String beforeText, @Size(max = 600) String afterText,
                        @Size(max = 600) String options, @NotNull LocalDate sendOn, @NotNull LocalDate effectiveOn) {}
    public record View(long id, MailCampaign.Kind kind, String title, String revision, MailCampaign.Audience audience,
                       Long planId, LocalDate sendOn, LocalDate effectiveOn, String details, MailCampaign.State state,
                       Long noticeId, long createdBy, LocalDateTime createdAt, Long publishedBy,
                       LocalDateTime publishedAt, LocalDateTime audienceFixedAt, Long eligibleNow, Map<CampaignRecipient.Status,Long> counts) {}

    @Transactional
    public View create(Draft draft, long author) {
        requireAllowed(draft.kind());
        if ((draft.audience() == MailCampaign.Audience.PLAN) != (draft.planId() != null)
                || draft.planId() != null && !plans.existsById(draft.planId())) throw invalid("적용할 구독 상품을 확인해 주세요.");
        if (campaigns.existsByKindAndRevision(draft.kind(), draft.revision())) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "이미 등록한 캠페인 버전입니다.");
        }
        var now = now();
        var campaign = new MailCampaign(draft, message(draft), author, now);
        if (draft.sendOn().isBefore(now.toLocalDate()) || draft.sendOn().isAfter(campaign.lastSendDate())) {
            throw invalid("발송일과 시행일을 확인해 주세요. 불리한 약관 변경에는 30일의 사전 안내 기간이 필요합니다.");
        }
        return view(campaigns.saveAndFlush(campaign), true);
    }

    private static String plain(String value) {
        if (value == null || value.isBlank() || value.chars().anyMatch(Character::isISOControl)
                || value.contains("${") || value.matches("(?is).*(https?://|www\\.|mailto:).*")) {
            throw invalid("공백, 제어 문자, 주소 또는 서식 없이 승인된 문구를 입력해 주세요.");
        }
        return value.strip();
    }

    private static String message(Draft d) {
        String title = plain(d.title()), reason = plain(d.reason());
        if (d.kind() == MailCampaign.Kind.MARKETING) {
            return title + "\n행사 기간: " + d.sendOn() + " ~ " + d.effectiveOn() + "\n대상·조건·혜택: " + reason;
        }
        return title + "\n시행일: " + d.effectiveOn() + "\n변경 이유: " + reason + "\n종전 내용: " + plain(d.beforeText())
                + "\n변경 내용: " + plain(d.afterText()) + "\n회원 선택·문의 방법: " + plain(d.options());
    }

    @Transactional
    public View publish(long id, long author) {
        var c = campaigns.lock(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        requireAllowed(c.getKind());
        if (c.getState() == MailCampaign.State.PUBLISHED) return view(c, false);
        var now = now();
        if (now.toLocalDate().isAfter(c.lastSendDate())) throw invalid("발송 기한이 지났습니다.");
        Long article = null;
        if (c.getKind() != MailCampaign.Kind.MARKETING) {
            var notice = Notice.builder().user(users.getReferenceById(author)).title(c.getTitle())
                    .content(c.getDetails()).isPinned(true).build();
            article = notices.saveAndFlush(notice).getId();
        }
        c.publish(author, now, article);
        fixAudience(c, now);
        return view(c, false);
    }

    @Transactional
    public void fixDueAudience(long id) {
        var campaign = campaigns.lock(id).orElseThrow();
        fixAudience(campaign, now());
    }

    private void fixAudience(MailCampaign c, LocalDateTime now) {
        if (blockedInTrial(c.getKind())) return;
        if (c.getState() == MailCampaign.State.PUBLISHED && c.getAudienceFixedAt() == null
                && !now.toLocalDate().isBefore(c.getSendOn())) {
            audience.snapshot(c, now);
            c.markAudienceFixed(now);
        }
    }

    @Transactional(readOnly = true)
    public List<View> list(int page) {
        if (page < 0) throw invalid("페이지를 확인해 주세요.");
        return campaigns.findAll(PageRequest.of(page, 20, Sort.by("id").descending())).stream()
                .map(c -> view(c, false)).toList();
    }

    @Transactional(readOnly = true)
    public View get(long id) {
        return view(campaigns.findById(id).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND)), true);
    }

    public record RecipientAudit(long attemptId, long memberId, CampaignRecipient.Status status, LocalDateTime updatedAt) {}

    @Transactional(readOnly = true)
    public List<RecipientAudit> audit(long id, CampaignRecipient.Status status, int page) {
        if (page < 0) throw invalid("페이지를 확인해 주세요.");
        if (!campaigns.existsById(id)) throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        return recipients.findByCampaignIdAndStatusOrderByIdDesc(id,status,PageRequest.of(page,30)).stream()
                .map(r -> new RecipientAudit(r.getId(),r.getUserId(),r.getStatus(),r.getUpdatedAt())).toList();
    }

    private View view(MailCampaign c, boolean preview) {
        var counts = new EnumMap<CampaignRecipient.Status,Long>(CampaignRecipient.Status.class);
        if (c.getState() == MailCampaign.State.PUBLISHED) {
            for (var row : recipients.totals(c.getId())) counts.put(row.getStatus(), row.getTotal());
        }
        return new View(c.getId(), c.getKind(), c.getTitle(), c.getRevision(), c.getAudience(), c.getPlanId(),
                c.getSendOn(), c.getEffectiveOn(), c.getDetails(), c.getState(), c.getNoticeId(), c.getCreatedBy(),
                c.getCreatedAt(), c.getPublishedBy(), c.getPublishedAt(), c.getAudienceFixedAt(),
                preview && c.getState() == MailCampaign.State.DRAFT ? audience.count(c, now()) : null, counts);
    }
}
