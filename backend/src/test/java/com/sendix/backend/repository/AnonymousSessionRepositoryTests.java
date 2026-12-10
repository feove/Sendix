package com.sendix.backend.repository;

import java.time.Instant;
import java.time.temporal.ChronoUnit;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

import com.sendix.backend.entity.AnonymousSession;

@SpringBootTest
@Transactional
class AnonymousSessionRepositoryTests {

    @Autowired
    private AnonymousSessionRepository repository;

    @Test
    void shouldSaveAndFindAnonymousSession() {
        String tokenHash = "a".repeat(64);
        Instant expiration = Instant.now().plus(1, ChronoUnit.HOURS);
        AnonymousSession session = new AnonymousSession(tokenHash, expiration);

        AnonymousSession saved = repository.saveAndFlush(session);

        AnonymousSession found = repository.findByTokenHash(tokenHash).orElseThrow();

        assertNotNull(saved.getId());
        assertEquals(saved.getId(), found.getId());
        assertEquals(tokenHash, found.getTokenHash());
        assertFalse(found.isExpired());
    }
}
