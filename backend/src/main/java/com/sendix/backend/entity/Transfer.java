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

    @Column(name = "receiver_session_id")
    private UUID receiverSessionId;

    @Column(name = "sender_session_id", nullable = false)
    private UUID senderSessionId;

    @Column(name = "pairing_code", nullable = false, length = 64)
    private String pairingCode;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false, length = 32)
    private TransferStatus status;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    @Column(name = "code_expires_at", nullable = false)
    private Instant codeExpiresAt;

    @Column(name = "completed_at")
    private Instant completedAt;

    @Column(name = "sender_confirmed", nullable = false)
    private boolean senderConfirmed;

    @Column(name = "receiver_confirmed", nullable = false)
    private boolean receiverConfirmed;

    @Column(name = "verification_code_verified", nullable = false)
    private boolean verificationCodeVerified;

    protected Transfer() {
    }

    public Transfer(UUID senderSessionId, String pairingCode, Instant codeExpiresAt) {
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

    public UUID getReceiverSessionId() {
        return receiverSessionId;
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

    public Instant getCompletedAt() {
        return completedAt;
    }

    public boolean isSenderConfirmed() {
        return senderConfirmed;
    }

        public boolean isReceiverConfirmed() { return receiverConfirmed; }
    public boolean isVerificationCodeVerified() { return verificationCodeVerified; }

    public boolean isCodeExpired() {
        return !Instant.now().isBefore(codeExpiresAt);
    }

    public void pairWith(UUID receiverSessionId) {
        if (this.receiverSessionId != null || status != TransferStatus.WAITING_FOR_RECEIVER) {
            throw new IllegalStateException("Transfer cannot be paired");
        }
        this.receiverSessionId = receiverSessionId;
        // The second stage starts only after a receiver successfully draws the pattern.
        this.codeExpiresAt = Instant.now().plusSeconds(60);
        this.verificationCodeVerified = false;
        this.status = TransferStatus.WAITING_FOR_CONFIRMATION;
    }

    public void markVerificationCodeVerified() {
        if (status != TransferStatus.WAITING_FOR_CONFIRMATION || verificationCodeVerified) {
            throw new IllegalStateException("Verification is not pending");
        }
        verificationCodeVerified = true;
    }

    public void confirmSender() {
        this.senderConfirmed = true;
        updateConfirmationStatus();
    }

    public void confirmReceiver() {
        this.receiverConfirmed = true;
        updateConfirmationStatus();
    }

    private void updateConfirmationStatus() {
        if (senderConfirmed && receiverConfirmed)
            this.status = TransferStatus.TRANSFERRING;
    }

    public void markAvailable() {
        if (status != TransferStatus.TRANSFERRING) {
            throw new IllegalStateException("Transfer not ready for completion");
        }
        this.status = TransferStatus.AVAILABLE;
        this.completedAt = Instant.now();
    }
}
