package com.atstudio.atstudio.config;

import com.atstudio.atstudio.dto.notice.NoticeCreateRequest;
import com.atstudio.atstudio.dto.notice.NoticeUpdateRequest;
import com.atstudio.atstudio.dto.question.QuestionCreateRequest;
import com.atstudio.atstudio.service.NoticeService;
import com.atstudio.atstudio.service.QuestionService;
import org.aopalliance.intercept.MethodInterceptor;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.aop.support.StaticMethodMatcherPointcut;
import org.springframework.core.Ordered;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.lang.reflect.Method;
import java.util.List;
import java.util.function.Supplier;

import static com.atstudio.atstudio.common.validation.ValidationConstants.ATTACHMENT_MAX_COUNT;
import static com.atstudio.atstudio.common.validation.ValidationConstants.ATTACHMENT_MAX_SIZE_BYTES;

/** Validate the actual bound files before any storage operation in the single-process rehearsal. */
final class IntegratedAttachmentPolicy {
    private IntegratedAttachmentPolicy() {}

    static DefaultPointcutAdvisor advisor(Supplier<JdbcTemplate> database) {
        var pointcut = new StaticMethodMatcherPointcut() {
            @Override public boolean matches(Method method, Class<?> type) {
                return (QuestionService.class.isAssignableFrom(type) && method.getName().equals("createQuestion"))
                        || (NoticeService.class.isAssignableFrom(type)
                        && (method.getName().equals("createNotice") || method.getName().equals("updateNotice")));
            }
        };
        Object noticeEdits = new Object();
        MethodInterceptor limit = invocation -> {
            var args = invocation.getArguments();
            if (args[0] instanceof QuestionCreateRequest question) {
                check(question.getAttachments(), 0);
            } else if (args[0] instanceof NoticeCreateRequest notice) {
                check(notice.getAttachments(), 0);
            } else if (args[0] instanceof Long id && args[1] instanceof NoticeUpdateRequest edit) {
                // This advisor wraps the service transaction. Concurrent edits cannot both
                // consume the same last slot in the isolated process.
                synchronized (noticeEdits) {
                    var removed = edit.getDeleteAttachmentIds();
                    var retained = database.get().queryForList(
                            "SELECT id FROM notice_attachments WHERE notice_id=?", Long.class, id).stream()
                            .filter(existing -> removed == null || !removed.contains(existing)).count();
                    check(edit.getNewAttachments(), retained);
                    return invocation.proceed();
                }
            } else throw new IllegalStateException("Unexpected attachment operation");
            return invocation.proceed();
        };
        var advisor = new DefaultPointcutAdvisor(pointcut, limit);
        advisor.setOrder(Ordered.HIGHEST_PRECEDENCE + 30);
        return advisor;
    }

    private static void check(List<MultipartFile> files, long retained) {
        if (files == null) return;
        for (var file : files) {
            if (file == null || file.isEmpty()) continue;
            if (++retained > ATTACHMENT_MAX_COUNT || file.getSize() > ATTACHMENT_MAX_SIZE_BYTES) {
                throw new ResponseStatusException(HttpStatus.valueOf(413));
            }
        }
    }
}
