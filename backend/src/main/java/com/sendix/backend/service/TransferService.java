package com.sendix.backend.service;

import com.sendix.backend.dto.AttachmentResponse;
import com.sendix.backend.entity.Transfer;
import com.sendix.backend.entity.TransferItem;
import com.sendix.backend.model.TransferStatus;
import com.sendix.backend.repository.TransferItemRepository;
import com.sendix.backend.repository.TransferRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.CodingErrorAction;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

@Service
public class TransferService {
    private static final Duration CODE_DURATION = Duration.ofSeconds(60);
    private static final long MAX_FILE_BYTES = 10L * 1024 * 1024;
    private static final long MAX_PACKAGE_BYTES = 20L * 1024 * 1024;

    private final TransferItemRepository itemRepository;
    private final TransferRepository repository;
    private final SessionService sessionService;
    private final FileStorageService fileStorageService;
    private final RetentionPolicy retentionPolicy;
    private final SecureRandom random = new SecureRandom();
    private final byte[] patternKey;

    public TransferService(
            TransferRepository repository,
            TransferItemRepository itemRepository,
            SessionService sessionService,
            FileStorageService fileStorageService,
            RetentionPolicy retentionPolicy,
            @Value("${SENDIX_PATTERN_SECRET:}") String secret
    ) {
        this.repository = repository;
        this.itemRepository = itemRepository;
        this.sessionService = sessionService;
        this.fileStorageService = fileStorageService;
        this.retentionPolicy = retentionPolicy;
        // Local development uses an ephemeral key; production should configure a stable secret.
        if (secret == null || secret.isBlank()) {
            byte[] ephemeral = new byte[32];
            random.nextBytes(ephemeral);
            this.patternKey = ephemeral;
        } else {
            this.patternKey = secret.getBytes(StandardCharsets.UTF_8);
            if (this.patternKey.length < 16) {
                throw new IllegalArgumentException("SENDIX_PATTERN_SECRET must be at least 16 bytes");
            }
        }
    }

    public record TransferResponse(UUID id, String code, TransferStatus status,
            Instant expiresAt, boolean senderConfirmed, boolean receiverConfirmed) {
    }

    public record PairResponse(UUID transferId, TransferStatus status) {
    }

    public record ConfirmationResponse(UUID transferId, boolean senderConfirmed,
            boolean receiverConfirmed, TransferStatus status) {
    }

    public record TextItemResponse(UUID id, String text, Instant createdAt) {
    }

    public record TextPackageResponse(UUID transferId, List<TextItemResponse> items) {
    }

    public record PackageResponse(UUID transferId, TransferStatus status, int itemCount) {
    }

    public record AttachmentDownload(String filename, String mediaType, byte[] contents) {
    }

    private UUID requireSession(String token) {
        return sessionService.findValidSession(token)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED,
                        "Invalid or expired session"))
                .getId();
    }

    private Transfer requireTransferForSender(UUID id, UUID sessionId) {
        Transfer t = repository.findByIdForUpdate(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (!t.getSenderSessionId().equals(sessionId)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
        requireNotExpired(t);
        return t;
    }

    private Transfer requireTransferForReceiver(UUID id, UUID sessionId) {
        Transfer t = repository.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (!sessionId.equals(t.getReceiverSessionId())) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
        requireNotExpired(t);
        return t;
    }

    private void requireNotExpired(Transfer t) {
        if (retentionPolicy.isExpired(t)) {
            throw new ResponseStatusException(HttpStatus.GONE, "Transfer expired");
        }
    }

    private void requireTransferring(Transfer t) {
        if (t.getStatus() != TransferStatus.TRANSFERRING) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Package is not open for uploads");
        }
    }

    private long existingPackageBytes(UUID transferId) {
        long sum = 0;
        for (TransferItem item : itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId)) {
            sum += "TEXT".equals(item.getItemType())
                    ? item.getTextContent().getBytes(StandardCharsets.UTF_8).length
                    : item.getSizeBytes();
        }
        return sum;
    }

    @Transactional
    public TransferResponse createTransfer(String sessionToken, String pattern) {
        UUID sessionId = requireSession(sessionToken);
        String fingerprint = fingerprint(pattern);
        Instant now = Instant.now();
        repository.expireOldCodes(TransferStatus.WAITING_FOR_RECEIVER, TransferStatus.EXPIRED, now);
        if (repository.existsByPairingCodeAndCodeExpiresAtAfter(fingerprint, now)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "This pattern is in use. Please draw a different one");
        }
        Transfer saved = repository.saveAndFlush(
                new Transfer(sessionId, fingerprint, now.plus(CODE_DURATION)));
        return toResponse(saved, true);
    }

    @Transactional(readOnly = true)
    public TransferResponse getTransfer(UUID transferId, String sessionToken) {
        UUID sessionId = requireSession(sessionToken);
        Transfer transfer = repository.findById(transferId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        boolean sender = transfer.getSenderSessionId().equals(sessionId);
        boolean receiver = sessionId.equals(transfer.getReceiverSessionId());
        if (!sender && !receiver)
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        requireNotExpired(transfer);
        return toResponse(transfer, sender);
    }

    @Transactional
    public PairResponse pairTransfer(String sessionToken, String pattern) {
        UUID receiverId = requireSession(sessionToken);
        String digest = fingerprint(pattern);
        Instant now = Instant.now();
        Transfer found = repository.findByPairingCodeAndStatusAndCodeExpiresAtAfter(
                digest, TransferStatus.WAITING_FOR_RECEIVER, now)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,
                        "Pattern not found or expired"));
        // Recheck under a row lock: two receivers cannot claim a pattern concurrently.
        Transfer transfer = repository.findByIdForUpdate(found.getId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (transfer.getStatus() != TransferStatus.WAITING_FOR_RECEIVER
                || !transfer.getCodeExpiresAt().isAfter(now)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Pattern already used or expired");
        }
        if (transfer.getSenderSessionId().equals(receiverId)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "Cannot pair with your own session");
        }
        requireNotExpired(transfer);
        transfer.pairWith(receiverId);
        return new PairResponse(transfer.getId(), transfer.getStatus());
    }

    @Transactional
    public ConfirmationResponse confirmTransfer(UUID transferId, String sessionToken) {

        UUID sessionId = requireSession(sessionToken);

        Transfer transfer = repository.findByIdForUpdate(transferId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));

        boolean sender = transfer.getSenderSessionId().equals(sessionId);
        boolean receiver = sessionId.equals(transfer.getReceiverSessionId());

        if (!sender && !receiver)
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        requireNotExpired(transfer);
        if (transfer.getStatus() != TransferStatus.WAITING_FOR_CONFIRMATION
                && transfer.getStatus() != TransferStatus.TRANSFERRING) {

            throw new ResponseStatusException(HttpStatus.CONFLICT, "Not awaiting confirmation");
        }
        if (sender)
            transfer.confirmSender();
        else
            transfer.confirmReceiver();
        return new ConfirmationResponse(transfer.getId(), transfer.isSenderConfirmed(),
                transfer.isReceiverConfirmed(), transfer.getStatus());
    }

    @Transactional
    public TextPackageResponse uploadTexts(UUID transferId, String sessionToken, List<String> texts) {
        UUID senderId = requireSession(sessionToken);
        Transfer transfer = requireTransferForSender(transferId, senderId);
        requireTransferring(transfer);
        if (texts == null || texts.isEmpty() || texts.size() > 10) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Provide 1 to 10 text entries");
        }
        long newBytes = 0;
        for (String text : texts) {
            if (text == null || text.isBlank() || text.length() > 10000) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "Each text entry must contain 1 to 10000 characters");
            }
            newBytes += text.getBytes(StandardCharsets.UTF_8).length;
        }
        List<TransferItem> existing = itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId);
        if (existing.stream().anyMatch(item -> "TEXT".equals(item.getItemType()))) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Text entries already uploaded");
        }
        if (existingPackageBytes(transferId) + newBytes > MAX_PACKAGE_BYTES) {
            throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE, "Package limit is 20 MiB");
        }
        List<TransferItem> saved = itemRepository.saveAllAndFlush(
                texts.stream().map(s -> new TransferItem(transferId, s)).toList());
        return new TextPackageResponse(transferId, saved.stream().map(this::toTextItemResponse).toList());
    }

    @Transactional(readOnly = true)
    public TextPackageResponse getTexts(UUID transferId, String sessionToken) {
        UUID receiverId = requireSession(sessionToken);
        Transfer transfer = requireTransferForReceiver(transferId, receiverId);
        if (transfer.getStatus() != TransferStatus.AVAILABLE) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Package not yet available");
        }
        var items = itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId);
        return new TextPackageResponse(transferId,
                items.stream().filter(item -> "TEXT".equals(item.getItemType()))
                        .map(this::toTextItemResponse).toList());
    }

    @Transactional
    public AttachmentResponse uploadAttachment(UUID transferId, String sessionToken, MultipartFile file) {
        UUID senderId = requireSession(sessionToken);
        Transfer transfer = requireTransferForSender(transferId, senderId);
        requireTransferring(transfer);
        if (file == null || file.isEmpty() || file.getSize() > MAX_FILE_BYTES) {
            throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE,
                    "File must be between 1 byte and 10 MiB");
        }
        List<TransferItem> existing = itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId);
        if (existing.stream().filter(i -> "FILE".equals(i.getItemType())).count() >= 10) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Maximum 10 attachments");
        }
        if (existingPackageBytes(transferId) + file.getSize() > MAX_PACKAGE_BYTES) {
            throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE, "Package limit is 20 MiB");
        }
        String name = file.getOriginalFilename();
        name = name == null ? "" : name.replace('\\', '/');
        name = name.substring(name.lastIndexOf('/') + 1);
        if (name.isBlank() || name.length() > 255 || name.contains("\r") || name.contains("\n")) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid filename");
        }
        String lower = name.toLowerCase(Locale.ROOT);
        String mediaType;
        try {
            byte[] data = file.getBytes();
            if (data.length == 0 || data.length > MAX_FILE_BYTES) {
                throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE);
            }
            if (lower.endsWith(".pdf") && data.length >= 5
                    && new String(data, 0, 5, StandardCharsets.US_ASCII).equals("%PDF-")) {
                mediaType = "application/pdf";
            } else if (lower.endsWith(".png") && data.length >= 8
                    && Arrays.equals(Arrays.copyOf(data, 8),
                            new byte[] { (byte) 137, 80, 78, 71, 13, 10, 26, 10 })) {
                mediaType = "image/png";
            } else if ((lower.endsWith(".jpg") || lower.endsWith(".jpeg"))
                    && isJpeg(data)) {
                mediaType = "image/jpeg";
            } else if (lower.endsWith(".webp") && isWebp(data)) {
                mediaType = "image/webp";
            } else if (lower.endsWith(".txt") && isUtf8Text(data)) {
                mediaType = "text/plain; charset=utf-8";
            } else {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST,
                        "Only valid PDF, PNG, JPG, JPEG, WEBP or UTF-8 TXT files are supported");
            }
            String key = fileStorageService.store(data);
            try {
                TransferItem item = itemRepository.saveAndFlush(TransferItem.file(
                        transferId, name, mediaType, key, data.length));
                return toAttachmentResponse(item);
            } catch (RuntimeException ex) {
                fileStorageService.delete(key);
                throw ex;
            }
        } catch (IOException ex) {
            throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR,
                    "Could not store attachment", ex);
        }
    }

    // Lightweight format signatures. These are not full image decoders or malware
    // scans.
    private boolean isJpeg(byte[] data) {
        return data.length >= 4
                && (data[0] & 0xff) == 0xff && (data[1] & 0xff) == 0xd8
                && (data[2] & 0xff) == 0xff
                && (data[data.length - 2] & 0xff) == 0xff
                && (data[data.length - 1] & 0xff) == 0xd9;
    }

    private boolean isWebp(byte[] data) {
        return data.length >= 12
                && data[0] == 'R' && data[1] == 'I' && data[2] == 'F' && data[3] == 'F'
                && data[8] == 'W' && data[9] == 'E' && data[10] == 'B' && data[11] == 'P';
    }

    private boolean isUtf8Text(byte[] bytes) {
        for (byte b : bytes)
            if (b == 0)
                return false;
        try {
            StandardCharsets.UTF_8.newDecoder()
                    .onMalformedInput(CodingErrorAction.REPORT)
                    .onUnmappableCharacter(CodingErrorAction.REPORT)
                    .decode(ByteBuffer.wrap(bytes));
            return true;
        } catch (CharacterCodingException ex) {
            return false;
        }
    }

    @Transactional
    public PackageResponse completePackage(UUID transferId, String sessionToken) {
        UUID senderId = requireSession(sessionToken);
        Transfer transfer = requireTransferForSender(transferId, senderId);
        requireTransferring(transfer);
        int count = itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId).size();
        if (count == 0) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Cannot complete an empty package");
        }
        transfer.markAvailable();
        return new PackageResponse(transferId, transfer.getStatus(), count);
    }

    @Transactional(readOnly = true)
    public List<AttachmentResponse> listAttachments(UUID transferId, String sessionToken) {
        UUID receiverId = requireSession(sessionToken);
        Transfer transfer = requireTransferForReceiver(transferId, receiverId);
        if (transfer.getStatus() != TransferStatus.AVAILABLE) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Package not yet available");
        }
        return itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId).stream()
                .filter(item -> "FILE".equals(item.getItemType()))
                .map(this::toAttachmentResponse).toList();
    }

    @Transactional(readOnly = true)
    public AttachmentDownload downloadAttachment(UUID transferId, UUID itemId, String sessionToken) {
        UUID receiverId = requireSession(sessionToken);
        Transfer transfer = requireTransferForReceiver(transferId, receiverId);
        if (transfer.getStatus() != TransferStatus.AVAILABLE) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Package not yet available");
        }
        TransferItem item = itemRepository.findByIdAndTransferId(itemId, transferId)
                .filter(i -> "FILE".equals(i.getItemType()))
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        try {
            return new AttachmentDownload(item.getOriginalFilename(), item.getMediaType(),
                    fileStorageService.read(item.getStorageKey()));
        } catch (IOException ex) {
            throw new ResponseStatusException(HttpStatus.INTERNAL_SERVER_ERROR,
                    "Attachment unavailable", ex);
        }
    }

    private AttachmentResponse toAttachmentResponse(TransferItem item) {
        return new AttachmentResponse(item.getId(), item.getOriginalFilename(),
                item.getMediaType(), item.getSizeBytes());
    }

    private TextItemResponse toTextItemResponse(TransferItem item) {
        return new TextItemResponse(item.getId(), item.getTextContent(), item.getCreatedAt());
    }

    private String fingerprint(String pattern) {
        try {
            return PairingPattern.fingerprint(PairingPattern.validate(pattern), patternKey);
        } catch (IllegalArgumentException exception) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, exception.getMessage());
        }
    }

    private TransferResponse toResponse(Transfer transfer, boolean isSender) {
        boolean expired = transfer.getStatus() == TransferStatus.WAITING_FOR_RECEIVER
                && transfer.isCodeExpired();
        TransferStatus status = expired ? TransferStatus.EXPIRED : transfer.getStatus();
        // Never return the raw pattern or its HMAC fingerprint.
        return new TransferResponse(transfer.getId(), null, status, transfer.getCodeExpiresAt(),
                transfer.isSenderConfirmed(), transfer.isReceiverConfirmed());
    }
}
