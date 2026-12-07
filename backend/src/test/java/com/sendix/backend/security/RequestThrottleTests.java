package com.sendix.backend.security;

import org.junit.jupiter.api.Test;
import java.time.Clock;
import java.time.Instant;
import java.time.ZoneId;
import static org.junit.jupiter.api.Assertions.*;

class RequestThrottleTests {
    private static class MutableClock extends Clock {
        Instant now = Instant.parse("2026-12-08T00:00:00Z");
        @Override public ZoneId getZone() { return ZoneId.of("UTC"); }
        @Override public Clock withZone(ZoneId zone) { return this; }
        @Override public Instant instant() { return now; }
    }

    @Test
    void limitsPerKeyAndResetsAfterOneMinute() {
        MutableClock clock = new MutableClock();
        RequestThrottle throttle = new RequestThrottle(clock);
        assertTrue(throttle.allow("pair:session-a", 2));
        assertTrue(throttle.allow("pair:session-a", 2));
        assertFalse(throttle.allow("pair:session-a", 2));
        assertTrue(throttle.allow("pair:session-b", 2));
        clock.now = clock.now.plusSeconds(60);
        assertTrue(throttle.allow("pair:session-a", 2));
    }
}
