package com.sendix.backend.service;

import com.sendix.backend.entity.Transfer;
import com.sendix.backend.repository.TransferRepository;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.util.UUID;

@Service
public class DeviceInfoService {
    private final JdbcTemplate jdbc;
    private final TransferRepository transfers;
    private final SessionService sessions;
    private final RetentionPolicy retention;

    public DeviceInfoService(JdbcTemplate jdbc, TransferRepository transfers,
            SessionService sessions, RetentionPolicy retention) {
        this.jdbc = jdbc;
        this.transfers = transfers;
        this.sessions = sessions;
        this.retention = retention;
    }

    public record DeviceInfo(String deviceType, String browser, String operatingSystem,
            String timezone, String locationLabel) {
    }

    public record DevicePair(DeviceInfo sender, DeviceInfo receiver) {
    }

    private record Access(Transfer transfer, UUID sessionId) {
    }

    private Access requireParticipant(UUID id, String token) {
        UUID sessionId = sessions.findValidSession(token)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED,
                        "Invalid or expired session"))
                .getId();
        Transfer t = transfers.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (!sessionId.equals(t.getSenderSessionId())
                && !sessionId.equals(t.getReceiverSessionId())) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
        if (retention.isExpired(t)) {
            throw new ResponseStatusException(HttpStatus.GONE, "Transfer expired");
        }
        return new Access(t, sessionId);
    }

    private String required(String value, int limit) {
        if (value == null || value.isBlank() || value.length() > limit ||
                value.chars().anyMatch(c -> Character.isISOControl(c))) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid device information");
        }
        return value.trim();
    }

    @Transactional
    public DevicePair publish(UUID id, String token, DeviceInfo data) {
        Access a = requireParticipant(id, token);
        if (data == null)
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        String type = required(data.deviceType(), 24);
        String browser = required(data.browser(), 40);
        String os = required(data.operatingSystem(), 40);
        String timezone = required(data.timezone(), 80);
        String location = data.locationLabel();
        if (location != null && !location.isBlank())
            location = required(location, 80);
        else
            location = null;
        jdbc.update("""
                INSERT INTO transfer_device_info
                    (transfer_id, session_id, device_type, browser, operating_system, timezone, location_label)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT (transfer_id, session_id) DO UPDATE SET
                    device_type = EXCLUDED.device_type,
                    browser = EXCLUDED.browser,
                    operating_system = EXCLUDED.operating_system,
                    timezone = EXCLUDED.timezone,
                    location_label = EXCLUDED.location_label
                """, id, a.sessionId(), type, browser, os, timezone, location);
        return readPair(a.transfer());
    }

    @Transactional(readOnly = true)
    public DevicePair get(UUID id, String token) {
        return readPair(requireParticipant(id, token).transfer());
    }

    private DeviceInfo getOne(UUID transferId, UUID sessionId) {
        if (sessionId == null)
            return null;
        return jdbc.query("""
                SELECT device_type, browser, operating_system, timezone, location_label
                  FROM transfer_device_info WHERE transfer_id = ? AND session_id = ?
                """, rs -> rs.next() ? new DeviceInfo(
                rs.getString(1), rs.getString(2), rs.getString(3),
                rs.getString(4), rs.getString(5)) : null, transferId, sessionId);
    }

    private DevicePair readPair(Transfer t) {
        // Never expose a stranger's metadata before a receiver is paired.
        if (t.getReceiverSessionId() == null) {
            return new DevicePair(getOne(t.getId(), t.getSenderSessionId()), null);
        }
        return new DevicePair(getOne(t.getId(), t.getSenderSessionId()),
                getOne(t.getId(), t.getReceiverSessionId()));
    }
}
