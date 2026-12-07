package com.sendix.backend.service.storage;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.time.Duration;
import java.time.Instant;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Stream;

@Component
@ConditionalOnProperty(name = "sendix.storage.mode", havingValue = "local", matchIfMissing = true)
public class LocalStorageBackend implements StorageBackend {
    private final Path directory;

    public LocalStorageBackend(@Value("${sendix.storage.directory:./data/uploads}") String path)
            throws IOException {
        directory = Path.of(path).toAbsolutePath().normalize();
        Files.createDirectories(directory);
    }

    private Path resolve(String key) {
        return directory.resolve(UUID.fromString(key).toString());
    }

    @Override
    public String store(byte[] contents) throws IOException {
        String key = UUID.randomUUID().toString();
        Files.write(resolve(key), contents, StandardOpenOption.CREATE_NEW);
        return key;
    }

    @Override
    public byte[] read(String key) throws IOException {
        return Files.readAllBytes(resolve(key));
    }

    @Override
    public void delete(String key) throws IOException {
        Files.deleteIfExists(resolve(key));
    }

    @Override
    public void deleteOrphans(Set<String> referencedKeys, Duration minAge) throws IOException {
        Instant cutoff = Instant.now().minus(minAge);
        try (Stream<Path> paths = Files.list(directory)) {
            for (Path path : paths.filter(Files::isRegularFile).toList()) {
                String key = path.getFileName().toString();
                try {
                    UUID.fromString(key);
                    if (!referencedKeys.contains(key)
                            && Files.getLastModifiedTime(path).toInstant().isBefore(cutoff)) {
                        Files.deleteIfExists(path);
                    }
                } catch (IllegalArgumentException ignored) {
                    // Do not touch unexpected filenames.
                }
            }
        }
    }
}
