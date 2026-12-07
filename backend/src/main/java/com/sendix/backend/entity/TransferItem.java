
package com.sendix.backend.entity;

import java.time.Instant;
import java.util.UUID;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

@Entity
@Table(name = "transfer_items")
public class TransferItem {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "transfer_id", nullable = false, unique = true)
    private UUID transferId;

    @Column(name = "item_type", nullable = false, length = 16)
    private String itemType;

    @Column(name = "text_content", nullable = false, columnDefinition = "TEXT")
    private String textContent;

    @Column(name = "created_at", nullable = false)
    private Instant createdAt;

    protected TransferItem() {
    }

    public TransferItem(UUID transferId, String textContent) {
        this.transferId = transferId;
        this.itemType = "TEXT";
        this.textContent = textContent;
        this.createdAt = Instant.now();
    }

    public UUID getId() {
        return id;
    }

    public UUID getTransferId() {
        return transferId;
    }

    public String getItemType() {
        return itemType;
    }

    public String getTextContent() {
        return textContent;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
