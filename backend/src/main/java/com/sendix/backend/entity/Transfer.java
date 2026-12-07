
package com.sendix.backend.entity;

import com.sendix.backend.model.TransferStatus;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "transfers")
public class Transfer {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "sender_session_id", nullable = false)
    private UUID senderSessionId;

    @Column(name = "pairing_code", nullable = false, length = 8)
    private String pairingCode;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 32)
    private TransferStatus status;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    @Column(name = "code_expires_at", nullable = false)
    private Instant codeExpiresAt;

    protected Transfer() {
    }

    public Transfer(
            UUID senderSessionId,
            String pairingCode,
            Instant codeExpiresAt
    ) {
        this.senderSessionId = senderSessionId;
        this.pairingCode = pairingCode;
        this.status = TransferStatus.WAITING_FOR_RECEIVER;
        this.createdAt = Instant.now();
        this.codeExpiresAt = codeExpiresAt;
    }

    public UUID getId() {
        return id;
    }

    public UUID getSenderSessionId() {
        return senderSessionId;
    }

    public String getPairingCode() {
        return pairingCode;
    }

    public TransferStatus getStatus() {
        return status;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }

    public Instant getCodeExpiresAt() {
        return codeExpiresAt;
    }

    public boolean isCodeExpired() {
        return !Instant.now().isBefore(codeExpiresAt);
    }
}
