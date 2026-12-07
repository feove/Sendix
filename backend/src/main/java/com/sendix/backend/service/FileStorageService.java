package com.sendix.backend.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.UUID;

@Service
public class FileStorageService {
    private final Path storageDirectory;

    public FileStorageService(@Value("${sendix.storage.directory:./data/uploads}") String directory)
            throws IOException {
        storageDirectory = Path.of(directory).toAbsolutePath().normalize();
        Files.createDirectories(storageDirectory);
    }

    public String store(byte[] contents) throws IOException {
        String key = UUID.randomUUID().toString();
        Files.write(storageDirectory.resolve(key), contents, StandardOpenOption.CREATE_NEW);
        return key;
    }

    public byte[] read(String key) throws IOException {
        return Files.readAllBytes(storageDirectory.resolve(UUID.fromString(key).toString()));
    }

    public void delete(String key) throws IOException {
        Files.deleteIfExists(storageDirectory.resolve(UUID.fromString(key).toString()));
    }
}
