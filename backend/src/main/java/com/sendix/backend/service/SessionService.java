
package com.sendix.backend.service;

import com.sendix.backend.entity.AnonymousSession;
import com.sendix.backend.repository.AnonymousSessionRepository;

import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.security.MessageDigest;
import java.security.SecureRandom;
import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.time.Instant;
import java.util.HexFormat;
import java.util.Optional;
import java.util.UUID;

@Service
public class SessionService {

    private static final Duration SESSION_DURATION =
            Duration.ofHours(24);

    private final AnonymousSessionRepository repository;
    private final SecureRandom random = new SecureRandom();

    public SessionService(AnonymousSessionRepository repository) {
        this.repository = repository;
    }

    public record CreatedSession(
            UUID id,
            String token,
            Instant expiresAt
    ) {}

    @Transactional
    public CreatedSession createSession() {

        byte[] bytes = new byte[32];
        random.nextBytes(bytes);

        String token = HexFormat.of().formatHex(bytes);
        String tokenHash = hashToken(token);

        Instant expiresAt = Instant.now()
                .plus(SESSION_DURATION);

        AnonymousSession session =
                new AnonymousSession(tokenHash, expiresAt);

        AnonymousSession saved = repository.save(session);

        return new CreatedSession(
                saved.getId(),
                token,
                saved.getExpiresAt()
        );
    }

    @Transactional(readOnly = true)
    public Optional<AnonymousSession> findValidSession(String token) {

        if (token == null || token.isBlank()) {
            return Optional.empty();
        }

        String tokenHash = hashToken(token);

        return repository.findByTokenHash(tokenHash)
                .filter(session -> !session.isExpired());
    }

    private String hashToken(String token) {
        try {
            MessageDigest digest =
                    MessageDigest.getInstance("SHA-256");

            byte[] hash = digest.digest(
                    token.getBytes(StandardCharsets.UTF_8)
            );

            return HexFormat.of().formatHex(hash);

        } catch (java.security.NoSuchAlgorithmException e) {
            throw new IllegalStateException("SHA-256 unavailable", e);
        }
    }
}
