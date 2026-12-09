#!/usr/bin/env python3
"""Improve R2 server-side diagnostics without returning cloud errors to browsers.

No credentials are read or logged. Re-runnable, fails on unexpected source structure.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
rel = 'backend/src/main/java/com/sendix/backend/service/storage/R2StorageBackend.java'
p = ROOT / rel
if not p.is_file():
    raise SystemExit(f'Missing {rel}; did you commit the storage/ folder?')
src = p.read_text()

def once(old, new):
    global src
    if new in src:
        return
    if src.count(old) != 1:
        raise SystemExit(f'Unexpected source structure for {rel}: {old[:90]}')
    src = src.replace(old, new, 1)

once('import jakarta.annotation.PreDestroy;',
     'import jakarta.annotation.PreDestroy;\nimport org.slf4j.Logger;\nimport org.slf4j.LoggerFactory;')
once('import software.amazon.awssdk.services.s3.model.PutObjectRequest;',
     'import software.amazon.awssdk.services.s3.model.PutObjectRequest;\nimport software.amazon.awssdk.services.s3.model.S3Exception;')
once('    private static final String PREFIX = "sendix/";',
     '    private static final String PREFIX = "sendix/";\n    private static final Logger LOGGER = LoggerFactory.getLogger(R2StorageBackend.class);')

for operation, message in [
    ('upload', 'R2 upload failed'),
    ('download', 'R2 download failed'),
    ('deletion', 'R2 deletion failed'),
    ('orphan sweep', 'R2 orphan sweep failed'),
]:
    once(f'        }} catch (SdkException e) {{\n            throw new IOException("{message}", e);',
         f'        }} catch (SdkException e) {{\n            logFailure("{operation}", e);\n            throw new IOException("{message}", e);')

method = '''    /** Do not log access keys, secret keys, object bodies, or request payloads. */
    private static void logFailure(String operation, SdkException error) {
        if (error instanceof S3Exception s3) {
            String code = s3.awsErrorDetails() == null ? "unknown" : s3.awsErrorDetails().errorCode();
            LOGGER.error("R2 {} failed: S3 HTTP {}, code={}, requestId={}",
                    operation, s3.statusCode(), code, s3.requestId());
        } else {
            // Non-S3 errors (for example TLS or connectivity) need an exception trace.
            LOGGER.error("R2 {} failed: client exception {}", operation,
                    error.getClass().getSimpleName(), error);
        }
    }

'''
once('    @PreDestroy\n    public void close() {', method + '    @PreDestroy\n    public void close() {')
p.write_text(src)
print('R2 diagnostics installed. Server logs will include S3 status/error code, never R2 credentials.')
