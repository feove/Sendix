package com.sendix.backend.entity;

import jakarta.persistence.*;
import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "transfer_items")
public class TransferItem {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @Column(name = "transfer_id", nullable = false)
    private UUID transferId;

    @Column(name = "item_type", nullable = false, length = 16)
    private String itemType;

    @Column(name = "text_content", columnDefinition = "TEXT")
    private String textContent;

    @Column(name = "code_title", length = 120)
    private String codeTitle;

    @Column(name = "code_language", length = 24)
    private String codeLanguage;

    @Column(name = "original_filename", length = 255)
    private String originalFilename;

    @Column(name = "media_type", length = 100)
    private String mediaType;

    @Column(name = "storage_key", length = 80)
    private String storageKey;

    @Column(name = "size_bytes")
    private Long sizeBytes;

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

    public static TransferItem file(
            UUID transferId,
            String originalFilename,
            String mediaType,
            String storageKey,
            long sizeBytes) {
        TransferItem item = new TransferItem();
        item.transferId = transferId;
        item.itemType = "FILE";
        item.originalFilename = originalFilename;
        item.mediaType = mediaType;
        item.storageKey = storageKey;
        item.sizeBytes = sizeBytes;
        item.createdAt = Instant.now();
        return item;
    }

        public static TransferItem code(UUID transferId, String title, String language, String source) {
        TransferItem item = new TransferItem();
        item.transferId = transferId;
        item.itemType = "CODE";
        item.codeTitle = title;
        item.codeLanguage = language;
        item.textContent = source;
        item.createdAt = Instant.now();
        return item;
    }

    public String getCodeTitle() { return codeTitle; }
    public String getCodeLanguage() { return codeLanguage; }
    public UUID getId() { return id; }

    public UUID getTransferId() {
        return transferId;
    }

    public String getItemType() {
        return itemType;
    }

    public String getTextContent() {
        return textContent;
    }

    public String getOriginalFilename() {
        return originalFilename;
    }

    public String getMediaType() {
        return mediaType;
    }

    public String getStorageKey() {
        return storageKey;
    }

    public Long getSizeBytes() {
        return sizeBytes;
    }

    public Instant getCreatedAt() {
        return createdAt;
    }
}
