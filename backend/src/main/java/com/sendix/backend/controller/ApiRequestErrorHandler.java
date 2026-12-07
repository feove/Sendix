package com.sendix.backend.controller;

import java.util.Map;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.server.ResponseStatusException;

/** Return the safe, explicit reason from application-level HTTP errors. */
@RestControllerAdvice
public class ApiRequestErrorHandler {
    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<Map<String, String>> explain(ResponseStatusException ex) {
        String reason = ex.getReason();
        if (reason == null || reason.isBlank()) {
            reason = "Request rejected";
        }
        return ResponseEntity.status(ex.getStatusCode())
                .body(Map.of("error", reason));
    }
}
