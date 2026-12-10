package com.sendix.backend.controller;

import com.sendix.backend.dto.AttachmentResponse;
import com.sendix.backend.dto.TextUploadRequest;
import com.sendix.backend.service.TransferService;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/api/transfers")
public class TransferController {
    private final TransferService transferService;

    public TransferController(TransferService transferService) {
        this.transferService = transferService;
    }

    /** Only the server keeps a keyed fingerprint; never return the drawn pattern. */
    public record PatternRequest(String pattern) {}

    @PostMapping
    public ResponseEntity<TransferService.TransferResponse> create(
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody PatternRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(transferService.createTransfer(token, request.pattern()));
    }

    public record QrRequest(String ticket) {}

    @PostMapping("/qr")
    @ResponseStatus(HttpStatus.CREATED)
    public TransferService.QrOffer createQr(
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.createQr(token);
    }

    @PostMapping("/qr/claim")
    public TransferService.TransferResponse claimQr(
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody QrRequest request) {
        return transferService.claimQr(token, request.ticket());
    }

    @PostMapping("/pair")
    public TransferService.PairResponse pair(
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody PatternRequest request) {
        return transferService.pairTransfer(token, request.pattern());
    }

    @GetMapping("/{id}")
    public TransferService.TransferResponse get(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.getTransfer(id, token);
    }

    public record VerificationRequest(String code) {}

    @PostMapping("/{id}/verify-code")
    public TransferService.TransferResponse verifyCode(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody VerificationRequest request) {
        return transferService.verifyCode(id, token, request.code());
    }

    @PostMapping("/{id}/confirm")
    public TransferService.ConfirmationResponse confirm(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.confirmTransfer(id, token);
    }

    @PostMapping("/{id}/texts")
    public TransferService.TextPackageResponse uploadTexts(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody TextUploadRequest request) {
        return transferService.uploadTexts(id, token, request.texts());
    }

    public record CodeUploadRequest(List<TransferService.CodeSubmission> codes) {}

    @PostMapping("/{id}/codes")
    public TransferService.CodePackageResponse uploadCodes(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody CodeUploadRequest request) {
        return transferService.uploadCodes(id, token, request.codes());
    }

    @GetMapping("/{id}/codes")
    public TransferService.CodePackageResponse getCodes(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.getCodes(id, token);
    }

    @GetMapping("/{id}/texts")
    public TransferService.TextPackageResponse getTexts(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.getTexts(id, token);
    }

    @PostMapping(value = "/{id}/files", consumes = MediaType.MULTIPART_FORM_DATA_VALUE)
    public ResponseEntity<AttachmentResponse> uploadAttachment(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestParam("file") MultipartFile file) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(transferService.uploadAttachment(id, token, file));
    }

    @PostMapping("/{id}/complete")
    public TransferService.PackageResponse complete(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.completePackage(id, token);
    }

    @GetMapping("/{id}/files")
    public List<AttachmentResponse> listFiles(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.listAttachments(id, token);
    }

    @GetMapping("/{id}/files/{itemId}")
    public ResponseEntity<byte[]> downloadAttachment(
            @PathVariable UUID id,
            @PathVariable UUID itemId,
            @CookieValue(name = "sendix_session", required = false) String token) {
        var attachment = transferService.downloadAttachment(id, itemId, token);
        String disposition = ContentDisposition.attachment()
                .filename(attachment.filename(), StandardCharsets.UTF_8)
                .build().toString();
        return ResponseEntity.ok()
                .header(HttpHeaders.CONTENT_DISPOSITION, disposition)
                .header("X-Content-Type-Options", "nosniff")
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .body(attachment.contents());
    }
}
