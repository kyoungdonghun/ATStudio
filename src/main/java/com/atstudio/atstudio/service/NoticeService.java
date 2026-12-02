package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.dto.PageInfo;
import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.notice.NoticeCreateRequest;
import com.atstudio.atstudio.dto.notice.NoticeAdminResponse;
import com.atstudio.atstudio.dto.notice.NoticeAttachmentResponse;
import com.atstudio.atstudio.dto.notice.NoticeListItemResponse;
import com.atstudio.atstudio.dto.notice.NoticeResponse;
import com.atstudio.atstudio.dto.notice.NoticeUpdateRequest;
import com.atstudio.atstudio.entity.Notice;
import com.atstudio.atstudio.entity.NoticeAttachment;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.NoticeAttachmentRepository;
import com.atstudio.atstudio.repository.NoticeRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.storage.StorageDomain;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.util.ArrayList;
import java.util.List;

@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
public class NoticeService {

    private final NoticeRepository noticeRepository;
    private final NoticeAttachmentRepository attachmentRepository;
    private final UserRepository userRepository;
    private final StorageService storageService;
    private final StorageMutationCoordinator storageMutationCoordinator;

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public NoticeResponse createNotice(NoticeCreateRequest request, CustomUserDetails userDetails) {
        User user = userRepository.findById(userDetails.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        Notice notice = Notice.builder()
                .user(user)
                .title(request.getTitle())
                .content(request.getContent())
                .isPinned(request.getIsPinned())
                .build();

        notice = noticeRepository.save(notice);

        List<NoticeAttachment> attachments = saveAttachments(notice, request.getAttachments());

        return NoticeResponse.from(notice, attachments);
    }

    public ResponseDTO<NoticeListItemResponse> getNotices(int page, int size, String sort) {
        Sort ordering = "views".equals(sort)
                ? Sort.by(Sort.Order.desc("isPinned"), Sort.Order.desc("viewCount"))
                : Sort.by(Sort.Order.desc("isPinned"), Sort.Order.desc("createdAt"));
        Pageable pageable = PageRequest.of(Math.max(0, page - 1), Math.max(1, size), ordering);
        Page<Notice> result = noticeRepository.findAll(pageable);

        List<NoticeListItemResponse> dataList = result.getContent().stream()
                .map(NoticeListItemResponse::from)
                .toList();
        int total = (int) result.getTotalElements();

        return ResponseDTO.<NoticeListItemResponse>builder()
                .dataList(dataList)
                .pageInfo(PageInfo.of(page, size, total, 10))
                .build();
    }

    @Transactional
    public NoticeResponse getNotice(Long noticeId) {
        Notice notice = noticeRepository.findById(noticeId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        notice.incrementViewCount();

        List<NoticeAttachment> attachments = attachmentRepository.findAllByNoticeId(noticeId);

        return NoticeResponse.from(notice, attachments);
    }

    public NoticeAdminResponse getNoticeForAdmin(Long noticeId) {
        List<NoticeRepository.AdminEditRow> rows = noticeRepository.findAdminEditRowsById(noticeId);
        if (rows.isEmpty()) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND);
        }

        NoticeRepository.AdminEditRow notice = rows.get(0);
        List<NoticeAttachmentResponse> attachments = rows.stream()
                .filter(row -> row.getAttachmentId() != null)
                .map(row -> new NoticeAttachmentResponse(
                        row.getAttachmentId(),
                        row.getAttachmentOriginalName(),
                        row.getAttachmentFileSize()))
                .toList();
        return new NoticeAdminResponse(
                notice.getTitle(),
                notice.getContent(),
                notice.getIsPinned(),
                attachments);
    }

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public NoticeResponse updateNotice(Long noticeId, NoticeUpdateRequest request,
                                       CustomUserDetails userDetails) {
        Notice notice = noticeRepository.findById(noticeId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        validateNoticeOwnership(notice, userDetails);
        requireEditablePolicyNotice(noticeId);
        notice.update(request.getTitle(), request.getContent(), request.getIsPinned());

        // Delete specified attachments
        if (request.getDeleteAttachmentIds() != null && !request.getDeleteAttachmentIds().isEmpty()) {
            List<NoticeAttachment> toDelete = attachmentRepository.findAllByNoticeId(noticeId).stream()
                    .filter(a -> request.getDeleteAttachmentIds().contains(a.getId()))
                    .toList();
            storageMutationCoordinator.deleteAfterCommit(
                    StorageDomain.NOTICE,
                    StorageRoot.PRIVATE,
                    toDelete.stream().map(NoticeAttachment::getFilePath).toList());
            for (NoticeAttachment attachment : toDelete) {
                attachmentRepository.delete(attachment);
            }
        }

        // Add new attachments
        saveAttachments(notice, request.getNewAttachments());

        List<NoticeAttachment> attachments = attachmentRepository.findAllByNoticeId(noticeId);

        return NoticeResponse.from(notice, attachments);
    }

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public void deleteNotice(Long noticeId, CustomUserDetails userDetails) {
        Notice notice = noticeRepository.findById(noticeId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        validateNoticeOwnership(notice, userDetails);

        requireEditablePolicyNotice(noticeId);
        // Delete attachment files from storage + DB before notice
        List<NoticeAttachment> attachments = attachmentRepository.findAllByNoticeId(noticeId);
        storageMutationCoordinator.deleteAfterCommit(
                StorageDomain.NOTICE,
                StorageRoot.PRIVATE,
                attachments.stream().map(NoticeAttachment::getFilePath).toList());
        attachmentRepository.deleteAllByNotice(notice);

        noticeRepository.delete(notice);
    }

    // ── Attachment download ──────────────────────────────────────────────────

    public Resource downloadAttachment(Long noticeId, Long attachmentId) {
        // Verify notice exists
        noticeRepository.findById(noticeId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        NoticeAttachment attachment = attachmentRepository.findByIdAndNoticeId(attachmentId, noticeId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        return storageService.loadAsResource(StorageRoot.PRIVATE, attachment.getFilePath());
    }

    // ── helpers ──────────────────────────────────────────────────────────────

    private void requireEditablePolicyNotice(Long noticeId) {
        if (noticeRepository.countPublishedPoliciesInEffectWindow(noticeId,
                java.time.LocalDate.now(java.time.ZoneId.of("Asia/Seoul"))) > 0) {
            throw new org.springframework.web.server.ResponseStatusException(org.springframework.http.HttpStatus.CONFLICT,
                    "시행일까지 게시해야 하는 정책 변경 공지입니다.");
        }
    }

    private void validateNoticeOwnership(Notice notice, CustomUserDetails userDetails) {
        if (userDetails.getRole() == UserRole.ADMIN) {
            return;
        }
        if (!notice.getUser().getId().equals(userDetails.getId())) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
    }

    private List<NoticeAttachment> saveAttachments(Notice notice, List<MultipartFile> files) {
        if (files == null || files.isEmpty()) return List.of();

        List<MultipartFile> nonEmptyFiles = files.stream()
                .filter(file -> file != null && !file.isEmpty())
                .toList();
        List<String> storedPaths = storageMutationCoordinator.storeAll(
                StorageDomain.NOTICE,
                StorageRoot.PRIVATE,
                nonEmptyFiles,
                "notices/attachments");
        List<NoticeAttachment> attachments = new ArrayList<>();
        for (int index = 0; index < nonEmptyFiles.size(); index++) {
            MultipartFile file = nonEmptyFiles.get(index);
            NoticeAttachment attachment = NoticeAttachment.builder()
                    .notice(notice)
                    .originalName(file.getOriginalFilename())
                    .filePath(storedPaths.get(index))
                    .fileSize(file.getSize())
                    .build();
            attachments.add(attachmentRepository.save(attachment));
        }
        return attachments;
    }
}
