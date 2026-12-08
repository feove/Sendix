package com.sendix.backend.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.io.IOException;
import java.sql.Timestamp;
import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Service
public class ExpirationCleanupService {
    private static final Logger log = LoggerFactory.getLogger(ExpirationCleanupService.class);
    private final JdbcTemplate jdbc;
    private final FileStorageService files;
    private final RetentionPolicy policy;

    public ExpirationCleanupService(JdbcTemplate jdbc, FileStorageService files, RetentionPolicy policy) {
        this.jdbc = jdbc;
        this.files = files;
        this.policy = policy;
    }

    @Scheduled(fixedDelayString = "${sendix.cleanup.interval-ms:60000}")
    @Transactional
    public void cleanup() {
        Instant now = Instant.now();
        Instant availableCutoff = now.minus(policy.available());
        Instant abandonedCutoff = now.minus(policy.abandoned());
        Instant pairedCutoff = now.minus(policy.pairing());
        Instant uploadingCutoff = now.minus(policy.uploading());

        // Lock the selected transfers so concurrent uploads cannot update them while
        // deleting.
        List<UUID> expired = jdbc.query("""
                SELECT id FROM transfers
                WHERE (status = 'AVAILABLE' AND (completed_at IS NULL OR completed_at <= ?))
                   OR (status IN ('WAITING_FOR_RECEIVER', 'EXPIRED', 'CANCELLED') AND created_at <= ?)
                   OR (status = 'WAITING_FOR_CONFIRMATION' AND created_at <= ?)
                   OR (status = 'TRANSFERRING' AND created_at <= ?)
                ORDER BY created_at
                LIMIT 100
                FOR UPDATE SKIP LOCKED
                """, (rs, rowNum) -> rs.getObject("id", UUID.class),
                Timestamp.from(availableCutoff), Timestamp.from(abandonedCutoff),
                Timestamp.from(pairedCutoff), Timestamp.from(uploadingCutoff));

        List<String> keys = new ArrayList<>();
        for (UUID id : expired) {
            keys.addAll(jdbc.query(
                    "SELECT storage_key FROM transfer_items WHERE transfer_id = ? AND storage_key IS NOT NULL",
                    (rs, n) -> rs.getString(1), id));
            jdbc.update("DELETE FROM transfer_items WHERE transfer_id = ?", id);
            jdbc.update("DELETE FROM transfers WHERE id = ?", id);
        }

        // Expired sessions that are still referenced by live transfers must not be
        // removed.
        int sessionsDeleted = jdbc.update("""
                DELETE FROM anonymous_sessions s
                WHERE s.expires_at <= ?
                  AND NOT EXISTS (SELECT 1 FROM transfers t WHERE t.sender_session_id = s.id)
                  AND NOT EXISTS (SELECT 1 FROM transfers t WHERE t.receiver_session_id = s.id)
                """, Timestamp.from(now));

        if (!keys.isEmpty()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    for (String key : keys) {
                        try {
                            files.delete(key);
                        } catch (IOException | IllegalArgumentException e) {
                            log.warn("Unable to delete stored attachment {} (orphan sweep can retry)", key, e);
                        }
                    }
                }
            });
        }
        if (!expired.isEmpty() || sessionsDeleted > 0) {
            log.info("Expired transfers deleted: {}; expired sessions deleted: {}",
                    expired.size(), sessionsDeleted);
        }
    }

    // Retry deletion of unreferenced files, including files left behind by a failed
    // upload.
    // Ten-minute grace period avoids deleting files whose upload transaction is
    // still committing.
    @Scheduled(fixedDelayString = "${sendix.cleanup.orphan-interval-ms:600000}")
    public void sweepOrphanFiles() {
        try {
            var live = new java.util.HashSet<>(jdbc.query(
                    "SELECT storage_key FROM transfer_items WHERE storage_key IS NOT NULL",
                    (rs, i) -> rs.getString(1)));
            files.deleteOrphans(live, Duration.ofMinutes(10));
        } catch (Exception e) {
            log.warn("Attachment orphan sweep failed", e);
        }
    }
}
