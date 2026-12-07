
package com.sendix.backend;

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
import com.sendix.backend.repository.AnonymousSessionRepository;

@SpringBootTest
@Transactional
class AnonymousSessionRepositoryTests {

        @Autowired
        private AnonymousSessionRepository repository;

        @Test
        void shouldSaveAndFindAnonymousSession() {

                // Fixed dummy hash for this test only
                String tokenHash = "a".repeat(64);

                Instant expiration = Instant.now()
                                .plus(1, ChronoUnit.HOURS);

                // Create a Java object
                AnonymousSession session = new AnonymousSession(tokenHash, expiration);

                // Save to PostgreSQL
                AnonymousSession saved = repository.saveAndFlush(session);

                // Retrieve from PostgreSQL
                AnonymousSession found = repository
                                .findByTokenHash(tokenHash)
                                .orElseThrow();

                // Verify the result
                assertNotNull(saved.getId());
                assertEquals(saved.getId(), found.getId());
                assertEquals(tokenHash, found.getTokenHash());
                assertFalse(found.isExpired());

                System.out.println("Session ID: " + saved.getId());
                System.out.println("Session successfully saved and found!");
        }
}
