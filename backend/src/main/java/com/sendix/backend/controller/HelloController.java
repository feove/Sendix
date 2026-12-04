package com.sendix.backend.controller;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HelloController {

    @GetMapping("/")
    public String main() {
        return "main";
    }

    @GetMapping("/api/hello")
    public String hello() {
        return "Hello from Sendix!";
    }
}