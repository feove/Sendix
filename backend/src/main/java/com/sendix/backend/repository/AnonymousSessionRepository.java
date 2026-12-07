
package com.sendix.backend.repository;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.sendix.backend.entity.AnonymousSession;

public interface AnonymousSessionRepository
        extends JpaRepository<AnonymousSession, UUID> {

    Optional<AnonymousSession> findByTokenHash(String tokenHash);
}
