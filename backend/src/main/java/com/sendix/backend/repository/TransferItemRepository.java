
package com.sendix.backend.repository;

import java.util.List;
import java.util.UUID;

import org.springframework.data.jpa.repository.JpaRepository;

import com.sendix.backend.entity.TransferItem;

public interface TransferItemRepository
        extends JpaRepository<TransferItem, UUID> {

    List<TransferItem> findAllByTransferIdOrderByCreatedAtAscIdAsc(
            UUID transferId);
}
