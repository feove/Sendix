package com.sendix.backend.service.storage;

import jakarta.annotation.PreDestroy;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.stereotype.Component;
import software.amazon.awssdk.auth.credentials.AwsBasicCredentials;
import software.amazon.awssdk.auth.credentials.StaticCredentialsProvider;
import software.amazon.awssdk.core.sync.RequestBody;
import software.amazon.awssdk.core.checksums.RequestChecksumCalculation;
import software.amazon.awssdk.regions.Region;
import software.amazon.awssdk.services.s3.S3Client;
import software.amazon.awssdk.services.s3.S3Configuration;
import software.amazon.awssdk.services.s3.model.DeleteObjectRequest;
import software.amazon.awssdk.services.s3.model.GetObjectRequest;
import software.amazon.awssdk.services.s3.model.ListObjectsV2Request;
import software.amazon.awssdk.services.s3.model.NoSuchKeyException;
import software.amazon.awssdk.services.s3.model.PutObjectRequest;
import software.amazon.awssdk.core.exception.SdkException;

import java.io.FileNotFoundException;
import java.io.IOException;
import java.net.URI;
import java.time.Duration;
import java.time.Instant;
import java.util.Set;
import java.util.UUID;

/** R2's EU jurisdiction endpoint is supplied unchanged via R2_ENDPOINT. */
@Component
@ConditionalOnProperty(name = "sendix.storage.mode", havingValue = "r2")
public class R2StorageBackend implements StorageBackend {
    private static final String PREFIX = "sendix/";
    private final S3Client client;
    private final String bucket;

    public R2StorageBackend(
            @Value("${R2_ENDPOINT:}") String endpoint,
            @Value("${R2_BUCKET:}") String bucket,
            @Value("${R2_ACCESS_KEY_ID:}") String accessKey,
            @Value("${R2_SECRET_ACCESS_KEY:}") String secretKey) {
        if (endpoint.isBlank() || bucket.isBlank() || accessKey.isBlank() || secretKey.isBlank()) {
            throw new IllegalStateException("R2 mode requires R2_ENDPOINT, R2_BUCKET, R2_ACCESS_KEY_ID and R2_SECRET_ACCESS_KEY");
        }
        if (!endpoint.startsWith("https://")) {
            throw new IllegalArgumentException("R2_ENDPOINT must use HTTPS");
        }
        this.bucket = bucket;
        this.client = S3Client.builder()
                .endpointOverride(URI.create(endpoint))
                .region(Region.of("auto"))
                .credentialsProvider(StaticCredentialsProvider.create(
                        AwsBasicCredentials.create(accessKey, secretKey)))
                .serviceConfiguration(S3Configuration.builder()
                        .pathStyleAccessEnabled(true)
                        .chunkedEncodingEnabled(false)
                        .build())
                .requestChecksumCalculation(RequestChecksumCalculation.WHEN_REQUIRED)
                .build();
    }

    private String objectName(String key) {
        return PREFIX + UUID.fromString(key).toString();
    }

    @Override
    public String store(byte[] contents) throws IOException {
        String key = UUID.randomUUID().toString();
        try {
            client.putObject(PutObjectRequest.builder()
                    .bucket(bucket).key(objectName(key))
                    .contentType("application/octet-stream")
                    .build(), RequestBody.fromBytes(contents));
            return key;
        } catch (SdkException e) {
            throw new IOException("R2 upload failed", e);
        }
    }

    @Override
    public byte[] read(String key) throws IOException {
        try {
            return client.getObjectAsBytes(GetObjectRequest.builder()
                    .bucket(bucket).key(objectName(key)).build()).asByteArray();
        } catch (NoSuchKeyException e) {
            throw new FileNotFoundException("Attachment not found");
        } catch (SdkException e) {
            throw new IOException("R2 download failed", e);
        }
    }

    @Override
    public void delete(String key) throws IOException {
        try {
            client.deleteObject(DeleteObjectRequest.builder()
                    .bucket(bucket).key(objectName(key)).build());
        } catch (SdkException e) {
            throw new IOException("R2 deletion failed", e);
        }
    }

    @Override
    public void deleteOrphans(Set<String> referencedKeys, Duration minAge) throws IOException {
        Instant cutoff = Instant.now().minus(minAge);
        try {
            for (var page : client.listObjectsV2Paginator(ListObjectsV2Request.builder()
                    .bucket(bucket).prefix(PREFIX).build())) {
                for (var object : page.contents()) {
                    String path = object.key();
                    if (!path.startsWith(PREFIX)) continue;
                    String key = path.substring(PREFIX.length());
                    try {
                        UUID.fromString(key);
                    } catch (IllegalArgumentException ignored) {
                        continue; // Never touch unrelated objects.
                    }
                    if (!referencedKeys.contains(key) && object.lastModified().isBefore(cutoff)) {
                        delete(key);
                    }
                }
            }
        } catch (SdkException e) {
            throw new IOException("R2 orphan sweep failed", e);
        }
    }

    @PreDestroy
    public void close() {
        client.close();
    }
}
