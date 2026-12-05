
package com.sendix.backend.repository;

import com.sendix.backend.entity.AnonymousSession;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;
import java.util.UUID;

public interface AnonymousSessionRepository
        extends JpaRepository<AnonymousSession, UUID> {

    Optional<AnonymousSession> findByTokenHash(String tokenHash);
}
