
package com.sendix.backend.entity;

import java.time.Instant;
import java.util.UUID;

import com.sendix.backend.model.TransferStatus;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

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

    @Column(name = "pairing_code", nullable = false, length = 8)
    private String pairingCode;

    @Column(name = "sender_confirmed", nullable = false)
    private boolean senderConfirmed = false;

    @Column(name = "receiver_confirmed", nullable = false)
    private boolean receiverConfirmed = false;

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
            Instant codeExpiresAt) {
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

    public UUID getReceiverSessionId() {
        return receiverSessionId;
    }

    public boolean isSenderConfirmed() {
        return senderConfirmed;
    }

    public boolean isReceiverConfirmed() {
        return receiverConfirmed;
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
        if (senderConfirmed && receiverConfirmed) {
            this.status = TransferStatus.TRANSFERRING;
        }
    }

    public void markAvailable() {
        if (this.status != TransferStatus.TRANSFERRING) {
            throw new IllegalStateException(
                    "Transfer is not ready to receive content");
        }

        this.status = TransferStatus.AVAILABLE;
    }

    public void pairWith(UUID receiverSessionId) {

        if (this.receiverSessionId != null) {
            throw new IllegalStateException("Transfer already paired");
        }

        this.receiverSessionId = receiverSessionId;
        this.status = TransferStatus.WAITING_FOR_CONFIRMATION;
    }

    public boolean isCodeExpired() {
        return !Instant.now().isBefore(codeExpiresAt);
    }
}
