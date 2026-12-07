
package com.sendix.backend.controller;

import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseCookie;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.CookieValue;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import com.sendix.backend.service.SessionService;

@RestController
@RequestMapping("/api/sessions")
public class SessionController {

        private static final String COOKIE_NAME = "sendix_session";

        private final SessionService sessionService;
        private final boolean secureCookie;

        public SessionController(
                        SessionService sessionService,
                        @Value("${sendix.cookie.secure:true}") boolean secureCookie) {
                this.sessionService = sessionService;
                this.secureCookie = secureCookie;
        }

        public record SessionResponse(
                        UUID id,
                        Instant expiresAt) {
        }

        @PostMapping
        public ResponseEntity<SessionResponse> createSession() {

                var session = sessionService.createSession();

                ResponseCookie cookie = ResponseCookie
                                .from(COOKIE_NAME, session.token())
                                .httpOnly(true)
                                .secure(secureCookie)
                                .sameSite("Strict")
                                .path("/")
                                .maxAge(Duration.ofHours(24))
                                .build();

                return ResponseEntity
                                .status(HttpStatus.CREATED)
                                .header(HttpHeaders.SET_COOKIE, cookie.toString())
                                .body(new SessionResponse(
                                                session.id(),
                                                session.expiresAt()));
        }

        @GetMapping("/me")
        public ResponseEntity<SessionResponse> getCurrentSession(
                        @CookieValue(name = COOKIE_NAME, required = false) String token) {
                return sessionService.findValidSession(token)
                                .map(session -> ResponseEntity.ok(
                                                new SessionResponse(
                                                                session.getId(),
                                                                session.getExpiresAt())))
                                .orElseGet(() -> ResponseEntity.status(HttpStatus.UNAUTHORIZED).build());
        }
}
