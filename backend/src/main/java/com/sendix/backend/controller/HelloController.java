package com.sendix.backend.controller;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HelloController {

    @GetMapping("/")
    public String main() {
        return "ROOT";
    }

    @GetMapping("/api/hello")
    public String hello(
        @RequestParam(defaultValue = "World") String name
    ) {
        return "Hello " + name + "!";
    }
}