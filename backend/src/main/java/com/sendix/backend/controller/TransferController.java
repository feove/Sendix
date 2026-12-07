
package com.sendix.backend.controller;

import com.sendix.backend.service.TransferService;
import com.sendix.backend.dto.PairTransferRequest;

import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.UUID;

@RestController
@RequestMapping("/api/transfers")
public class TransferController {

    private final TransferService transferService;

    public TransferController(TransferService transferService) {
        this.transferService = transferService;
    }

    @PostMapping
    public ResponseEntity<TransferService.TransferResponse> create(
            @CookieValue(
                    name = "sendix_session",
                    required = false
            ) String token
    ) {
        return ResponseEntity
                .status(HttpStatus.CREATED)
                .body(transferService.createTransfer(token));
    }

    @GetMapping("/{id}")
    public TransferService.TransferResponse get(
            @PathVariable UUID id,
            @CookieValue(
                    name = "sendix_session",
                    required = false
            ) String token
    ) {
        return transferService.getTransfer(id, token);
    }


        @PostMapping("/pair")
        public TransferService.PairResponse pair(
                @CookieValue(
                        name = "sendix_session",
                        required = false
                ) String token,
                @RequestBody PairTransferRequest request
        ) {
        return transferService.pairTransfer(
                token,
                request.code()
        );
        }

}
