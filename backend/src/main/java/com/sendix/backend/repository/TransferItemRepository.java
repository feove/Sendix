package com.sendix.backend.repository;

import com.sendix.backend.entity.TransferItem;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface TransferItemRepository extends JpaRepository<TransferItem, UUID> {
        List<TransferItem> findAllByTransferIdOrderByCreatedAtAscIdAsc(UUID transferId);

        Optional<TransferItem> findByIdAndTransferId(UUID id, UUID transferId);
}
