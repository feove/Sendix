package com.sendix.backend.service.storage;

import java.io.IOException;
import java.time.Duration;
import java.util.Set;

/** Private attachment storage. Keys are server-generated UUID strings, never user filenames. */
public interface StorageBackend {
    String store(byte[] contents) throws IOException;
    byte[] read(String key) throws IOException;
    void delete(String key) throws IOException;
    void deleteOrphans(Set<String> referencedKeys, Duration minAge) throws IOException;
}
