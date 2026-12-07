
package com.sendix.backend;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

import com.sendix.backend.repository.AnonymousSessionRepository;
import com.sendix.backend.service.SessionService;

@SpringBootTest
@Transactional
class SessionServiceTests {

    @Autowired
    private SessionService sessionService;

    @Autowired
    private AnonymousSessionRepository repository;

    @Test
    void shouldCreateAndValidateSession() {

        var created = sessionService.createSession();

        assertNotNull(created.id());
        assertEquals(64, created.token().length());

        // The original token must not be stored directly
        var stored = repository.findById(created.id())
                .orElseThrow();

        assertNotEquals(created.token(), stored.getTokenHash());

        // A valid token identifies the session
        var found = sessionService.findValidSession(created.token());

        assertTrue(found.isPresent());
        assertEquals(created.id(), found.get().getId());

        // An invalid token must not identify a session
        assertTrue(
                sessionService.findValidSession("wrong-token").isEmpty());

        System.out.println("SessionService test passed!");
    }
}
