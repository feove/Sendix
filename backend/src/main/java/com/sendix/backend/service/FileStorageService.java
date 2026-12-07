package com.sendix.backend.service;

import com.sendix.backend.service.storage.StorageBackend;
import org.springframework.stereotype.Service;

import java.io.IOException;
import java.time.Duration;
import java.util.Set;

/** Existing API facade: transfer and cleanup services need no changes. */
@Service
public class FileStorageService {
    private final StorageBackend backend;

    public FileStorageService(StorageBackend backend) {
        this.backend = backend;
    }

    public String store(byte[] contents) throws IOException {
        return backend.store(contents);
    }

    public byte[] read(String key) throws IOException {
        return backend.read(key);
    }

    public void delete(String key) throws IOException {
        backend.delete(key);
    }

    public void deleteOrphans(Set<String> referencedKeys, Duration minAge) throws IOException {
        backend.deleteOrphans(referencedKeys, minAge);
    }
}
