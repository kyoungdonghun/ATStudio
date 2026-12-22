package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.EmailVerificationToken;
import com.atstudio.atstudio.entity.User;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface EmailVerificationTokenRepository extends JpaRepository<EmailVerificationToken, Long> {

    Optional<EmailVerificationToken> findByToken(String token);

    @Query("SELECT t.user.id FROM EmailVerificationToken t WHERE t.token = :token")
    Optional<Long> findUserIdByToken(@Param("token") String token);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT t FROM EmailVerificationToken t WHERE t.token = :token AND t.user.id = :userId")
    Optional<EmailVerificationToken> findByTokenForUpdate(
            @Param("token") String token, @Param("userId") Long userId);

    Optional<EmailVerificationToken> findFirstByUserOrderByCreatedAtDesc(User user);

    void deleteAllByUser(User user);

    void deleteAllByUserAndIdNot(User user, Long retainedId);
}
