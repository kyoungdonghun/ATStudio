package com.atstudio.atstudio.config;

import com.atstudio.atstudio.dto.notice.NoticeCreateRequest;
import com.atstudio.atstudio.dto.notice.NoticeUpdateRequest;
import com.atstudio.atstudio.dto.question.QuestionCreateRequest;
import com.atstudio.atstudio.service.NoticeService;
import com.atstudio.atstudio.service.QuestionService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.function.Executable;
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.util.Collections;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class IntegratedAttachmentPolicyTest {
    private final JdbcTemplate db = mock(JdbcTemplate.class);

    private <T> T guarded(T target, Class<T> service) {
        var factory = new ProxyFactory(target);
        factory.setProxyTargetClass(true);
        factory.addAdvisor(IntegratedAttachmentPolicy.advisor(() -> db));
        return service.cast(factory.getProxy());
    }

    private static MultipartFile file(long size) {
        var part = mock(MultipartFile.class);
        when(part.getSize()).thenReturn(size);
        return part;
    }

    private static void tooLarge(Executable request) {
        assertEquals(413, assertThrows(ResponseStatusException.class, request).getStatusCode().value());
    }

    @Test void bothCreateRequestsLimitFilesBeforeAnyStorageOperation() {
        var notices = mock(NoticeService.class);
        var questions = mock(QuestionService.class);
        var noticeApi = guarded(notices, NoticeService.class);
        var questionApi = guarded(questions, QuestionService.class);
        var notice = new NoticeCreateRequest();
        var question = new QuestionCreateRequest();
        var limit = file(20L << 20);
        for (var uploads : List.of(Collections.nCopies(6, limit), List.of(file((20L << 20) + 1)))) {
            notice.setAttachments(uploads);
            question.setAttachments(uploads);
            tooLarge(() -> noticeApi.createNotice(notice, null));
            tooLarge(() -> questionApi.createQuestion(question, null));
        }
        verifyNoInteractions(notices, questions, db);
        notice.setAttachments(Collections.nCopies(5, limit));
        question.setAttachments(Collections.nCopies(5, limit));
        noticeApi.createNotice(notice, null);
        questionApi.createQuestion(question, null);
        verify(notices).createNotice(notice, null);
        verify(questions).createQuestion(question, null);
    }

    @Test void replacementsCountOnlyRealRetainedRowsOnce() {
        var notices = mock(NoticeService.class);
        var api = guarded(notices, NoticeService.class);
        var edit = new NoticeUpdateRequest();
        when(db.queryForList("SELECT id FROM notice_attachments WHERE notice_id=?", Long.class, 7L))
                .thenReturn(List.of(1L,2L,3L,4L,5L));
        edit.setNewAttachments(List.of(file(1)));
        edit.setDeleteAttachmentIds(List.of(99L));
        tooLarge(() -> api.updateNotice(7L, edit, null));
        edit.setDeleteAttachmentIds(List.of(1L,1L));
        edit.setNewAttachments(List.of(file(1),file(2)));
        tooLarge(() -> api.updateNotice(7L, edit, null));
        edit.setNewAttachments(List.of(file((20L << 20) + 1)));
        tooLarge(() -> api.updateNotice(7L, edit, null));
        verifyNoInteractions(notices);
        edit.setNewAttachments(List.of(file(20L << 20)));
        api.updateNotice(7L, edit, null);
        verify(notices).updateNotice(7L, edit, null);
    }
}
