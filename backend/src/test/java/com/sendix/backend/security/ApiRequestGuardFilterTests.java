package com.sendix.backend.security;

import org.junit.jupiter.api.Test;
import org.springframework.mock.web.MockHttpServletRequest;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ApiRequestGuardFilterTests {
    private static MockHttpServletRequest request(String origin, String host) {
        MockHttpServletRequest request = new MockHttpServletRequest("POST", "/api/transfers");
        request.addHeader("Origin", origin);
        request.addHeader("Host", host);
        request.addHeader("Sec-Fetch-Site", "same-origin");
        return request;
    }

    @Test
    void viteProxyMustPreserveBrowserFacingHost() {
        assertTrue(ApiRequestGuardFilter.passesBrowserOriginChecks(
                request("http://localhost:5173", "localhost:5173")));
        // Reproduces the old changeOrigin=true behavior in Vite.
        assertFalse(ApiRequestGuardFilter.passesBrowserOriginChecks(
                request("http://localhost:5173", "127.0.0.1:8080")));
    }

    @Test
    void badOriginAndCrossSiteRequestsStillBlocked() {
        assertFalse(ApiRequestGuardFilter.passesBrowserOriginChecks(
                request("https://evil.example", "localhost:5173")));
        MockHttpServletRequest crossSite = new MockHttpServletRequest("POST", "/api/transfers");
        crossSite.addHeader("Origin", "http://localhost:5173");
        crossSite.addHeader("Host", "localhost:5173");
        crossSite.addHeader("Sec-Fetch-Site", "cross-site");
        assertFalse(ApiRequestGuardFilter.passesBrowserOriginChecks(crossSite));
    }
}
