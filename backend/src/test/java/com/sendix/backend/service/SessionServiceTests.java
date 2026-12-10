package com.sendix.backend.service;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.transaction.annotation.Transactional;

import com.sendix.backend.repository.AnonymousSessionRepository;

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

        var stored = repository.findById(created.id())
                .orElseThrow();

        assertNotEquals(created.token(), stored.getTokenHash());

        var found = sessionService.findValidSession(created.token());

        assertTrue(found.isPresent());
        assertEquals(created.id(), found.orElseThrow().getId());

        assertTrue(sessionService.findValidSession("wrong-token").isEmpty());
    }
}
