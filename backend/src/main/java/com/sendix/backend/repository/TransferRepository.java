
package com.sendix.backend.repository;

import com.sendix.backend.entity.Transfer;
import org.springframework.data.jpa.repository.JpaRepository;
import com.sendix.backend.model.TransferStatus;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import jakarta.persistence.LockModeType;
import java.util.Optional;

import java.time.Instant;
import java.util.UUID;

public interface TransferRepository
                extends JpaRepository<Transfer, UUID> {

        boolean existsByPairingCodeAndCodeExpiresAtAfter(
                        String pairingCode,
                        Instant now);

        @Lock(LockModeType.PESSIMISTIC_WRITE)
        Optional<Transfer> findByPairingCodeAndStatusAndCodeExpiresAtAfter(
                        String pairingCode,
                        TransferStatus status,
                        Instant now);

        @Lock(LockModeType.PESSIMISTIC_WRITE)

        @Query("SELECT t FROM Transfer t WHERE t.id = :id")

        Optional<Transfer> findByIdForUpdate(@Param("id") UUID id);

        @Modifying
        @Query("""
                        UPDATE Transfer t
                        SET t.status = :expired
                        WHERE t.status = :waiting
                        AND t.codeExpiresAt <= :now
                        """)
        int expireOldCodes(
                        @Param("waiting") TransferStatus waiting,
                        @Param("expired") TransferStatus expired,
                        @Param("now") Instant now);

}
