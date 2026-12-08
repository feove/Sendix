package com.sendix.backend.service;

import com.sendix.backend.entity.Transfer;
import com.sendix.backend.model.TransferStatus;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Component;

import java.time.Duration;
import java.time.Instant;

@Component
public class RetentionPolicy {
    private final Duration available;
    private final Duration abandoned;
    private final Duration pairing;
    private final Duration uploading;

    public RetentionPolicy(
            @Value("${sendix.retention.available-seconds:86400}") long availableSeconds,
            @Value("${sendix.retention.abandoned-seconds:300}") long abandonedSeconds,
            @Value("${sendix.retention.paired-seconds:600}") long pairedSeconds,
            @Value("${sendix.retention.uploading-seconds:1800}") long uploadingSeconds) {
        if (availableSeconds < 1 || abandonedSeconds < 1 || pairedSeconds < 1 || uploadingSeconds < 1) {
            throw new IllegalArgumentException("Retention periods must be positive");
        }
        available = Duration.ofSeconds(availableSeconds);
        abandoned = Duration.ofSeconds(abandonedSeconds);
        pairing = Duration.ofSeconds(pairedSeconds);
        uploading = Duration.ofSeconds(uploadingSeconds);
    }

    public Duration available() {
        return available;
    }

    public Duration abandoned() {
        return abandoned;
    }

    public Duration pairing() {
        return pairing;
    }

    public Duration uploading() {
        return uploading;
    }

    public boolean isExpired(Transfer transfer) {
        TransferStatus status = transfer.getStatus();
        Instant expiresAt;
        if (status == TransferStatus.AVAILABLE) {
            if (transfer.getCompletedAt() == null)
                return true;
            expiresAt = transfer.getCompletedAt().plus(available);
        } else if (status == TransferStatus.WAITING_FOR_CONFIRMATION) {
            expiresAt = transfer.getCreatedAt().plus(pairing);
        } else if (status == TransferStatus.TRANSFERRING) {
            expiresAt = transfer.getCreatedAt().plus(uploading);
        } else {
            expiresAt = transfer.getCreatedAt().plus(abandoned);
        }
        return !Instant.now().isBefore(expiresAt);
    }
}
