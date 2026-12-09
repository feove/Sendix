#!/usr/bin/env python3
"""M19 Sendix: atomic checked upgrade from M18 (pattern -> hex -> review; code items).

Do not edit secrets or access production. Review staged diff and test locally before deployment.
"""
from pathlib import Path
import os, re, tempfile

ROOT = Path(__file__).resolve().parents[2]
changes = {}

def read(path):
    p = ROOT/path
    if not p.is_file():
        raise RuntimeError(f'M19 required source missing: {path}')
    return p.read_text(encoding='utf-8')

def once(body, old, new, path):
    """Replace one known source fragment, allowing harmless whitespace differences.

    Refuse ambiguous matches or changed code. This preserves atomic patch safety.
    """
    num = body.count(old)
    if num == 1:
        return body.replace(old, new, 1)
    if num > 1:
        raise RuntimeError(f'M19 ambiguous source: {path}: {old[:110]!r}')

    # The M18 source uses several formats for one-line and multiline Java
    # accessor methods. Only ignore whitespace, not meaningful tokens.
    segments = re.findall(r'\S+', old)
    flexible = r'\s*'.join(map(re.escape, segments))
    matches = list(re.finditer(flexible, body, flags=re.S))
    if len(matches) == 1:
        return body[:matches[0].start()] + new + body[matches[0].end():]

    if 'public boolean isReceiverConfirmed()' in old and len(matches) == 0:
        accessor = re.compile(
            r'public\s+boolean\s+isReceiverConfirmed\s*\(\s*\)\s*\{\s*'
            r'return\s+(?:this\.)?receiverConfirmed\s*;\s*\}', re.S)
        matches = list(accessor.finditer(body))
        if len(matches) == 1:
            # Preserve the original accessor; add only the new getter.
            additional = '\n    public boolean isVerificationCodeVerified() { return verificationCodeVerified; }'
            return body[:matches[0].end()] + additional + body[matches[0].end():]

    raise RuntimeError(
        f'M19 source changed: {path}: expected exactly one anchor '
        f'({len(matches)} flexible matches): {old[:110]!r}')

def regex_one(body, pattern, replacement, path, flags=re.S):
    out, num = re.subn(pattern, replacement, body, flags=flags)
    if num != 1:
        raise RuntimeError(f'M19 source changed: {path}: expected regex once ({num}): {pattern[:105]!r}')
    return out

try:
    # --- Backend pairing challenge: 60 seconds after receiver matches a pattern. ---
    rel='backend/src/main/java/com/sendix/backend/entity/Transfer.java'
    s=read(rel)
    s=once(s, '''    @Column(name = "receiver_confirmed", nullable = false)
    private boolean receiverConfirmed;''', '''    @Column(name = "receiver_confirmed", nullable = false)
    private boolean receiverConfirmed;

    @Column(name = "verification_code_verified", nullable = false)
    private boolean verificationCodeVerified;''', rel)
    s=once(s, '''    public boolean isReceiverConfirmed() { return receiverConfirmed; }''', '''    public boolean isReceiverConfirmed() { return receiverConfirmed; }
    public boolean isVerificationCodeVerified() { return verificationCodeVerified; }''', rel)
    s=once(s, '''        this.receiverSessionId = receiverSessionId;
        this.status = TransferStatus.WAITING_FOR_CONFIRMATION;''', '''        this.receiverSessionId = receiverSessionId;
        // The second stage starts only after a receiver successfully draws the pattern.
        this.codeExpiresAt = Instant.now().plusSeconds(60);
        this.verificationCodeVerified = false;
        this.status = TransferStatus.WAITING_FOR_CONFIRMATION;''', rel)
    s=once(s, '''    public void confirmSender() {''', '''    public void markVerificationCodeVerified() {
        if (status != TransferStatus.WAITING_FOR_CONFIRMATION || verificationCodeVerified) {
            throw new IllegalStateException("Verification is not pending");
        }
        verificationCodeVerified = true;
    }

    public void confirmSender() {''', rel)
    changes[rel]=s

    rel='backend/src/main/java/com/sendix/backend/service/TransferService.java'
    s=read(rel)
    if 'static boolean isJpeg(byte[] data)' not in s:
        raise RuntimeError('M19 requires the previous JPEG trailer fix; install that first')
    jpeg_validation = '    // Lightweight JPEG structure validation; do not fully decode on the server.\n    // Cameras can append metadata after the JPEG end marker.\n    static boolean isJpeg(byte[] data) {\n        if (data.length < 16 || (data[0] & 0xff) != 0xff\n                || (data[1] & 0xff) != 0xd8 || (data[2] & 0xff) != 0xff) {\n            return false;\n        }\n        final int trailerLimit = 65536;\n        final int begin = Math.max(3, data.length - 2 - trailerLimit);\n        boolean foundEnd = false;\n        for (int i = data.length - 2; i >= begin; i--) {\n            if ((data[i] & 0xff) == 0xff && (data[i + 1] & 0xff) == 0xd9) {\n                foundEnd = true;\n                break;\n            }\n        }\n        if (!foundEnd) return false;\n        try (javax.imageio.stream.ImageInputStream input =\n                javax.imageio.ImageIO.createImageInputStream(new java.io.ByteArrayInputStream(data))) {\n            if (input == null) return false;\n            java.util.Iterator<javax.imageio.ImageReader> candidates = javax.imageio.ImageIO.getImageReaders(input);\n            if (!candidates.hasNext()) return false;\n            javax.imageio.ImageReader reader = candidates.next();\n            try {\n                reader.setInput(input, true, true);\n                int width = reader.getWidth(0);\n                int height = reader.getHeight(0);\n                return width > 0 && height > 0 && (long) width * height <= 80_000_000L;\n            } finally {\n                reader.dispose();\n            }\n        } catch (IOException | RuntimeException ex) {\n            return false;\n        }\n    }\n\n'
    s=regex_one(s, r'    // Lightweight JPEG signature validation\.[\s\S]*?(?=    private boolean isWebp)',
                lambda _: jpeg_validation, rel)
    s=once(s, 'import java.io.IOException;', '''import java.io.IOException;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.security.MessageDigest;
import java.security.GeneralSecurityException;''', rel)
    s=once(s, '''    public record TransferResponse(UUID id, String code, TransferStatus status,
            Instant expiresAt, boolean senderConfirmed, boolean receiverConfirmed)''', '''    public record TransferResponse(UUID id, String code, TransferStatus status,
            Instant expiresAt, boolean senderConfirmed, boolean receiverConfirmed,
            boolean verificationRequired)''', rel)
    s=once(s, '''    private void requireNotExpired(Transfer t) {
        if (retentionPolicy.isExpired(t)) {''', '''    private void requireNotExpired(Transfer t) {
        if (retentionPolicy.isExpired(t)
                || (t.getStatus() == TransferStatus.WAITING_FOR_CONFIRMATION
                    && !t.isVerificationCodeVerified() && t.isCodeExpired())) {''', rel)
    s=once(s, '''    @Transactional
    public ConfirmationResponse confirmTransfer(UUID transferId, String sessionToken) {''', '''    // Two characters are a human-readable matching check, NOT a strong authentication factor.
    // Generate deterministically with HMAC so only the sender can retrieve it; it is never stored raw.
    private String verificationCode(UUID transferId) {
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(patternKey, "HmacSHA256"));
            byte[] digest = mac.doFinal(("sendix-hex-stage:" + transferId)
                    .getBytes(StandardCharsets.UTF_8));
            return String.format(Locale.ROOT, "%02X", digest[0] & 0xff);
        } catch (GeneralSecurityException ex) {
            throw new IllegalStateException("HMAC-SHA256 unavailable", ex);
        }
    }

    @Transactional
    public TransferResponse verifyCode(UUID transferId, String sessionToken, String code) {
        UUID receiverId = requireSession(sessionToken);
        Transfer transfer = repository.findByIdForUpdate(transferId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (!receiverId.equals(transfer.getReceiverSessionId())) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND);
        }
        requireNotExpired(transfer);
        if (transfer.getStatus() != TransferStatus.WAITING_FOR_CONFIRMATION
                || transfer.isVerificationCodeVerified()) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Verification not pending");
        }
        String expected = verificationCode(transferId);
        String submitted = code == null ? "" : code.trim().toUpperCase(Locale.ROOT);
        if (!submitted.matches("[0-9A-F]{2}") || !MessageDigest.isEqual(
                submitted.getBytes(StandardCharsets.US_ASCII),
                expected.getBytes(StandardCharsets.US_ASCII))) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Incorrect verification code");
        }
        transfer.markVerificationCodeVerified();
        return toResponse(transfer, false);
    }

    @Transactional
    public ConfirmationResponse confirmTransfer(UUID transferId, String sessionToken) {''', rel)
    s=once(s, '''        requireNotExpired(transfer);
        if (transfer.getStatus() != TransferStatus.WAITING_FOR_CONFIRMATION
                && transfer.getStatus() != TransferStatus.TRANSFERRING)''', '''        requireNotExpired(transfer);
        if (!transfer.isVerificationCodeVerified()) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Verify the two-character code first");
        }
        if (transfer.getStatus() != TransferStatus.WAITING_FOR_CONFIRMATION
                && transfer.getStatus() != TransferStatus.TRANSFERRING)''', rel)
    s=once(s, '''        // Never return the raw pattern or its HMAC fingerprint.
        return new TransferResponse(transfer.getId(), null, status, transfer.getCodeExpiresAt(),
                transfer.isSenderConfirmed(), transfer.isReceiverConfirmed());''', '''        // Never expose the pattern or its fingerprint. The two-digit code is sender-only.
        boolean needsVerification = status == TransferStatus.WAITING_FOR_CONFIRMATION
                && !transfer.isVerificationCodeVerified();
        if (needsVerification && transfer.isCodeExpired()) {
            status = TransferStatus.EXPIRED;
            needsVerification = false;
        }
        String code = isSender && needsVerification ? verificationCode(transfer.getId()) : null;
        return new TransferResponse(transfer.getId(), code, status, transfer.getCodeExpiresAt(),
                transfer.isSenderConfirmed(), transfer.isReceiverConfirmed(), needsVerification);''', rel)
    # Rejected invalid content should never be uploaded: code blocks share strict 20-MiB package limit.
    s=once(s, '''            sum += "TEXT".equals(item.getItemType())
                    ? item.getTextContent().getBytes(StandardCharsets.UTF_8).length''', '''            sum += ("TEXT".equals(item.getItemType()) || "CODE".equals(item.getItemType()))
                    ? item.getTextContent().getBytes(StandardCharsets.UTF_8).length''', rel)
    s=once(s, '''    @Transactional(readOnly = true)
    public TextPackageResponse getTexts(UUID transferId, String sessionToken) {''', '''    public record CodeSubmission(String title, String language, String code) {}
    public record CodeItemResponse(UUID id, String title, String language,
                                   String code, Instant createdAt) {}
    public record CodePackageResponse(UUID transferId, List<CodeItemResponse> items) {}

    @Transactional
    public CodePackageResponse uploadCodes(UUID transferId, String sessionToken,
                                           List<CodeSubmission> codes) {
        UUID senderId = requireSession(sessionToken);
        Transfer transfer = requireTransferForSender(transferId, senderId);
        requireTransferring(transfer);
        if (codes == null || codes.isEmpty() || codes.size() > 10) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Provide 1 to 10 code snippets");
        }
        List<TransferItem> existing = itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId);
        if (existing.stream().anyMatch(item -> "CODE".equals(item.getItemType()))) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Code snippets already uploaded");
        }
        long bytes = 0;
        List<TransferItem> prepared = new java.util.ArrayList<>();
        java.util.Set<String> accepted = java.util.Set.of("python", "java", "bash", "javascript",
                "typescript", "json", "html", "css", "sql", "text");
        for (int i = 0; i < codes.size(); i++) {
            CodeSubmission code = codes.get(i);
            if (code == null || code.code() == null || code.code().isBlank()
                    || code.code().length() > 10000 || code.language() == null
                    || !accepted.contains(code.language())) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid code snippet");
            }
            String title = code.title() == null || code.title().isBlank()
                    ? code.language() + "-script-" + (i + 1) : code.title().trim();
            if (title.length() > 120 || title.contains("\\r") || title.contains("\\n")) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid snippet title");
            }
            bytes += code.code().getBytes(StandardCharsets.UTF_8).length;
            prepared.add(TransferItem.code(transferId, title, code.language(), code.code()));
        }
        if (existingPackageBytes(transferId) + bytes > MAX_PACKAGE_BYTES) {
            throw new ResponseStatusException(HttpStatus.PAYLOAD_TOO_LARGE, "Package limit is 20 MiB");
        }
        return new CodePackageResponse(transferId,
                itemRepository.saveAllAndFlush(prepared).stream()
                        .map(this::toCodeItemResponse).toList());
    }

    @Transactional(readOnly = true)
    public CodePackageResponse getCodes(UUID transferId, String sessionToken) {
        UUID receiverId = requireSession(sessionToken);
        Transfer transfer = requireTransferForReceiver(transferId, receiverId);
        if (transfer.getStatus() != TransferStatus.AVAILABLE) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Package not yet available");
        }
        return new CodePackageResponse(transferId,
                itemRepository.findAllByTransferIdOrderByCreatedAtAscIdAsc(transferId).stream()
                        .filter(item -> "CODE".equals(item.getItemType()))
                        .map(this::toCodeItemResponse).toList());
    }

    private CodeItemResponse toCodeItemResponse(TransferItem item) {
        return new CodeItemResponse(item.getId(), item.getCodeTitle(),
                item.getCodeLanguage(), item.getTextContent(), item.getCreatedAt());
    }

    @Transactional(readOnly = true)
    public TextPackageResponse getTexts(UUID transferId, String sessionToken) {''', rel)
    changes[rel]=s

    # Update the previous regression fixture: 1,025 trailing bytes is now valid.
    rel_test='backend/src/test/java/com/sendix/backend/service/TransferServiceJpegTests.java'
    if ROOT.joinpath(rel_test).is_file():
        test=read(rel_test)
        test=once(test, 'jpeg.length + 1025', 'jpeg.length + 65537', rel_test)
        changes[rel_test]=test

    rel='backend/src/main/java/com/sendix/backend/entity/TransferItem.java'
    s=read(rel)
    s=once(s, '''    @Column(name = "text_content", columnDefinition = "TEXT")
    private String textContent;''', '''    @Column(name = "text_content", columnDefinition = "TEXT")
    private String textContent;

    @Column(name = "code_title", length = 120)
    private String codeTitle;

    @Column(name = "code_language", length = 24)
    private String codeLanguage;''', rel)
    s=once(s, '''    public UUID getId() { return id; }''', '''    public static TransferItem code(UUID transferId, String title, String language, String source) {
        TransferItem item = new TransferItem();
        item.transferId = transferId;
        item.itemType = "CODE";
        item.codeTitle = title;
        item.codeLanguage = language;
        item.textContent = source;
        item.createdAt = Instant.now();
        return item;
    }

    public String getCodeTitle() { return codeTitle; }
    public String getCodeLanguage() { return codeLanguage; }
    public UUID getId() { return id; }''', rel)
    changes[rel]=s

    rel='backend/src/main/java/com/sendix/backend/controller/TransferController.java'
    s=read(rel)
    s=once(s, '''    @PostMapping("/{id}/confirm")''', '''    public record VerificationRequest(String code) {}

    @PostMapping("/{id}/verify-code")
    public TransferService.TransferResponse verifyCode(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody VerificationRequest request) {
        return transferService.verifyCode(id, token, request.code());
    }

    @PostMapping("/{id}/confirm")''', rel)
    s=once(s, '''    @GetMapping("/{id}/texts")''', '''    public record CodeUploadRequest(List<TransferService.CodeSubmission> codes) {}

    @PostMapping("/{id}/codes")
    public TransferService.CodePackageResponse uploadCodes(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody CodeUploadRequest request) {
        return transferService.uploadCodes(id, token, request.codes());
    }

    @GetMapping("/{id}/codes")
    public TransferService.CodePackageResponse getCodes(
            @PathVariable UUID id,
            @CookieValue(name = "sendix_session", required = false) String token) {
        return transferService.getCodes(id, token);
    }

    @GetMapping("/{id}/texts")''', rel)
    changes[rel]=s

    rel='backend/src/main/java/com/sendix/backend/security/ApiRequestGuardFilter.java'
    s=read(rel)
    s=once(s, '''        if ("POST".equals(method) && "/api/transfers/pair".equals(path)) {''', '''        if ("POST".equals(method) && path.matches("/api/transfers/[^/]+/verify-code")) {
            return new Rule("hex-verify", 60, 12, 4);
        }
        if ("POST".equals(method) && "/api/transfers/pair".equals(path)) {''', rel)
    s=s.replace('path.matches("/api/transfers/[^/]+/(files|texts)")', 'path.matches("/api/transfers/[^/]+/(files|texts|codes)")')
    changes[rel]=s
except Exception as ex:
    raise SystemExit(f'M19: stopped before changing any files: {ex}')

# Frontend transforms below.
try:
    rel='frontend/src/api.ts'
    s=read(rel)
    s=once(s, '''export type Transfer = { id: string; code: string | null; status: TransferStatus; expiresAt: string; senderConfirmed: boolean; receiverConfirmed: boolean };''', '''export type Transfer = { id: string; code: string | null; status: TransferStatus; expiresAt: string; senderConfirmed: boolean; receiverConfirmed: boolean; verificationRequired: boolean };''', rel)
    s=once(s, '''export type Attachment = { id: string; filename: string; mediaType: string; sizeBytes: number };''', '''export type Attachment = { id: string; filename: string; mediaType: string; sizeBytes: number };
export type CodeSnippetDraft = { title: string; language: string; code: string };
export type CodeItem = CodeSnippetDraft & { id: string; createdAt: string };''', rel)
    s=once(s, '''export const confirmTransfer = (id: string) =>''', '''export const verifyShortCode = (id: string, code: string) => api<Transfer>(`/transfers/${id}/verify-code`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }),
});
export const uploadCodes = (id: string, codes: CodeSnippetDraft[]) => api(`/transfers/${id}/codes`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ codes }),
});
export const getCodes = (id: string) => api<{ transferId: string; items: CodeItem[] }>(`/transfers/${id}/codes`);
export const confirmTransfer = (id: string) =>''', rel)
    changes[rel]=s

    rel='frontend/src/App.tsx'
    s=read(rel)
    if 'm18-final-polish-20261208' not in s:
        raise RuntimeError('M19 needs M18 final polish installed')
    s=once(s, '''  ApiError, completePackage, confirmTransfer, createTransfer, detectDevice, downloadAllFiles, downloadFile,
  ensureSession, getDevices, getFiles, getTexts, getTransfer, pairTransfer,
  publishDevice, uploadFile, uploadTexts, validateSelectedFiles,
  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer,''', '''  ApiError, completePackage, confirmTransfer, createTransfer, detectDevice, downloadAllFiles, downloadFile,
  ensureSession, getDevices, getFiles, getTexts, getCodes, getTransfer, pairTransfer, verifyShortCode,
  publishDevice, uploadFile, uploadTexts, uploadCodes, validateSelectedFiles,
  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer, type CodeItem, type CodeSnippetDraft,''', rel)
    s=once(s, "import PatternGrid from './PatternGrid';", "import PatternGrid from './PatternGrid';\nimport CodeSnippetEditor, { CodePreview, snippetName } from './CodeSnippet';\nimport { preflightImages } from './imagePreflight';", rel)
    s=once(s, '/* m18-final-polish-20261208 */', '/* m18-final-polish-20261208 */\n/* sendix-m19-pattern-hex-code-snippets */', rel)
    s=once(s, 'const MAX_TEXTS = 10;', 'const MAX_TEXTS = 10;\nconst MAX_CODES = 10;', rel)
    s=once(s, '''  const [texts, setTexts] = useState<string[]>([]);''', '''  const [texts, setTexts] = useState<string[]>([]);
  const [codes, setCodes] = useState<CodeSnippetDraft[]>([]);
  const [hexInput, setHexInput] = useState('');
  const [hexError, setHexError] = useState('');''', rel)
    s=once(s, '''  const [receivedTexts, setReceivedTexts] = useState<TextItem[]>([]);''', '''  const [receivedTexts, setReceivedTexts] = useState<TextItem[]>([]);
  const [receivedCodes, setReceivedCodes] = useState<CodeItem[]>([]);''', rel)
    s=once(s, '''  useEffect(() => {
    if (mode !== 'send' || transfer?.status !== 'WAITING_FOR_RECEIVER') return;''', '''  useEffect(() => {
    if (!transfer || !['WAITING_FOR_RECEIVER', 'WAITING_FOR_CONFIRMATION'].includes(transfer.status)
      || (transfer.status === 'WAITING_FOR_CONFIRMATION' && !transfer.verificationRequired)) return;''', rel)
    s=once(s, '''  }, [mode, transfer?.id, transfer?.status]);''', '''  }, [mode, transfer?.id, transfer?.status, transfer?.verificationRequired]);''', rel)
    s=once(s, '''    Promise.all([getTexts(id), getFiles(id)])
      .then(([textPackage, attachments]) => {''', '''    Promise.all([getTexts(id), getFiles(id), getCodes(id)])
      .then(([textPackage, attachments, codePackage]) => {''', rel)
    s=once(s, '''          setReceivedTexts(textPackage.items);
          setReceivedFiles(attachments);''', '''          setReceivedTexts(textPackage.items);
          setReceivedFiles(attachments);
          setReceivedCodes(codePackage.items);''', rel)
    s=once(s, '''    setReceivedTexts([]);
    setReceivedFiles([]);''', '''    setReceivedTexts([]);
    setReceivedCodes([]);
    setReceivedFiles([]);
    setHexInput('');
    setHexError('');''', rel)
    s=once(s, '''    setTexts([]);
    setFiles([]);''', '''    setTexts([]);
    setCodes([]);
    setFiles([]);''', rel)
    s=once(s, '''  function confirm() {''', '''  function verifyHex() {
    if (!transfer || busy || !/^[0-9A-F]{2}$/.test(hexInput.toUpperCase())) return;
    const id = transfer.id;
    setHexError('');
    void run(async () => {
      try {
        setTransfer(await verifyShortCode(id, hexInput.toUpperCase()));
        setHexInput('');
      } catch (err) {
        if (err instanceof ApiError && err.status === 400) {
          setHexError(t('wrongHexCode'));
          setHexInput('');
          return;
        }
        throw err;
      }
    });
  }
  function confirm() {''', rel)
    s=once(s, '''    const total = files.reduce((sum, file) => sum + file.size, 0)
      + picked.reduce((sum, file) => sum + file.size, 0)
      + texts.reduce((sum, text) => sum + new TextEncoder().encode(text).length, 0);''', '''    const total = files.reduce((sum, file) => sum + file.size, 0)
      + picked.reduce((sum, file) => sum + file.size, 0)
      + texts.reduce((sum, text) => sum + new TextEncoder().encode(text).length, 0)
      + codes.reduce((sum, code) => sum + new TextEncoder().encode(code.code).length, 0);''', rel)
    s=once(s, '''  const nonemptyTexts = texts.filter(text => text.trim().length > 0);''', '''  const nonemptyTexts = texts.filter(text => text.trim().length > 0);
  const nonemptyCodes = codes.filter(code => code.code.trim().length > 0);''', rel)
    s=once(s, '''  const packageBytes = files.reduce((sum, f) => sum + f.size, 0)
    + nonemptyTexts.reduce((sum, value) => sum + new TextEncoder().encode(value).length, 0);''', '''  const packageBytes = files.reduce((sum, f) => sum + f.size, 0)
    + nonemptyTexts.reduce((sum, value) => sum + new TextEncoder().encode(value).length, 0)
    + nonemptyCodes.reduce((sum, code) => sum + new TextEncoder().encode(code.code).length, 0);''', rel)
    s=once(s, '''  const canSend = (nonemptyTexts.length + files.length > 0)
    && !invalidText && packageBytes <= MAX_PACKAGE && nonemptyTexts.length <= MAX_TEXTS;''', '''  const canSend = (nonemptyTexts.length + files.length + nonemptyCodes.length > 0)
    && !invalidText && packageBytes <= MAX_PACKAGE
    && nonemptyTexts.length <= MAX_TEXTS && nonemptyCodes.length <= MAX_CODES;''', rel)
    s=once(s, '''  const canAutoConfirm = transfer?.status === 'WAITING_FOR_CONFIRMATION'
    && !mineConfirmed''', '''  const canAutoConfirm = transfer?.status === 'WAITING_FOR_CONFIRMATION'
    && !transfer.verificationRequired && !mineConfirmed''', rel)
    s=once(s, '''    || (transfer.status === 'WAITING_FOR_RECEIVER' && remaining === 0)
  );''', '''    || (transfer.status === 'WAITING_FOR_RECEIVER' && remaining === 0)
    || (transfer.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired && remaining === 0)
  );''', rel)
    s=once(s, '''        await validateSelectedFiles(files);
        if (nonemptyTexts.length) {''', '''        await validateSelectedFiles(files);
        await preflightImages(files);
        if (nonemptyTexts.length) {''', rel)
    s=once(s, '''          await uploadTexts(id, nonemptyTexts);
        }
        for (const [index, file]''', '''          await uploadTexts(id, nonemptyTexts);
        }
        if (nonemptyCodes.length) {
          setProgress(t('uploadingCodes'));
          await uploadCodes(id, nonemptyCodes);
        }
        for (const [index, file]''', rel)
    # Sender: pattern must remain visible until receiver solves it. Only then show hex.
    s=once(s, '''        {!transfer && !isSender && <form className="surface patternPanel"''', '''        {isSender && transfer?.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired &&
          <section className="surface patternPanel sendixHexPanel">
            <p className="eyebrow">{t('shortCodeTitle')}</p>
            {remaining > 0 ? <div className="sendixHexLayout">
              <strong className="sendixHexValue" aria-label={t('shortCodeTitle')}>{transfer.code}</strong>
              <PatternWatch seconds={remaining} label={t('secondsLeft', remaining)}/>
            </div> : <>
              <p className="expiredMessage">{t('pairingExpired')}</p>
              <button className="primary" onClick={clearTransfer}>{t('makeNewPattern')}</button>
            </>}
            <p className="muted">{t('shortCodeHintSender')}</p>
          </section>}
        {!isSender && transfer?.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired &&
          <form className="surface patternPanel sendixHexPanel" onSubmit={event => {event.preventDefault(); verifyHex();}}>
            <label className="fieldLabel" htmlFor="sendix-hex">{t('shortCodeTitle')}</label>
            <p className="muted">{t('shortCodeHintReceiver')}</p>
            <div className="sendixHexLayout">
              <input id="sendix-hex" className="sendixHexInput" inputMode="text"
                autoComplete="off" autoCapitalize="characters" spellCheck={false} maxLength={2}
                value={hexInput} onChange={event => {setHexInput(event.target.value.toUpperCase().replace(/[^0-9A-F]/g,''));setHexError('');}}
                placeholder="00" aria-label={t('shortCodeTitle')}/>
              <PatternWatch seconds={remaining} label={t('secondsLeft', remaining)}/>
            </div>
            {hexError && <p className="patternError" role="alert">{hexError}</p>}
            <button type="submit" className="primary" disabled={busy || remaining === 0 || hexInput.length !== 2}>{t('verifyShortCode')}</button>
            {remaining === 0 && <p className="patternError">{t('pairingExpired')}</p>}
          </form>}
        {!transfer && !isSender && <form className="surface patternPanel"''', rel)
    # Verification notice and manual button only appear after code stage.
    s=once(s, '''        {transfer?.status === 'WAITING_FOR_CONFIRMATION' && <aside className="pairingReviewNotice"''', '''        {transfer?.status === 'WAITING_FOR_CONFIRMATION' && !transfer.verificationRequired && <aside className="pairingReviewNotice"''', rel)
    s=once(s, '''          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && !canAutoConfirm && <button''', '''          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !transfer.verificationRequired && !mineConfirmed && !canAutoConfirm && <button''', rel)
    s=once(s, '''          <div className="statusTitle"><span''', '''          <div className="statusTitle"><span''', rel) # explicit sanity anchor
    # Receive code blocks as separate cards with safe React-based syntax colors.
    s=once(s, '''          {receivedFiles.map(attachment => <div key={attachment.id} className="fileRow">''', '''          {receivedCodes.map((item, index) => <article className="sendixReceivedCode" key={item.id}>
            <div className="sendixReceivedCodeHeader"><strong>{snippetName(item,index)}</strong>
              <button className="copyIconButton" title={t('copyCodeSnippet')}
                aria-label={t('copyCodeSnippet')} onClick={() => void copy(item.code, `code-${item.id}`)}>
                {feedback?.id === `code-${item.id}` ? '✓' : '⧉'}
              </button>
            </div>
            <CodePreview source={item.code} language={item.language}/>
          </article>)}
          {receivedFiles.map(attachment => <div key={attachment.id} className="fileRow">''', rel)
    # Split the editor from attachments, and add code entry with icons.
    s=once(s, '''    return <section className="surface editorPanel">''', '''    return <><section className="surface editorPanel">''', rel)
    s=once(s, '''      <button className="outlineButton" disabled={busy || texts.length >= MAX_TEXTS}
        onClick={() => setTexts(previous => [...previous, ''])}>{t('addText')}</button>
      <label htmlFor="files"''', '''      {codes.map((draft,index) => <CodeSnippetEditor key={index} index={index} draft={draft} disabled={busy}
        onChange={next => setCodes(previous => previous.map((code,i)=>i===index?next:code))}
        onRemove={() => setCodes(previous => previous.filter((_,i)=>i!==index))}/>)}
      <div className="sendixEditorButtons">
        <button className="outlineButton" disabled={busy || texts.length >= MAX_TEXTS}
          onClick={() => setTexts(previous => [...previous, ''])}>
          <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>{t('addText')}
        </button>
        <button className="outlineButton" disabled={busy || codes.length >= MAX_CODES}
          onClick={() => setCodes(previous => [...previous, {title:'',language:'python',code:''}])}>
          <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="m8 8-4 4 4 4m8-8 4 4-4 4m-4-11-4 14"/></svg>{t('addCode')}
        </button>
      </div>
    </section>
    <section className="surface editorPanel sendixAttachmentsCard">
      <label htmlFor="files"''', rel)
    s=once(s, ''' · {nonemptyTexts.length}/10 {t('texts')}</p>
    </section>;
  }
  function ownDevice()''', ''' · {nonemptyTexts.length}/10 {t('texts')} · {nonemptyCodes.length}/10 {t('codes')}</p>
    </section></>;
  }
  function ownDevice()''', rel)
    changes[rel]=s

    rel='frontend/src/App.css'
    s=read(rel)
    s+='''
/* M19: hex checkpoint, compact review pause, separate attachment card. */
.sendixHexLayout { display:flex; align-items:center; justify-content:center; gap:clamp(20px,6vw,90px); margin:14px auto; }
.sendixHexValue,.sendixHexInput { font:800 clamp(34px,7vw,56px)/1 ui-monospace,SFMono-Regular,Consolas,monospace; letter-spacing:.24em; color:var(--primary); }
.sendixHexValue { min-width:3.7ch; text-align:center; }
.sendixHexInput { max-width:4.4ch; text-align:center; padding:14px; border:1px solid var(--border); border-radius:12px; background:var(--surface); }
.sendixHexPanel { text-align:center; }
.autoConfirmPanel { position:relative; padding-right:100px; }
.autoConfirmPause { position:absolute; right:12px; top:50%; transform:translateY(-50%); background:var(--surface); padding:7px 12px; border:1px solid var(--border); border-radius:9px; text-decoration:none; color:var(--text); font-weight:700; }
.autoConfirmPause:hover { border-color:var(--primary); }
@media (max-width:440px) { .sendixHexLayout { gap:12px; } .sendixHexPanel .patternWatch { width:75px; height:75px; } .autoConfirmPanel {padding-right:70px;} .autoConfirmPause {right:6px;padding:6px 8px;} }
'''
    changes[rel]=s

    rel='frontend/src/i18n.ts'
    s=read(rel)
    if 'correctPattern:' not in s:
        raise RuntimeError('M19 M18 translation prerequisite missing')
    s=once(s, "    send: 'Send', receive: 'Receive',", '''    addCode: 'Add code', codes: 'code snippets', uploadingCodes: 'Uploading code snippets…',
    shortCodeTitle: 'Verification code', shortCodeHintSender: 'Tell the receiver these two characters.',
    shortCodeHintReceiver: 'Enter the two characters shown to the sender.',
    wrongHexCode: 'Incorrect code. Try again.', verifyShortCode: 'Verify code', copyCodeSnippet: 'Copy code',
    send: 'Send', receive: 'Receive',''', rel)
    s=once(s, "    send: 'Envoyer', receive: 'Recevoir',", '''    addCode: 'Ajouter du code', codes: 'extraits de code', uploadingCodes: 'Envoi des extraits de code…',
    shortCodeTitle: 'Code de vérification', shortCodeHintSender: 'Communique ces deux caractères au destinataire.',
    shortCodeHintReceiver: 'Saisis les deux caractères affichés chez l’expéditeur.',
    wrongHexCode: 'Code incorrect. Réessaie.', verifyShortCode: 'Vérifier le code', copyCodeSnippet: 'Copier le code',
    send: 'Envoyer', receive: 'Recevoir',''', rel)
    # Buttons already have '+' from M18 labels; new icon supplies plus. Remove duplicate text +.
    s=s.replace("addText: '+ Add text'", "addText: 'Add text'").replace("addText: '+ Ajouter un texte'", "addText: 'Ajouter un texte'")
    changes[rel]=s
except Exception as ex:
    raise SystemExit(f'M19: stopped before changing any files: {ex}')

# Keep existing E2E tests compatible with the server-enforced hex step.
TESTS = {
    'test_package_files_e2e.sh': ('"$TMP/sender.cookies"', '"$TMP/receiver.cookies"', '$id'),
    'test_pattern_pairing.sh': ('"$TMP/sender"', '"$TMP/receiver"', '$id'),
    'test_upload_rejections.sh': ('"$TMP/sender"', '"$TMP/receiver"', '$id'),
    'test_photos.sh': ('"$sender"', '"$receiver"', '$id'),
    'test_attachments.sh': ('"$SENDER"', '"$RECEIVER"', '$ID'),
    'test_r2_expiration.sh': ('"$TMP/send.cookies"', '"$TMP/recv.cookies"', '$id'),
}
for filename, (sender_cookie, receiver_cookie, tid) in TESTS.items():
    rel='scripts/tests/'+filename
    file=ROOT/rel
    if not file.is_file():
        continue
    src=read(rel)
    if '/verify-code' in src:
        continue
    match=re.search(r'(?m)^curl[^\n]*"\$BASE/api/transfers/\$(?:id|ID)/confirm"', src)
    if match is None:
        raise SystemExit('M19 cannot locate confirmation in '+rel+'; no files changed')
    snippet=f'''# M19: receiver must enter sender-only two-character code.
m19_hex="$(curl -fsS -b {sender_cookie} "$BASE/api/transfers/{tid}" | jq -r '.code // empty')"
[[ "$m19_hex" =~ ^[0-9A-F]{{2}}$ ]] || {{ echo "FAIL: sender-only hex challenge missing" >&2; exit 1; }}
curl -fsS -b {receiver_cookie} -H 'Content-Type: application/json' \\
  -d "$(jq -nc --arg code "$m19_hex" '{{code:$code}}')" \\
  "$BASE/api/transfers/{tid}/verify-code" >/dev/null
'''
    src=src[:match.start()]+snippet+src[match.start():]
    if filename == 'test_pattern_pairing.sh':
        # Ensure a previously matched pattern alone cannot authorize file uploads.
        security_checks='''# M19: pattern success alone must not allow confirmation.
status="$(curl -sS -o /dev/null -w '%{http_code}' -b "$TMP/sender" -X POST \
  "$BASE/api/transfers/$id/confirm")"
[[ "$status" == 409 ]] || { echo "FAIL: confirmation without hex succeeded ($status)" >&2; exit 1; }
echo 'PASS: pattern alone cannot confirm (409)'
receiver_view="$(curl -fsS -b "$TMP/receiver" "$BASE/api/transfers/$id")"
[[ "$(jq -r '.code // empty' <<<"$receiver_view")" == '' ]] || { echo 'FAIL: receiver can see hex' >&2; exit 1; }
echo 'PASS: hex code is sender-only'
'''
        src=once(src, '# M19: receiver must enter sender-only two-character code.',
                 security_checks+'# M19: receiver must enter sender-only two-character code.', rel)
    if filename == 'test_package_files_e2e.sh':
        readiness='''# Wake Render Free BEFORE creating sessions (cold starts may exceed 45s).
if [[ "$BASE" == https://*.onrender.com* ]]; then
  echo 'Checking Render readiness...'
  status="$(curl -sS --max-time 135 -o /dev/null -w '%{http_code}' "$BASE/api/sessions/me")" || {
    echo 'FAIL: Render not ready within 135 seconds' >&2; exit 1;
  }
  [[ "$status" == 401 || "$status" == 200 ]] || {
    echo "FAIL: Render readiness HTTP $status" >&2; exit 1;
  }
fi

'''
        marker='curl -fsS --max-time 45 -c "$TMP/sender.cookies"'
        src=once(src,marker,readiness+marker,rel)
        src=src.replace('--max-time 45','--max-time 90')
    changes[rel]=src

# Validate all expected files first. Never partially update on mismatched user source.
if not changes or any(not body for body in changes.values()):
    raise SystemExit('M19: no valid edits')
for relative, body in changes.items():
    destination=ROOT/relative
    fd,tmp=tempfile.mkstemp(prefix='.sendix-m19-', dir=destination.parent)
    try:
        os.chmod(tmp,destination.stat().st_mode & 0o777)
        with os.fdopen(fd,'w',encoding='utf-8') as out:
            out.write(body)
        os.replace(tmp,destination)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
    print('Updated:',relative)
print('M19 installed: run frontend build, Maven tests, integration tests before deployment.')
