
package com.sendix.backend.service;

import java.security.SecureRandom;
import java.time.Duration;
import java.time.Instant;
import java.util.List;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import com.sendix.backend.entity.Transfer;
import com.sendix.backend.entity.TransferItem;
import com.sendix.backend.model.TransferStatus;
import com.sendix.backend.repository.TransferItemRepository;
import com.sendix.backend.repository.TransferRepository;

@Service
public class TransferService {

        private static final String HEX = "0123456789ABCDEF";
        private static final Duration CODE_DURATION = Duration.ofSeconds(60);

        private final TransferItemRepository itemRepository;
        private final TransferRepository repository;
        private final SessionService sessionService;
        private final SecureRandom random = new SecureRandom();
        private final int codeLength;

        public TransferService(
                        TransferRepository repository,
                        TransferItemRepository itemRepository,
                        SessionService sessionService,
                        @Value("${sendix.transfer.code-length:2}") int codeLength) {
                if (codeLength < 2 || codeLength > 8) {
                        throw new IllegalArgumentException(
                                        "Pairing code length must be between 2 and 8");
                }

                this.repository = repository;
                this.itemRepository = itemRepository;
                this.sessionService = sessionService;
                this.codeLength = codeLength;
        }

        public record TransferResponse(
                        UUID id,
                        String code,
                        TransferStatus status,
                        Instant expiresAt,
                        boolean senderConfirmed,
                        boolean receiverConfirmed) {
        }

        public record TextItemResponse(
                        UUID id,
                        String text,
                        Instant createdAt) {
        }

        public record TextPackageResponse(
                        UUID transferId,
                        List<TextItemResponse> items) {
        }

        @Transactional
        public TextPackageResponse uploadTexts(
                        UUID transferId,
                        String sessionToken,
                        List<String> texts) {
                var session = sessionService
                                .findValidSession(sessionToken)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.UNAUTHORIZED,
                                                "Invalid or expired session"));

                Transfer transfer = repository.findByIdForUpdate(transferId)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.NOT_FOUND,
                                                "Transfer not found"));

                if (!transfer.getSenderSessionId().equals(session.getId())) {
                        throw new ResponseStatusException(
                                        HttpStatus.NOT_FOUND,
                                        "Transfer not found");
                }

                if (transfer.getStatus() != TransferStatus.TRANSFERRING) {
                        throw new ResponseStatusException(
                                        HttpStatus.CONFLICT,
                                        "Transfer is not ready for upload");
                }

                if (texts == null || texts.isEmpty() || texts.size() > 10) {
                        throw new ResponseStatusException(
                                        HttpStatus.BAD_REQUEST,
                                        "Package must contain between 1 and 10 text entries");
                }

                for (String text : texts) {
                        if (text == null || text.isBlank() || text.length() > 10000) {
                                throw new ResponseStatusException(
                                                HttpStatus.BAD_REQUEST,
                                                "Each text entry must contain 1 to 10000 characters");
                        }
                }

                List<TransferItem> items = texts.stream()
                                .map(text -> new TransferItem(transferId, text))
                                .toList();

                List<TransferItem> saved = itemRepository.saveAllAndFlush(items);

                transfer.markAvailable();

                return new TextPackageResponse(
                                transferId,
                                saved.stream()
                                                .map(this::toTextItemResponse)
                                                .toList());
        }

        @Transactional(readOnly = true)
        public TextPackageResponse getTexts(
                        UUID transferId,
                        String sessionToken) {
                var session = sessionService
                                .findValidSession(sessionToken)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.UNAUTHORIZED,
                                                "Invalid or expired session"));

                Transfer transfer = repository.findById(transferId)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.NOT_FOUND,
                                                "Transfer not found"));

                if (!session.getId().equals(transfer.getReceiverSessionId())) {
                        throw new ResponseStatusException(
                                        HttpStatus.NOT_FOUND,
                                        "Transfer not found");
                }

                if (transfer.getStatus() != TransferStatus.AVAILABLE) {
                        throw new ResponseStatusException(
                                        HttpStatus.CONFLICT,
                                        "Transfer content is not available");
                }

                List<TransferItem> items = itemRepository
                                .findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId);

                return new TextPackageResponse(
                                transferId,
                                items.stream()
                                                .map(this::toTextItemResponse)
                                                .toList());
        }

        private TextItemResponse toTextItemResponse(TransferItem item) {
                return new TextItemResponse(
                                item.getId(),
                                item.getTextContent(),
                                item.getCreatedAt());
        }

        @Transactional
        public TransferResponse createTransfer(String sessionToken) {

                var session = sessionService
                                .findValidSession(sessionToken)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.UNAUTHORIZED,
                                                "Invalid or expired session"));

                Instant now = Instant.now();
                repository.expireOldCodes(
                                TransferStatus.WAITING_FOR_RECEIVER,
                                TransferStatus.EXPIRED,
                                now);
                Instant expiration = now.plus(CODE_DURATION);

                String code = generateAvailableCode(now);

                Transfer transfer = new Transfer(
                                session.getId(),
                                code,
                                expiration);

                Transfer saved = repository.save(transfer);

                return toResponse(saved, true);
        }

        @Transactional(readOnly = true)
        public TransferResponse getTransfer(
                        UUID transferId,
                        String sessionToken) {
                var session = sessionService
                                .findValidSession(sessionToken)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.UNAUTHORIZED,
                                                "Invalid or expired session"));

                Transfer transfer = repository.findById(transferId)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.NOT_FOUND,
                                                "Transfer not found"));

                boolean isSender = transfer.getSenderSessionId()
                                .equals(session.getId());

                boolean isReceiver = session.getId()
                                .equals(transfer.getReceiverSessionId());

                if (!isSender && !isReceiver) {
                        throw new ResponseStatusException(
                                        HttpStatus.NOT_FOUND,
                                        "Transfer not found");
                }

                return toResponse(transfer, isSender);
        }

        private String generateAvailableCode(Instant now) {
                for (int attempt = 0; attempt < 100; attempt++) {

                        StringBuilder builder = new StringBuilder(codeLength);

                        for (int i = 0; i < codeLength; i++) {
                                builder.append(
                                                HEX.charAt(random.nextInt(HEX.length())));
                        }

                        String code = builder.toString();

                        if (!repository.existsByPairingCodeAndCodeExpiresAtAfter(
                                        code, now)) {
                                return code;
                        }
                }

                throw new ResponseStatusException(
                                HttpStatus.SERVICE_UNAVAILABLE,
                                "No pairing code currently available");
        }

        private TransferResponse toResponse(
                        Transfer transfer,
                        boolean isSender) {
                boolean expired = transfer.getStatus() == TransferStatus.WAITING_FOR_RECEIVER
                                && transfer.isCodeExpired();

                TransferStatus status = expired
                                ? TransferStatus.EXPIRED
                                : transfer.getStatus();

                String code = isSender && !expired
                                && status == TransferStatus.WAITING_FOR_RECEIVER
                                                ? transfer.getPairingCode()
                                                : null;

                return new TransferResponse(
                                transfer.getId(),
                                code,
                                status,
                                transfer.getCodeExpiresAt(),
                                transfer.isSenderConfirmed(),
                                transfer.isReceiverConfirmed());
        }

        public record PairResponse(
                        UUID transferId,
                        TransferStatus status) {
        }

        @Transactional
        public PairResponse pairTransfer(
                        String sessionToken,
                        String code) {
                var receiver = sessionService
                                .findValidSession(sessionToken)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.UNAUTHORIZED,
                                                "Invalid or expired session"));

                if (code == null ||
                                !code.matches("[0-9A-Fa-f]{" + codeLength + "}")) {
                        throw new ResponseStatusException(
                                        HttpStatus.BAD_REQUEST,
                                        "Invalid pairing code format");
                }

                Instant now = Instant.now();

                Transfer transfer = repository
                                .findByPairingCodeAndStatusAndCodeExpiresAtAfter(
                                                code.toUpperCase(java.util.Locale.ROOT),
                                                TransferStatus.WAITING_FOR_RECEIVER,
                                                now)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.NOT_FOUND,
                                                "Code not found or expired"));

                if (transfer.getSenderSessionId().equals(receiver.getId())) {
                        throw new ResponseStatusException(
                                        HttpStatus.CONFLICT,
                                        "Cannot pair with your own session");
                }

                transfer.pairWith(receiver.getId());

                return new PairResponse(
                                transfer.getId(),
                                transfer.getStatus());
        }

        public record ConfirmationResponse(
                        UUID transferId,
                        boolean senderConfirmed,
                        boolean receiverConfirmed,
                        TransferStatus status) {
        }

        @Transactional
        public ConfirmationResponse confirmTransfer(
                        UUID transferId,
                        String sessionToken) {
                var session = sessionService
                                .findValidSession(sessionToken)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.UNAUTHORIZED,
                                                "Invalid or expired session"));

                Transfer transfer = repository.findByIdForUpdate(transferId)
                                .orElseThrow(() -> new ResponseStatusException(
                                                HttpStatus.NOT_FOUND,
                                                "Transfer not found"));

                UUID sessionId = session.getId();

                boolean isSender = transfer.getSenderSessionId().equals(sessionId);

                boolean isReceiver = sessionId.equals(transfer.getReceiverSessionId());

                if (!isSender && !isReceiver) {
                        throw new ResponseStatusException(
                                        HttpStatus.NOT_FOUND,
                                        "Transfer not found");
                }

                if (transfer.getStatus() != TransferStatus.WAITING_FOR_CONFIRMATION
                                && transfer.getStatus() != TransferStatus.TRANSFERRING) {
                        throw new ResponseStatusException(
                                        HttpStatus.CONFLICT,
                                        "Transfer is not awaiting confirmation");
                }

                if (isSender) {
                        transfer.confirmSender();
                } else {
                        transfer.confirmReceiver();
                }

                return new ConfirmationResponse(
                                transfer.getId(),
                                transfer.isSenderConfirmed(),
                                transfer.isReceiverConfirmed(),
                                transfer.getStatus());
        }

}
