package com.sendix.backend.controller;

import com.sendix.backend.service.DeviceInfoService;
import org.springframework.web.bind.annotation.*;
import java.util.UUID;

@RestController
@RequestMapping("/api/transfers/{id}/devices")
public class DeviceInfoController {
    private final DeviceInfoService service;

    public DeviceInfoController(DeviceInfoService service) {
        this.service = service;
    }

    @PutMapping("/me")
    public DeviceInfoService.DevicePair publish(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody DeviceInfoService.DeviceInfo details) {
        return service.publish(id, token, details);
    }

    @GetMapping
    public DeviceInfoService.DevicePair list(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return service.get(id, token);
    }
}
