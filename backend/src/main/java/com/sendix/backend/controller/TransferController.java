
package com.sendix.backend.controller;

import java.util.UUID;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CookieValue;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.sendix.backend.dto.PairTransferRequest;
import com.sendix.backend.dto.TextUploadRequest;
import com.sendix.backend.service.TransferService;

@RestController
@RequestMapping("/api/transfers")
public class TransferController {

        private final TransferService transferService;

        public TransferController(TransferService transferService) {
                this.transferService = transferService;
        }

        @PostMapping
        public ResponseEntity<TransferService.TransferResponse> create(
                        @CookieValue(name = "sendix_session", required = false) String token) {
                return ResponseEntity
                                .status(HttpStatus.CREATED)
                                .body(transferService.createTransfer(token));
        }

        @GetMapping("/{id}")
        public TransferService.TransferResponse get(
                        @PathVariable UUID id,
                        @CookieValue(name = "sendix_session", required = false) String token) {
                return transferService.getTransfer(id, token);
        }

        @PostMapping("/pair")
        public TransferService.PairResponse pair(
                        @CookieValue(name = "sendix_session", required = false) String token,
                        @RequestBody PairTransferRequest request) {
                return transferService.pairTransfer(
                                token,
                                request.code());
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
                return transferService.uploadTexts(
                                id,
                                token,
                                request.texts());
        }

        @GetMapping("/{id}/texts")
        public TransferService.TextPackageResponse getTexts(
                        @PathVariable UUID id,
                        @CookieValue(name = "sendix_session", required = false) String token) {
                return transferService.getTexts(id, token);
        }

}
