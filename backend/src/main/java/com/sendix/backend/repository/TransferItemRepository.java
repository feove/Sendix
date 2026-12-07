
package com.sendix.backend.repository;

import java.util.Optional;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.sendix.backend.entity.TransferItem;

public interface TransferItemRepository
        extends JpaRepository<TransferItem, UUID> {

    Optional<TransferItem> findByTransferId(UUID transferId);
}
