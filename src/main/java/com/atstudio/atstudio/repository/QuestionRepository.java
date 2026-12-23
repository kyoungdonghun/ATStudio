package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.Question;
import com.atstudio.atstudio.entity.enums.QuestionCategory;
import com.atstudio.atstudio.entity.enums.QuestionStatus;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.jpa.repository.Lock;

import java.util.List;
import java.util.Optional;

public interface QuestionRepository extends JpaRepository<Question, Long>,
        JpaSpecificationExecutor<Question> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    List<Question> findByUser_IdAndCategoryAndStatusInOrderByIdDesc(
            Long userId, QuestionCategory category, List<QuestionStatus> statuses);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    Optional<Question> findByIdAndCategoryAndTitleAndContent(
            Long id, QuestionCategory category, String title, String content);
}
