package com.sendix.backend.security;

import java.time.Clock;
import java.util.HashMap;
import java.util.Map;

/**
 * Bounded, synchronized fixed-window limiter. Intentionally per-JVM for
 * single-instance hosting.
 */
public final class RequestThrottle {
    private static final long WINDOW_MILLIS = 60_000L;
    private static final int MAX_KEYS = 20_000;

    private static final class Window {
        private final long startedAt;
        private int count;

        private Window(long startedAt) {
            this.startedAt = startedAt;
        }
    }

    private final Map<String, Window> windows = new HashMap<>();
    private final Clock clock;
    private long lastSweep;

    public RequestThrottle() {
        this(Clock.systemUTC());
    }

    RequestThrottle(Clock clock) {
        this.clock = clock;
    }

    /** Counts rejected attempts too; no unbounded per-client state. */
    public synchronized boolean allow(String key, int maxPerMinute) {
        if (maxPerMinute < 1) {
            throw new IllegalArgumentException("maxPerMinute must be positive");
        }
        long now = clock.millis();
        if (now - lastSweep >= WINDOW_MILLIS || now < lastSweep) {
            windows.entrySet().removeIf(entry -> expired(entry.getValue(), now));
            lastSweep = now;
        }

        Window window = windows.get(key);
        if (window == null || expired(window, now)) {
            if (window == null && windows.size() >= MAX_KEYS) {
                // Fail closed when a flood fills the map rather than consuming unlimited RAM.
                return false;
            }
            window = new Window(now);
            windows.put(key, window);
        }
        if (window.count >= maxPerMinute) {
            return false;
        }
        window.count++;
        return true;
    }

    private static boolean expired(Window window, long now) {
        return now < window.startedAt || now - window.startedAt >= WINDOW_MILLIS;
    }
}
