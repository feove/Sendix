package com.sendix.backend.service;

import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.Set;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Canonical ordered 3x3 pattern; no raw patterns are persisted or returned to clients. */
public final class PairingPattern {
    public static final int MIN_DOTS = 6;
    public static final int MAX_DOTS = 9;

    private PairingPattern() {}

    /**
     * Values are row-major dot IDs 0..8 separated by '-' (e.g. 0-3-6-4-2-5).
     * Like Android's pattern lock, crossing an unvisited midpoint isn't allowed:
     * the browser inserts that midpoint automatically during drawing.
     */
    public static String validate(String input) {
        if (input == null || !input.matches("[0-8](?:-[0-8]){5,8}")) {
            throw new IllegalArgumentException("A pattern must use 6 to 9 distinct dots");
        }
        String[] segments = input.split("-");
        Set<Integer> seen = new HashSet<>();
        int previous = -1;
        int bends = 0;
        int previousDr = 0, previousDc = 0;
        for (String segment : segments) {
            int current = segment.charAt(0) - '0';
            if (!seen.add(current)) {
                throw new IllegalArgumentException("A pattern cannot visit the same dot twice");
            }
            if (previous != -1) {
                int dr = current / 3 - previous / 3;
                int dc = current % 3 - previous % 3;
                boolean crossesMidpoint = Math.abs(dr) == 2 && (Math.abs(dc) == 2 || dc == 0)
                        || Math.abs(dc) == 2 && dr == 0;
                if (crossesMidpoint) {
                    int middle = ((current / 3 + previous / 3) / 2) * 3
                            + (current % 3 + previous % 3) / 2;
                    if (!seen.contains(middle)) {
                        throw new IllegalArgumentException("A pattern must include crossed middle dots");
                    }
                }
                int unitDr = Integer.signum(dr);
                int unitDc = Integer.signum(dc);
                if (previousDr != 0 || previousDc != 0) {
                    if (unitDr != previousDr || unitDc != previousDc) bends++;
                }
                previousDr = unitDr;
                previousDc = unitDc;
            }
            previous = current;
        }
        if (bends < 2) {
            throw new IllegalArgumentException("A pattern needs at least two turns");
        }
        return input;
    }

    /** HMAC avoids exposing easily enumerated pattern hashes if the DB is leaked. */
    public static String fingerprint(String canonicalPattern, byte[] secret) {
        if (secret == null || secret.length < 16) {
            throw new IllegalArgumentException("Pattern key must have at least 16 bytes");
        }
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(secret, "HmacSHA256"));
            return HexFormat.of().formatHex(mac.doFinal(canonicalPattern.getBytes(StandardCharsets.US_ASCII)));
        } catch (GeneralSecurityException ex) {
            throw new IllegalStateException("HMAC-SHA256 unavailable", ex);
        }
    }
}
