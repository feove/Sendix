#!/usr/bin/env python3
"""Install pattern-based pairing into Sendix (M17). Uses checked, atomic source edits.

Applies to Sendix post-M16. Never reads .env and never modifies credentials.
All source transformations must validate before anything is written.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
planned: dict[str, str] = {}

def read(rel):
    path = ROOT / rel
    if not path.is_file():
        raise SystemExit(f'M17: required file not found: {rel}')
    return path.read_text()

def one(src, before, after, rel):
    count = src.count(before)
    if count != 1:
        raise SystemExit(f'M17: expected one source anchor in {rel}, found {count}: {before[:110]!r}')
    return src.replace(before, after, 1)

def regex_one(src, pattern, replacement, rel, flags=re.S):
    out, count = re.subn(pattern, replacement, src, count=0, flags=flags)
    if count != 1:
        raise SystemExit(f'M17: expected one pattern in {rel}, found {count}: {pattern[:110]!r}')
    return out

# --- backend service ---
rel = 'backend/src/main/java/com/sendix/backend/service/TransferService.java'
src = read(rel)
if 'PairingPattern.fingerprint' in src:
    raise SystemExit('M17: already installed. Do not run twice.')
src = one(src, '    private static final String HEX = "0123456789ABCDEF";\n', '', rel)
src = one(src, '    private final int codeLength;', '    private final byte[] patternKey;', rel)
src = src.replace('import org.springframework.core.env.Environment;\n', '').replace('import org.springframework.core.env.Profiles;\n', '')
constructor = '''    public TransferService(
            TransferRepository repository,
            TransferItemRepository itemRepository,
            SessionService sessionService,
            FileStorageService fileStorageService,
            RetentionPolicy retentionPolicy,
            @Value("${SENDIX_PATTERN_SECRET:}") String secret
    ) {
        this.repository = repository;
        this.itemRepository = itemRepository;
        this.sessionService = sessionService;
        this.fileStorageService = fileStorageService;
        this.retentionPolicy = retentionPolicy;
        // Local development uses an ephemeral key; production should configure a stable secret.
        if (secret == null || secret.isBlank()) {
            byte[] ephemeral = new byte[32];
            random.nextBytes(ephemeral);
            this.patternKey = ephemeral;
        } else {
            this.patternKey = secret.getBytes(StandardCharsets.UTF_8);
            if (this.patternKey.length < 16) {
                throw new IllegalArgumentException("SENDIX_PATTERN_SECRET must be at least 16 bytes");
            }
        }
    }

'''
# Match the whole constructor, irrespective of a nested Spring Environment parameter
# or the dev-only pairing code validation block.
src = regex_one(src, r'    public TransferService\([\s\S]*?(?=    public record TransferResponse)', lambda _: constructor, rel)
# Preserve the current response schema (code: null), avoiding a constructor arity error.
src = regex_one(src, r'    @Transactional\n    public TransferResponse createTransfer\(String sessionToken\) \{[\s\S]*?\n    \}\n\n    @Transactional\(readOnly = true\)', '''    @Transactional
    public TransferResponse createTransfer(String sessionToken, String pattern) {
        UUID sessionId = requireSession(sessionToken);
        String fingerprint = fingerprint(pattern);
        Instant now = Instant.now();
        repository.expireOldCodes(TransferStatus.WAITING_FOR_RECEIVER, TransferStatus.EXPIRED, now);
        if (repository.existsByPairingCodeAndCodeExpiresAtAfter(fingerprint, now)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "This pattern is in use. Please draw a different one");
        }
        Transfer saved = repository.saveAndFlush(
                new Transfer(sessionId, fingerprint, now.plus(CODE_DURATION)));
        return toResponse(saved, true);
    }

    @Transactional(readOnly = true)''', rel)
src = regex_one(src, r'    @Transactional\n    public PairResponse pairTransfer\(String sessionToken, String code\) \{[\s\S]*?\n    \}\n\n    @Transactional\n    public ConfirmationResponse', '''    @Transactional
    public PairResponse pairTransfer(String sessionToken, String pattern) {
        UUID receiverId = requireSession(sessionToken);
        String digest = fingerprint(pattern);
        Instant now = Instant.now();
        Transfer found = repository.findByPairingCodeAndStatusAndCodeExpiresAtAfter(
                digest, TransferStatus.WAITING_FOR_RECEIVER, now)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND,
                        "Pattern not found or expired"));
        // Recheck under a row lock: two receivers cannot claim a pattern concurrently.
        Transfer transfer = repository.findByIdForUpdate(found.getId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (transfer.getStatus() != TransferStatus.WAITING_FOR_RECEIVER
                || !transfer.getCodeExpiresAt().isAfter(now)) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Pattern already used or expired");
        }
        if (transfer.getSenderSessionId().equals(receiverId)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT,
                    "Cannot pair with your own session");
        }
        requireNotExpired(transfer);
        transfer.pairWith(receiverId);
        return new PairResponse(transfer.getId(), transfer.getStatus());
    }

    @Transactional
    public ConfirmationResponse''', rel)
src = regex_one(src, r'    private String generateAvailableCode\(Instant now\) \{[\s\S]*?\n    \}\n\n    private TransferResponse toResponse', '''    private String fingerprint(String pattern) {
        try {
            return PairingPattern.fingerprint(PairingPattern.validate(pattern), patternKey);
        } catch (IllegalArgumentException exception) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, exception.getMessage());
        }
    }

    private TransferResponse toResponse''', rel)
src = regex_one(src,
    r'        String code = isSender[^;]*;\s*return new TransferResponse\(transfer\.getId\(\), code,',
    lambda _: '        // Never return the raw pattern or its HMAC fingerprint.\n        return new TransferResponse(transfer.getId(), null,', rel)
planned[rel] = src

rel = 'backend/src/main/java/com/sendix/backend/entity/Transfer.java'
src = read(rel)
src = regex_one(src, r'(@Column\(name = "pairing_code", nullable = false, length = )12(\))', r'\g<1>64\2', rel)
planned[rel] = src

rel = 'backend/src/main/java/com/sendix/backend/controller/TransferController.java'
src = read(rel)
src = src.replace('import com.sendix.backend.dto.PairTransferRequest;\n','')
src = one(src, '    @PostMapping\n    public ResponseEntity<TransferService.TransferResponse> create(', '''    /** Only the server keeps a keyed fingerprint; never return the drawn pattern. */
    public record PatternRequest(String pattern) {}

    @PostMapping
    public ResponseEntity<TransferService.TransferResponse> create(''', rel)
src = one(src, '''@CookieValue(name = "sendix_session", required = false) String token) {
        return ResponseEntity.status(HttpStatus.CREATED).body(transferService.createTransfer(token));''', '''@CookieValue(name = "sendix_session", required = false) String token,
            @RequestBody PatternRequest request) {
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(transferService.createTransfer(token, request.pattern()));''', rel)
src = one(src, '''@RequestBody PairTransferRequest request) {
        return transferService.pairTransfer(token, request.code());''', '''@RequestBody PatternRequest request) {
        return transferService.pairTransfer(token, request.pattern());''', rel)
planned[rel] = src

rel = 'backend/src/main/java/com/sendix/backend/security/ApiRequestGuardFilter.java'
src = read(rel)
src = one(src, 'new Rule("pair", 120, 60, 6)', 'new Rule("pair", 60, 20, 4)', rel)
planned[rel] = src

# --- API: use a pattern instead of returning a code ---
rel = 'frontend/src/api.ts'
src = read(rel)
src = one(src, "export const createTransfer = () => api<Transfer>('/transfers', { method: 'POST' });", '''export const createTransfer = (pattern: string) => api<Transfer>('/transfers', {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pattern }),
});''', rel)
src = one(src, "export const pairTransfer = (code: string) => api<PairResult>('/transfers/pair', {", "export const pairTransfer = (pattern: string) => api<PairResult>('/transfers/pair', {", rel)
src = one(src, 'body: JSON.stringify({ code }),', 'body: JSON.stringify({ pattern }),', rel)
planned[rel] = src

# --- React interface: a pattern pad replaces both code widgets ---
rel = 'frontend/src/App.tsx'
src = read(rel)
src = one(src, "import './App.css';", "import PatternGrid from './PatternGrid';\nimport { encodePattern, isValidPattern } from './pattern';\nimport './App.css';", rel)
src = src.replace(", code: null } : current)", " } : current)")
src = one(src, "const [pairingCode, setPairingCode] = useState('');", '''const [senderPattern, setSenderPattern] = useState<number[]>([]);
  const [receiverPattern, setReceiverPattern] = useState<number[]>([]);''', rel)
src = one(src, "    setPairingCode('');", '''    setSenderPattern([]);
    setReceiverPattern([]);''', rel)
src = one(src, '''  function startTransfer() {
    void run(async () => {
      const created = await createTransfer();''', '''  function startTransfer() {
    if (!isValidPattern(senderPattern)) { setError(t('patternInvalid')); return; }
    void run(async () => {
      const created = await createTransfer(encodePattern(senderPattern));''', rel)
src = one(src, '''  function pair() {
    void run(async () => {''', '''  function pair() {
    if (!isValidPattern(receiverPattern)) { setError(t('patternInvalid')); return; }
    void run(async () => {''', rel)
src = regex_one(src, r'pairTransfer\(pairingCode\.trim\(\)\.toUpperCase\(\)\)', 'pairTransfer(encodePattern(receiverPattern))', rel)
src = one(src, "throw new Error(t('wrongCode'));", "throw new Error(t('wrongPattern'));", rel)
src = regex_one(src,
    r'\s*\{isSender && \(!transfer \|\| codeExpired \|\| transfer\?\.status === \'CANCELLED\'\) &&\s*<button className=\"primary generateButton\"[\s\S]*?</button>\}',
    '', rel)

# Replace all old numeric code panels with sender/receiver gesture grids.
src = regex_one(src, r'        \{/\* The pairing code always appears above peer/device information\. \*/\}[\s\S]*?(?=        \{!transfer && isSender)', '''        {isSender && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&
          <section className="surface codeBox patternPanel patternSenderPreview">
            <p className="eyebrow">{t('patternLabel')}</p>
            {!codeExpired ? <>
              <PatternGrid value={senderPattern} onChange={() => {}} disabled label={t('patternLabel')}/>
              <p className="muted codeHint">{t('patternValid', remaining)}</p>
            </> : <>
              <p className="expiredMessage">{t('pairingExpired')}</p>
              <p className="muted caption">{t('newCodeHint')}</p>
            </>}
          </section>}

        {!transfer && !isSender && <form className="surface patternPanel"
          onSubmit={event => { event.preventDefault(); pair(); }}>
          <label className="fieldLabel">{t('enterPattern')}</label>
          <p className="patternHelp">{t('patternHelp')}</p>
          <PatternGrid value={receiverPattern} onChange={setReceiverPattern}
            disabled={busy} label={t('enterPattern')}/>
          <div className="patternActions">
            <button type="button" className="outlineButton" onClick={() => setReceiverPattern([])}
              disabled={busy || receiverPattern.length === 0}>{t('clearPattern')}</button>
            <button type="submit" className="primary" disabled={busy || !ready || !isValidPattern(receiverPattern)}>
              {busy ? t('connectingDevices') : t('confirmPattern')}
            </button>
          </div>
          <p className={`patternStatus ${isValidPattern(receiverPattern) ? 'patternStatusValid' : ''}`}>
            {t('patternCount', receiverPattern.length)}
          </p>
        </form>}

        {isSender && (!transfer || codeExpired || transfer.status === 'CANCELLED') &&
          <section className="surface patternPanel">
            <p className="eyebrow">{t('createPattern')}</p>
            <p className="patternHelp">{t('patternHelp')}</p>
            <PatternGrid value={senderPattern} onChange={setSenderPattern}
              disabled={busy} label={t('createPattern')}/>
            <div className="patternActions">
              <button type="button" className="outlineButton" disabled={busy || senderPattern.length === 0}
                onClick={() => setSenderPattern([])}>{t('clearPattern')}</button>
              <button type="button" className="primary" disabled={busy || !ready || !canSend || !isValidPattern(senderPattern)}
                onClick={startTransfer}>{busy ? t('generating') : t('confirmPattern')}</button>
            </div>
            <p className={`patternStatus ${isValidPattern(senderPattern) ? 'patternStatusValid' : ''}`}>
              {t('patternCount', senderPattern.length)}
            </p>
          </section>}

''', rel)
# Ensure Send Again asks for a new sender pattern, preserving the draft.
src = one(src, '<button className="primary" disabled={busy} onClick={startTransfer}>{t(\'sendAgain\')}</button>',
'''<button className="primary" disabled={busy} onClick={() => { clearTransfer(); setMode('send'); }}>{t('sendAgain')}</button>''', rel)
planned[rel] = src

# UI translations and minimal new keys in EN/FR, preserving existing translations.
rel = 'frontend/src/i18n.ts'
src = read(rel)
src = one(src, "generate: 'Generate Code',", "generate: 'Create transfer',", rel)
src = one(src, "generate: 'Générer un code',", "generate: 'Créer le transfert',", rel)
src = one(src, "samePackageHint: 'Send again prepares a new pairing code with the same local draft.',",
              "samePackageHint: 'Send again lets you draw a new pattern with the same local draft.',", rel)
src = one(src, "samePackageHint: '« Envoyer à nouveau » crée un nouveau code en conservant le brouillon.',",
              "samePackageHint: '« Envoyer à nouveau » permet de dessiner un nouveau motif en conservant le brouillon.',", rel)
src = one(src, "pairingExpired: 'This code has expired.',", "pairingExpired: 'This pattern has expired.',", rel)
src = one(src, "pairingExpired: 'Ce code a expiré.',", "pairingExpired: 'Ce motif a expiré.',", rel)
src = one(src, "newCodeHint: 'Your text and selected files are preserved. A new transfer will be created.',", "newCodeHint: 'Your draft is preserved. Draw a new pattern to start again.',", rel)
src = one(src, "newCodeHint: 'Tes textes et fichiers sont conservés. Un nouveau transfert sera créé.',", "newCodeHint: 'Ton brouillon est conservé. Dessine un nouveau motif pour recommencer.',", rel)
src = one(src, "    status_WAITING_FOR_RECEIVER: 'WAITING FOR RECEIVER',", '''    patternLabel: 'YOUR CONNECTION PATTERN', createPattern: 'Draw a connection pattern',
    enterPattern: 'Reproduce the sender’s pattern',
    patternHelp: 'Connect 6–9 different dots in one gesture, with at least two turns. You can redraw it.',
    clearPattern: 'Reset', patternCount: '{0}/9 dots selected',
    patternInvalid: 'Choose 6–9 different dots with at least two turns.',
    wrongPattern: 'Incorrect or expired pattern. Clear and try again.',
    patternValid: 'Draw this pattern on the other device within {0} seconds. Do not share a screenshot.',
    status_WAITING_FOR_RECEIVER: 'WAITING FOR RECEIVER',''', rel)
src = one(src, "    status_WAITING_FOR_RECEIVER: 'EN ATTENTE DU DESTINATAIRE',", '''    patternLabel: 'MOTIF DE CONNEXION', createPattern: 'Dessine un motif de connexion',
    enterPattern: 'Reproduis le motif de l’expéditeur',
    patternHelp: 'Relie 6 à 9 points différents d’un geste, avec au moins deux changements de direction.',
    clearPattern: 'Réinitialiser', patternCount: '{0}/9 points sélectionnés',
    patternInvalid: 'Choisis 6 à 9 points différents avec au moins deux changements de direction.',
    wrongPattern: 'Motif incorrect ou expiré. Efface et réessaie.',
    patternValid: 'Reproduis ce motif sur l’autre appareil sous {0} secondes. Ne partage pas de capture.',
    status_WAITING_FOR_RECEIVER: 'EN ATTENTE DU DESTINATAIRE',''', rel)
src = one(src, "    patternInvalid: 'Choose 6–9 different dots with at least two turns.',",
    "    patternInvalid: 'Choose 6–9 different dots with at least two turns.', confirmPattern: 'OK',", rel)
src = one(src, "    patternInvalid: 'Choisis 6 à 9 points différents avec au moins deux changements de direction.',",
    "    patternInvalid: 'Choisis 6 à 9 points différents avec au moins deux changements de direction.', confirmPattern: 'OK',", rel)
planned[rel] = src

# Drop the old code-length config (pattern duration is still 60 seconds).
rel = 'backend/src/main/resources/application.yaml'
src = read(rel)
src = regex_one(src, r'^[ \t]*code-length: \${SENDIX_CODE_LENGTH:(?:2|12)}[ \t]*\n', '', rel, flags=re.M)
planned[rel] = src

# Render keeps the same deployment configuration except obsolete code length.
rel = 'render.yaml'
src = read(rel)
src = regex_one(src, r'^[ \t]*- key: SENDIX_CODE_LENGTH\n[ \t]*value: ["\']?12["\']?\n', '', rel, flags=re.M)
planned[rel] = src

# Trigger production builds to use the updated files. No .env/Render values are read.
for rel, text in planned.items():
    path = ROOT / rel
    path.write_text(text)
    print('Updated:', rel)
print('M17: pattern pairing installed. Run ./mvnw test + npm run build before committing.')
