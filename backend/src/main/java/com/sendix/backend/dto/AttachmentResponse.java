package com.sendix.backend.dto;

import java.util.UUID;

public record AttachmentResponse(
                UUID id,
                String filename,
                String mediaType,
                long sizeBytes) {
}
