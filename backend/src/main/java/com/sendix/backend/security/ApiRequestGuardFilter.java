package com.sendix.backend.security;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.Cookie;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;
import java.net.URI;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;

/**
 * Browser write-request guard and bounded, server-side abuse limits for a
 * single Render instance.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class ApiRequestGuardFilter extends OncePerRequestFilter {
    private final RequestThrottle throttle = new RequestThrottle();

    @Override
    protected void doFilterInternal(HttpServletRequest request, HttpServletResponse response,
            FilterChain chain) throws ServletException, IOException {
        response.setHeader("X-Content-Type-Options", "nosniff");
        response.setHeader("X-Frame-Options", "DENY");
        response.setHeader("Referrer-Policy", "no-referrer");

        String path = request.getRequestURI();
        if (!path.startsWith("/api/")) {
            chain.doFilter(request, response);
            return;
        }
        response.setHeader("Cache-Control", "no-store");
        String method = request.getMethod();
        if ("GET".equals(method)) {
            // Do not throttle polling, but limit repeated binary downloads and R2 egress.
            if (path.matches("/api/transfers/[^/]+/files/[^/]+")
                    && !applyLimits(request, new Rule("download", 300, 180, 30))) {
                response.setHeader("Retry-After", "60");
                respond(response, 429, "Too many downloads. Please try again later.");
                return;
            }
            chain.doFilter(request, response);
            return;
        }
        if ("HEAD".equals(method) || "OPTIONS".equals(method)) {
            chain.doFilter(request, response);
            return;
        }

        // SameSite=Strict session cookies already exist. Also reject cross-origin
        // browser writes,
        // including malicious sibling subdomains; header-less curl and backend clients
        // still work.
        if (!passesBrowserOriginChecks(request)) {
            respond(response, HttpServletResponse.SC_FORBIDDEN, "Cross-origin write request blocked");
            return;
        }

        Rule rule = ruleFor(path, method);
        if (!applyLimits(request, rule)) {
            response.setHeader("Retry-After", "60");
            respond(response, 429, "Too many requests. Please try again later.");
            return;
        }
        chain.doFilter(request, response);
    }

    private boolean applyLimits(HttpServletRequest request, Rule rule) {
        String ip = request.getRemoteAddr(); // Do NOT trust user-supplied X-Forwarded-For.
        String session = sessionFingerprint(request);
        String prefix = rule.scope;
        return throttle.allow("all:" + prefix, rule.globalLimit)
                && throttle.allow("remote:" + prefix + ':' + ip, rule.remoteLimit)
                && (session == null || throttle.allow("session:" + prefix + ':' + session, rule.sessionLimit));
    }

    private record Rule(String scope, int globalLimit, int remoteLimit, int sessionLimit) {
    }

    private static Rule ruleFor(String path, String method) {
        if ("POST".equals(method) && "/api/sessions".equals(path)) {
            return new Rule("sessions", 120, 30, 30);
        }
        if ("POST".equals(method) && path.matches("/api/transfers/[^/]+/verify-code")) {
            return new Rule("hex-verify", 60, 12, 4);
        }
        if ("POST".equals(method) && ("/api/transfers/pair".equals(path) || "/api/transfers/qr/claim".equals(path))) {
            return new Rule("pair", 60, 20, 4);
        }
        if ("POST".equals(method) && ("/api/transfers".equals(path) || "/api/transfers/qr".equals(path))) {
            return new Rule("create", 180, 60, 20);
        }
        if ("POST".equals(method) && path.matches("/api/transfers/[^/]+/(files|texts|codes)")) {
            return new Rule("upload", 240, 100, 30);
        }
        return new Rule("writes", 600, 180, 90);
    }

    static boolean passesBrowserOriginChecks(HttpServletRequest request) {
        if ("cross-site".equalsIgnoreCase(request.getHeader("Sec-Fetch-Site"))) {
            return false;
        }
        String origin = request.getHeader("Origin");
        if (origin == null) {
            return true;
        }
        String host = request.getHeader("Host");
        if (host == null) {
            return false;
        }
        try {
            URI source = URI.create(origin);
            URI target = URI.create("http://" + host);
            String scheme = source.getScheme();
            if (!("http".equalsIgnoreCase(scheme) || "https".equalsIgnoreCase(scheme))) {
                return false;
            }
            return source.getHost() != null && target.getHost() != null
                    && source.getHost().equalsIgnoreCase(target.getHost())
                    && normalizePort(source.getPort(), scheme) == normalizePort(target.getPort(),
                            "https".equalsIgnoreCase(scheme) ? "https" : "http");
        } catch (IllegalArgumentException ex) {
            return false;
        }
    }

    private static int normalizePort(int port, String scheme) {
        if (port != -1)
            return port;
        return "https".equalsIgnoreCase(scheme) ? 443 : 80;
    }

    private static String sessionFingerprint(HttpServletRequest request) {
        Cookie[] cookies = request.getCookies();
        if (cookies == null)
            return null;
        for (Cookie cookie : cookies) {
            if ("sendix_session".equals(cookie.getName()) && cookie.getValue() != null) {
                try {
                    byte[] digest = MessageDigest.getInstance("SHA-256")
                            .digest(cookie.getValue().getBytes(StandardCharsets.UTF_8));
                    return HexFormat.of().formatHex(digest);
                } catch (NoSuchAlgorithmException ex) {
                    throw new IllegalStateException("SHA-256 unavailable", ex);
                }
            }
        }
        return null;
    }

    private static void respond(HttpServletResponse response, int status, String detail) throws IOException {
        response.setStatus(status);
        response.setContentType("application/json;charset=UTF-8");
        response.getWriter().write("{\"detail\":\"" + detail + "\"}");
    }
}
