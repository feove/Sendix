
package com.sendix.backend.service;

import com.sendix.backend.entity.Transfer;
import com.sendix.backend.model.TransferStatus;
import com.sendix.backend.repository.TransferRepository;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

@Service
public class TransferService {

    private static final String HEX = "0123456789ABCDEF";
    private static final Duration CODE_DURATION =
            Duration.ofSeconds(60);

    private final TransferRepository repository;
    private final SessionService sessionService;
    private final SecureRandom random = new SecureRandom();
    private final int codeLength;

    public TransferService(
            TransferRepository repository,
            SessionService sessionService,
            @Value("${sendix.transfer.code-length:2}") int codeLength
    ) {
        if (codeLength < 2 || codeLength > 8) {
            throw new IllegalArgumentException(
                    "Pairing code length must be between 2 and 8"
            );
        }

        this.repository = repository;
        this.sessionService = sessionService;
        this.codeLength = codeLength;
    }

    public record TransferResponse(
            UUID id,
            String code,
            TransferStatus status,
            Instant expiresAt
    ) {}

    @Transactional
    public TransferResponse createTransfer(String sessionToken) {

        var session = sessionService
                .findValidSession(sessionToken)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.UNAUTHORIZED,
                        "Invalid or expired session"
                ));

        Instant now = Instant.now();
        Instant expiration = now.plus(CODE_DURATION);

        String code = generateAvailableCode(now);

        Transfer transfer = new Transfer(
                session.getId(),
                code,
                expiration
        );

        Transfer saved = repository.save(transfer);

        return toResponse(saved);
    }

    @Transactional(readOnly = true)
    public TransferResponse getTransfer(
            UUID transferId,
            String sessionToken
    ) {
        var session = sessionService
                .findValidSession(sessionToken)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.UNAUTHORIZED,
                        "Invalid or expired session"
                ));

        Transfer transfer = repository.findById(transferId)
                .orElseThrow(() -> new ResponseStatusException(
                        HttpStatus.NOT_FOUND,
                        "Transfer not found"
                ));

        if (!transfer.getSenderSessionId().equals(session.getId())) {
            throw new ResponseStatusException(
                    HttpStatus.NOT_FOUND,
                    "Transfer not found"
            );
        }

        return toResponse(transfer);
    }

    private String generateAvailableCode(Instant now) {
        for (int attempt = 0; attempt < 100; attempt++) {

            StringBuilder builder = new StringBuilder(codeLength);

            for (int i = 0; i < codeLength; i++) {
                builder.append(
                        HEX.charAt(random.nextInt(HEX.length()))
                );
            }

            String code = builder.toString();

            if (!repository.existsByPairingCodeAndCodeExpiresAtAfter(
                    code, now
            )) {
                return code;
            }
        }

        throw new ResponseStatusException(
                HttpStatus.SERVICE_UNAVAILABLE,
                "No pairing code currently available"
        );
    }

    private TransferResponse toResponse(Transfer transfer) {

        boolean expired = transfer.isCodeExpired();

        return new TransferResponse(
                transfer.getId(),
                expired ? null : transfer.getPairingCode(),
                expired
                        ? TransferStatus.EXPIRED
                        : transfer.getStatus(),
                transfer.getCodeExpiresAt()
        );
    }
}
