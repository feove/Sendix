package com.sendix.backend.controller;

import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HelloController {

    @GetMapping("/easteregg")
    public String egg() {
        return "That was the first thing I thought of when I saw the title of this project.";
    }
}
