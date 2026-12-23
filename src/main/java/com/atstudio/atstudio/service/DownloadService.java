package com.atstudio.atstudio.service;

import org.springframework.beans.factory.annotation.Autowired;
import com.atstudio.atstudio.common.dto.PageInfo;
import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.download.DownloadHistoryItemResponse;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.storage.StorageService;
import com.atstudio.atstudio.service.storage.StorageRoot;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
public class DownloadService {

    private final TrackRepository trackRepository;
    private final UserRepository userRepository;
    private final UserSubscriptionRepository userSubscriptionRepository;
    private final TrackDownloadRepository trackDownloadRepository;
    private final TrackTagRepository trackTagRepository;
    private final LicenseRepository licenseRepository;
    private final StorageService storageService;

    @Autowired
    private PilotAccess pilot;
    @Autowired(required = false)
    private B2TrialService trial;
    @Autowired(required = false)
    private LicenseEvidence evidence;

    @Transactional
    public Resource download(Long trackId, CustomUserDetails userDetails) {
        // One user-row lock serializes first-download quota and license decisions.
        User user = userRepository.findByIdForUpdate(userDetails.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        boolean pilotMode = pilot != null && pilot.enabled();
        boolean trialMode = com.atstudio.atstudio.config.B2TestRelease.packaged() && user.getRole() != UserRole.ADMIN;
        LocalDate accessDate = trialMode ? trial.today() : LocalDate.now(PilotAccess.SEOUL);
        if (trialMode) trial.requireDownload(user.getId(), accessDate);
        // Publication writers lock the catalog before tracks. Use the same order.
        UserSubscription pilotGrant = null;
        if (pilotMode) {
            pilotGrant = pilot.requireLockedGrant(user);
            if (!pilot.publishedIds().contains(trackId))
                throw new BusinessException(BUSINESS_ERROR.TRACK_NOT_FOUND);
        }

        // Lock after the user and before reading media or touching child rows/counters.
        Track track = trackRepository.findByIdForUpdate(trackId)
                .filter(Track::isActive)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.TRACK_NOT_FOUND));

        License license = licenseRepository.findByUserAndTrack(user, track).orElse(null);
        boolean isRedownload = license != null;
        LicenseEvidence.Grant paid = null;
        // The sales member route always needs a paid period, even for an administrator.
        if (evidence != null || user.getRole() != UserRole.ADMIN) {
            UserSubscription subscription = pilotMode ? pilotGrant : (evidence == null
                    ? userSubscriptionRepository.findActiveByUser(user, accessDate)
                    : userSubscriptionRepository.findActiveByUserForUpdate(user, accessDate))
                    .filter(grant -> !grant.getStartedAt().isAfter(accessDate))
                    .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));

            if (evidence != null) paid = evidence.grant(user, subscription, accessDate);

            if (!isRedownload) {
                LocalDate today = pilotMode || trialMode || paid != null ? accessDate : LocalDate.now();
                long todayCount = pilotMode || trialMode || paid != null ? PilotAccess.dayCount(trackDownloadRepository, user, today)
                        : trackDownloadRepository.countByUserAndDownloadedAtBetween(user,
                                today.atStartOfDay(), today.plusDays(1).atStartOfDay());
                int downloadPerDay = paid != null ? paid.dailyLimit() : subscription.getSubscription().getDownloadPerDay();
                if (downloadPerDay != -1 && todayCount >= downloadPerDay) {
                    throw new BusinessException(BUSINESS_ERROR.DOWNLOAD_LIMIT_EXCEEDED);
                }
            }
        }

        if (!isRedownload) {
            trackDownloadRepository.save(TrackDownload.builder()
                    .user(user)
                    .track(track)
                    .build());

            license = licenseRepository.save(License.builder()
                    .user(user)
                    .track(track)
                    .licenseCode(UUID.randomUUID().toString())
                    .build());

            int updatedRows = trackRepository.incrementDownloadCountAtomically(track.getId());
            if (updatedRows != 1) {
                throw new BusinessException(BUSINESS_ERROR.TRACK_NOT_FOUND);
            }
        }

        String audioFile = track.getAudioFile();
        if (audioFile == null || audioFile.isBlank()) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND);
        }

        Resource original = storageService.loadAsResource(StorageRoot.PUBLIC, audioFile);
        if (paid != null) evidence.record(license, paid, original, isRedownload);
        return original;
    }

    /**
     * SR-79 — "다운로드 기록" page. Paged + keyword-searchable + sortable
     * by download timestamp. Returns one row per historical download event
     * from the {@code track_downloads} table.
     *
     * @param sort "latest" (default, DESC) or "oldest" (ASC)
     */
    public ResponseDTO<DownloadHistoryItemResponse> getMyDownloadHistory(
            CustomUserDetails userDetails,
            String keyword,
            String sort,
            int page,
            int size
    ) {
        boolean pilotMode = pilot != null && pilot.enabled();
        List<Long> published = pilotMode ? pilot.publishedIdsFor(userDetails.getId()) : List.of();
        User user = userRepository.findById(userDetails.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        Sort.Direction direction = "oldest".equalsIgnoreCase(sort)
                ? Sort.Direction.ASC
                : Sort.Direction.DESC;
        Pageable pageable = PageRequest.of(
                Math.max(0, page - 1),
                size,
                Sort.by(direction, "downloadedAt").and(Sort.by(direction, "id"))
        );

        String normalizedKeyword = (keyword == null || keyword.isBlank()) ? null : keyword.trim();
        Page<TrackDownload> result = pilotMode
                ? trackDownloadRepository.findPilotHistory(user, normalizedKeyword, published.isEmpty() ? List.of(-1L) : published, pageable)
                : trackDownloadRepository
                .findMyDownloadHistory(user, normalizedKeyword, pageable);

        List<Long> trackIds = result.getContent().stream()
                .filter(td -> !pilotMode || td.getTrack().isActive() && published.contains(td.getTrack().getId()))
                .map(trackDownload -> trackDownload.getTrack().getId())
                .distinct()
                .toList();
        Map<Long, List<Tag>> tagsByTrackId = trackIds.isEmpty()
                ? Map.of()
                : trackTagRepository.findAllWithTagByTrackIdIn(trackIds).stream()
                        .collect(Collectors.groupingBy(
                                trackTag -> trackTag.getId().getTrackId(),
                                Collectors.mapping(TrackTag::getTag, Collectors.toList())
                        ));
        List<DownloadHistoryItemResponse> dataList = result.getContent().stream()
                .map(trackDownload -> pilotMode && (!trackDownload.getTrack().isActive()
                        || !published.contains(trackDownload.getTrack().getId()))
                        ? DownloadHistoryItemResponse.unpublished(trackDownload)
                        : DownloadHistoryItemResponse.from(
                        trackDownload,
                        tagsByTrackId.getOrDefault(trackDownload.getTrack().getId(), List.of())))
                .toList();

        int total = (int) result.getTotalElements();
        return ResponseDTO.<DownloadHistoryItemResponse>builder()
                .message("Download history retrieved")
                .dataList(dataList)
                .pageInfo(PageInfo.of(page, size, total, 10))
                .build();
    }

    /**
     * SR-79 — "전체 재다운로드" helper. Returns the distinct, ordered list of
     * track IDs matching the user's current filter. The frontend then calls
     * {@code GET /api/tracks/{id}/download} for each — re-downloads don't
     * decrement the daily quota because a license already exists.
     */
    public List<Long> getMyDownloadHistoryTrackIds(
            CustomUserDetails userDetails,
            String keyword
    ) {
        User user = userRepository.findById(userDetails.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        String normalizedKeyword = (keyword == null || keyword.isBlank()) ? null : keyword.trim();
        return trackDownloadRepository.findMyDownloadHistoryTrackIds(user, normalizedKeyword);
    }
}
