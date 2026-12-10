package com.sendix.backend.service;

import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import java.nio.charset.StandardCharsets;

class PairingPatternTests {
    @Test
    void acceptsProperlyOrderedPatterns() {
        assertEquals("0-3-6-4-2-5-8", PairingPattern.validate("0-3-6-4-2-5-8"));
        assertEquals("0-1-2-5-8-7", PairingPattern.validate("0-1-2-5-8-7"));
    }

    @Test
    void rejectsWeakAndMalformedPatterns() {
        for (String bad : new String[] {
                "0-1-2-3", "", "1-2-3-4-5-5", "0-2-5-8-7-6", "0-8-1-2-3-6",
                "0-1-2-3-4-5-6-7-8-0", "0-1-2-3-4-9", "0-1-2-5-8-8"
        }) {
            assertThrows(IllegalArgumentException.class, () -> PairingPattern.validate(bad), bad);
        }
    }

    @Test
    void digestDoesNotRevealPattern() {
        byte[] key = "a-key-long-enough-for-testing-123".getBytes(StandardCharsets.UTF_8);
        String pattern = PairingPattern.validate("0-3-6-4-2-5-8");
        String digest = PairingPattern.fingerprint(pattern, key);
        assertEquals(64, digest.length());
        assertEquals(digest, PairingPattern.fingerprint(pattern, key));
        assertNotEquals(digest, PairingPattern.fingerprint("0-1-2-5-8-7", key));
        assertNotEquals(digest, PairingPattern.fingerprint(pattern,
                "another-long-key-for-testing-12345".getBytes(StandardCharsets.UTF_8)));
        assertFalse(digest.contains(pattern));
    }
}
