
package com.sendix.backend.repository;

import com.sendix.backend.entity.Transfer;
import org.springframework.data.jpa.repository.JpaRepository;

import java.time.Instant;
import java.util.UUID;

public interface TransferRepository
        extends JpaRepository<Transfer, UUID> {

    boolean existsByPairingCodeAndCodeExpiresAtAfter(
            String pairingCode,
            Instant now
    );
}
