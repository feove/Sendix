#!/usr/bin/env python3
"""Apply M22 on top of M21 without replacing unrelated work. Requires Git."""
from pathlib import Path
import subprocess

for name in ['frontend/src/QrPairing.tsx','frontend/src/QrPairing.css','frontend/src/qrText.ts',
             'frontend/src/ReceivedImage.tsx','scripts/tests/test_m22.py','scripts/tests/test_m22_scanner.cjs']:
    if not Path(name).is_file():
        raise SystemExit('Extract the entire ZIP in the Sendix M21 repository root first. Missing '+name)

# Explicit unified diff. Each literal is one line, including its line ending.
PATCH = (
    '--- a/backend/src/main/java/com/sendix/backend/controller/TransferController.java\n'
    '+++ b/backend/src/main/java/com/sendix/backend/controller/TransferController.java\n'
    '@@ -33,6 +33,22 @@\n'
    '             @RequestBody PatternRequest request) {\n'
    '         return ResponseEntity.status(HttpStatus.CREATED)\n'
    '                 .body(transferService.createTransfer(token, request.pattern()));\n'
    '+    }\n'
    '+\n'
    '+    public record QrRequest(String ticket) {}\n'
    '+\n'
    '+    @PostMapping("/qr")\n'
    '+    @ResponseStatus(HttpStatus.CREATED)\n'
    '+    public TransferService.QrOffer createQr(\n'
    '+            @CookieValue(name = "sendix_session", required = false) String token) {\n'
    '+        return transferService.createQr(token);\n'
    '+    }\n'
    '+\n'
    '+    @PostMapping("/qr/claim")\n'
    '+    public TransferService.TransferResponse claimQr(\n'
    '+            @CookieValue(name = "sendix_session", required = false) String token,\n'
    '+            @RequestBody QrRequest request) {\n'
    '+        return transferService.claimQr(token, request.ticket());\n'
    '     }\n'
    ' \n'
    '     @PostMapping("/pair")\n'
    '--- a/backend/src/main/java/com/sendix/backend/security/ApiRequestGuardFilter.java\n'
    '+++ b/backend/src/main/java/com/sendix/backend/security/ApiRequestGuardFilter.java\n'
    '@@ -93,10 +93,10 @@\n'
    '         if ("POST".equals(method) && path.matches("/api/transfers/[^/]+/verify-code")) {\n'
    '             return new Rule("hex-verify", 60, 12, 4);\n'
    '         }\n'
    '-        if ("POST".equals(method) && "/api/transfers/pair".equals(path)) {\n'
    '+        if ("POST".equals(method) && ("/api/transfers/pair".equals(path) || "/api/transfers/qr/claim".equals(path))) {\n'
    '             return new Rule("pair", 60, 20, 4);\n'
    '         }\n'
    '-        if ("POST".equals(method) && "/api/transfers".equals(path)) {\n'
    '+        if ("POST".equals(method) && ("/api/transfers".equals(path) || "/api/transfers/qr".equals(path))) {\n'
    '             return new Rule("create", 180, 60, 20);\n'
    '         }\n'
    '         if ("POST".equals(method) && path.matches("/api/transfers/[^/]+/(files|texts|codes)")) {\n'
    '--- a/backend/src/main/java/com/sendix/backend/service/TransferService.java\n'
    '+++ b/backend/src/main/java/com/sendix/backend/service/TransferService.java\n'
    '@@ -145,6 +145,44 @@\n'
    '         return sum;\n'
    '     }\n'
    ' \n'
    '+    public record QrOffer(TransferResponse transfer, String ticket) {}\n'
    '+\n'
    '+    // QR tickets use an independent input namespace from canonical dot sequences.\n'
    '+    // Only the creation response carries the random value, never status polling.\n'
    '+    private String qrDigest(String ticket) {\n'
    '+        return PairingPattern.fingerprint("sendix-qr-v1:" + ticket, patternKey);\n'
    '+    }\n'
    '+\n'
    '+    @Transactional\n'
    '+    public QrOffer createQr(String sessionToken) {\n'
    '+        UUID sender = requireSession(sessionToken);\n'
    '+        byte[] nonce = new byte[32];\n'
    '+        random.nextBytes(nonce);\n'
    '+        String ticket = java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(nonce);\n'
    '+        Transfer transfer = repository.saveAndFlush(\n'
    '+                new Transfer(sender, qrDigest(ticket), Instant.now().plus(CODE_DURATION)));\n'
    '+        return new QrOffer(toResponse(transfer, true), ticket);\n'
    '+    }\n'
    '+\n'
    '+    @Transactional\n'
    '+    public TransferResponse claimQr(String sessionToken, String ticket) {\n'
    '+        UUID receiver = requireSession(sessionToken);\n'
    '+        if (ticket == null || !ticket.matches("[A-Za-z0-9_-]{43}"))\n'
    '+            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid QR ticket");\n'
    '+        // Repository query holds a pessimistic write lock until commit.\n'
    '+        Transfer transfer = repository.findByPairingCodeAndStatusAndCodeExpiresAtAfter(\n'
    '+                qrDigest(ticket), TransferStatus.WAITING_FOR_RECEIVER, Instant.now())\n'
    '+                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "QR unavailable"));\n'
    '+        if (transfer.getStatus() != TransferStatus.WAITING_FOR_RECEIVER || transfer.isCodeExpired())\n'
    '+            throw new ResponseStatusException(HttpStatus.GONE, "QR expired");\n'
    '+        if (receiver.equals(transfer.getSenderSessionId()))\n'
    '+            throw new ResponseStatusException(HttpStatus.CONFLICT, "Cannot pair with your own session");\n'
    '+        requireNotExpired(transfer);\n'
    '+        transfer.pairWith(receiver);\n'
    '+        transfer.markVerificationCodeVerified();\n'
    '+        return toResponse(transfer, false);\n'
    '+    }\n'
    '+\n'
    '     @Transactional\n'
    '     public TransferResponse createTransfer(String sessionToken, String pattern) {\n'
    '         UUID sessionId = requireSession(sessionToken);\n'
    '--- a/frontend/src/App.tsx\n'
    '+++ b/frontend/src/App.tsx\n'
    '@@ -7,6 +7,9 @@\n'
    " } from './api';\n"
    " import { copyText } from './clipboard';\n"
    " import { translate, type Language } from './i18n';\n"
    "+import { createQr, claimQr } from './api';\n"
    "+import { qrText } from './qrText';\n"
    "+import { QrIcon, Scanner, Ticket } from './QrPairing';\n"
    " import PatternGrid from './PatternGrid';\n"
    " import CodeSnippetEditor, { CodePreview, snippetName } from './CodeSnippet';\n"
    " import { preflightImages } from './imagePreflight';\n"
    '@@ -27,6 +30,12 @@\n'
    ' const formatSize = (size: number) => size >= 1024 * 1024\n'
    '   ? `${(size / (1024 * 1024)).toFixed(2)} MiB`\n'
    '   : `${Math.max(1, Math.ceil(size / 1024))} KiB`;\n'
    '+\n'
    '+function LocalFile({ file, language }: {file: File; language: Language}) {\n'
    '+  return /\\.(png|jpe?g|webp)$/i.test(file.name)\n'
    '+    ? <ReceivedImage file={file} language={language} size={formatSize(file.size)}/>\n'
    '+    : <span className="fileName">{file.name} <small className="muted">· {formatSize(file.size)}</small></span>;\n'
    '+}\n'
    ' \n'
    ' function readPreference<T extends string>(key: string, valid: readonly T[], fallback: T): T {\n'
    '   try {\n'
    '@@ -78,6 +87,12 @@\n'
    "   const [language, setLanguage] = useState<Language>(() => readPreference<Language>('sendix-language', ['en', 'fr', 'zh-CN'], 'en'));\n"
    "   const [theme, setTheme] = useState<Theme>(() => readPreference<Theme>('sendix-theme', ['light', 'dark'], 'light'));\n"
    '   const t = (key: string, ...args: (number | string)[]) => translate(language, key, ...args);\n'
    '+  const q = qrText[language];\n'
    "+  const [method, setMethod] = useState<'choose' | 'pattern' | 'scan'>('choose');\n"
    "+  const [ticket, setTicket] = useState('');\n"
    "+  const [qrMessage, setQrMessage] = useState<'timeout' | 'rejected' | null>(null);\n"
    '+  const [deviceRetry, setDeviceRetry] = useState(false);\n'
    '+  const qrEpoch = useRef(0);\n'
    "   const [mode, setMode] = useState<Mode>('home');\n"
    "   const [sendStep, setSendStep] = useState<'prepare' | 'verify'>('prepare');\n"
    '   const [sendAnimation, setSendAnimation] = useState(false);\n'
    '@@ -152,7 +167,13 @@\n'
    '       fetching = true;\n'
    '       try {\n'
    '         const next = await getTransfer(id);\n'
    '-        if (active) setTransfer(next);\n'
    '+        if (active) {\n'
    '+          setTransfer(next);\n'
    "+          if (ticket && next.status === 'WAITING_FOR_CONFIRMATION') {\n"
    "+            setTicket('');\n"
    '+            setDeviceInfoOpen(true);\n'
    '+          }\n'
    '+        }\n'
    '         try {\n'
    '           const pair = await getDevices(id);\n'
    '           if (active) setDevices(pair);\n'
    '@@ -172,7 +193,7 @@\n'
    '     };\n'
    '     const timer = window.setInterval(() => { void refresh(); }, 1500);\n'
    '     return () => { active = false; window.clearInterval(timer); };\n'
    '-  }, [transfer?.id, transfer?.status]);\n'
    '+  }, [transfer?.id, transfer?.status, ticket]);\n'
    ' \n'
    '   useEffect(() => {\n'
    "     if (mode !== 'receive' || !transfer || transfer.status !== 'AVAILABLE' || loadedId === transfer.id) return;\n"
    '@@ -207,6 +228,11 @@\n'
    '   }\n'
    ' \n'
    '   function clearTransfer() {\n'
    '+    ++qrEpoch.current;\n'
    "+    setMethod('choose');\n"
    "+    setTicket('');\n"
    '+    setQrMessage(null);\n'
    '+    setDeviceRetry(false);\n'
    '     if (retryTimerRef.current !== null) {\n'
    '       window.clearTimeout(retryTimerRef.current);\n'
    '       retryTimerRef.current = null;\n'
    '@@ -258,6 +284,45 @@\n'
    "       setError('');\n"
    "       setSendStep('verify');\n"
    "       window.scrollTo({top: 0, behavior: 'smooth'});\n"
    '+    });\n'
    '+  }\n'
    '+\n'
    "+  function chooseMethod(message: 'timeout' | 'rejected' | null = null) {\n"
    '+    clearTransfer();\n'
    '+    setQrMessage(message);\n'
    '+  }\n'
    '+\n'
    '+  async function shareQrDevice(id: string, epoch: number) {\n'
    '+    try {\n'
    "+      const pair = await publishDevice(id, detectDevice(''));\n"
    '+      if (epoch === qrEpoch.current) {\n'
    '+        setDeviceRetry(false);\n'
    '+        setDevices(pair);\n'
    '+      }\n'
    '+    } catch {\n'
    '+      if (epoch === qrEpoch.current) setDeviceRetry(true);\n'
    '+    }\n'
    '+  }\n'
    '+\n'
    '+  function startQr(scanned?: string) {\n'
    "+    if (busy || !ready || (!scanned && (sendStep !== 'verify' || !isSender || !canSend))) return;\n"
    '+    const epoch = ++qrEpoch.current;\n'
    '+    setQrMessage(null);\n'
    "+    setMethod('choose');\n"
    '+    void run(async () => {\n'
    '+      try {\n'
    "+        const offer = scanned ? { transfer: await claimQr(scanned), ticket: '' } : await createQr();\n"
    '+        if (epoch !== qrEpoch.current) return;\n'
    '+        setTicket(offer.ticket);\n'
    '+        setTransfer(offer.transfer);\n'
    '+        setClock(Date.now());\n'
    '+        setDeviceInfoOpen(Boolean(scanned));\n'
    '+        setDevices(emptyPair);\n'
    "+        window.scrollTo({ top: 0, behavior: 'smooth' });\n"
    '+        await shareQrDevice(offer.transfer.id, epoch);\n'
    '+      } catch {\n'
    "+        if (epoch === qrEpoch.current) setQrMessage('rejected');\n"
    '+      }\n'
    '     });\n'
    '   }\n'
    ' \n'
    '@@ -503,7 +568,7 @@\n'
    '         multiple onChange={addFiles} disabled={busy}/>\n'
    '       <small className="muted">{t(\'addPhotosHelp\')}</small>\n'
    '       {files.map((file, index) => <div className="fileRow" key={`${file.name}-${index}`}>\n'
    '-        <span className="fileName">{file.name} <small className="muted">· {formatSize(file.size)}</small></span>\n'
    '+        <LocalFile file={file} language={language}/>\n'
    '         <button className="removeMinus" disabled={busy} aria-label={`${t(\'remove\')} ${file.name}`} title={t(\'remove\')}\n'
    '           onClick={() => setFiles(previous => previous.filter((_, i) => i !== index))}><span className="removeMinusGlyph" aria-hidden="true"/></button>\n'
    '       </div>)}\n'
    '@@ -570,7 +635,7 @@\n'
    '         </div>\n'
    '         <p className="homeIntro">{t(\'homeIntro\')}</p>\n'
    '       </section> : <section className="panel">\n'
    '-        <button className="back" onClick={goHome}><span className="backArrow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m14 6-6 6 6 6"/></svg></span>{t(\'back\')}</button>\n'
    '+        <button className="back" onClick={() => !isSender && !transfer && method !== \'choose\' ? chooseMethod() : goHome()}><span className="backArrow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m14 6-6 6 6 6"/></svg></span>{t(\'back\')}</button>\n'
    '         <div className="panelHeading">\n'
    '           <h1 className="panelTitle">{t(isSender ? (sendStep === \'prepare\' ? \'prepareTitle\' : \'verifyTitle\') : \'receiveTitle\')}</h1>\n'
    '           {transfer && <button type="button" className={`panelInfoButton ${deviceInfoOpen ? \'panelInfoButtonOpen\' : \'\'}`}\n'
    '@@ -594,7 +659,39 @@\n'
    "           <div><strong>{t('pairingImportant')}</strong><span>{t('reviewDevicesWarning')}</span></div>\n"
    '         </aside>}\n'
    ' \n'
    "-        {isSender && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&\n"
    '+        {qrMessage && <p role="status" className="muted">{q[qrMessage]}</p>}\n'
    '+        {deviceRetry && transfer && <div className="surface qrMethods" role="alert">\n'
    '+          {q.device}\n'
    '+          <button className="outlineButton" disabled={busy}\n'
    '+            onClick={() => void run(() => shareQrDevice(transfer.id, qrEpoch.current))}>{q.again}</button>\n'
    '+        </div>}\n'
    '+        {!isSender && !transfer && method === \'choose\' && <div className="surface qrMethods">\n'
    '+          {busy ? <p role="status">{q.connecting}</p> : <>\n'
    '+            <button className="outlineButton" disabled={!ready} onClick={() => { setQrMessage(null); setMethod(\'pattern\'); }}>{q.pattern}</button>\n'
    '+            <button className="primary qrButton" disabled={!ready} onClick={() => { setQrMessage(null); setMethod(\'scan\'); }}><QrIcon/>{q.scan}</button>\n'
    '+          </>}\n'
    '+        </div>}\n'
    "+        {!isSender && !transfer && method === 'scan' && <Scanner language={language}\n"
    "+          onTicket={startQr} onTimeout={() => chooseMethod('timeout')} onCancel={() => chooseMethod()}\n"
    "+          watch={s => <PatternWatch seconds={s} label={t('secondsLeft', s)}/>}/>}\n"
    '+        {isSender && !transfer && sendStep === \'verify\' && <div className="qrOption">\n'
    '+          <button type="button" className="primary qrButton" disabled={busy || !ready || !canSend} onClick={() => startQr()}>\n'
    '+            <QrIcon/>{q.show}\n'
    '+          </button>\n'
    '+        </div>}\n'
    "+        {isSender && ticket && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&\n"
    '+          <section className="surface qrPanel">\n'
    '+            {!codeExpired ? <>\n'
    '+              <Ticket ticket={ticket} language={language}/>\n'
    "+              <PatternWatch seconds={remaining} label={t('secondsLeft', remaining)}/>\n"
    '+            </> : <>\n'
    '+              <p role="status">{q.expired}</p>\n'
    '+              <button className="primary qrButton" disabled={busy} onClick={() => { clearTransfer(); startQr(); }}><QrIcon/>{q.retry}</button>\n'
    '+              <button className="outlineButton" disabled={busy} onClick={clearTransfer}>{q.pattern}</button>\n'
    '+            </>}\n'
    '+          </section>}\n'
    '+\n'
    "+        {isSender && !ticket && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&\n"
    '           <section className="surface codeBox patternPanel patternSenderPreview">\n'
    '             <p className="eyebrow">{t(\'patternLabel\')}</p>\n'
    '             {!codeExpired ? <div className="patternPreviewRow">\n'
    '@@ -633,7 +730,7 @@\n'
    '             <button type="submit" className="primary" disabled={busy || remaining === 0 || hexInput.length !== 2}>{t(\'verifyShortCode\')}</button>\n'
    '             {remaining === 0 && <p className="patternError">{t(\'pairingExpired\')}</p>}\n'
    '           </form>}\n'
    '-        {!transfer && !isSender && <form className="surface patternPanel"\n'
    '+        {!transfer && !isSender && method === \'pattern\' && <form className="surface patternPanel"\n'
    '           onSubmit={event => { event.preventDefault(); pair(); }}>\n'
    '           <label className="fieldLabel">{t(\'enterPattern\')}</label>\n'
    '           <p className="patternHelp">{t(\'patternHelp\')}</p>\n'
    '@@ -684,7 +781,7 @@\n'
    '         <span className="muted">{t(\'draftSummary\')}: {files.length} {t(\'files\')} · {nonemptyTexts.length} {t(\'texts\')} · {nonemptyCodes.length} {t(\'codes\')}</span>\n'
    '       </div>}\n'
    '       {!transfer && isSender && ownDevice()}\n'
    '-        {!transfer && !isSender && ownDevice()}\n'
    "+        {!transfer && !isSender && method !== 'scan' && ownDevice()}\n"
    ' \n'
    '         {mode === \'receive\' && transfer?.status === \'AVAILABLE\' && <section className="surface inbox">\n'
    "           <h3>{t('received')}</h3>\n"
    '@@ -778,9 +875,7 @@\n'
    '             {files.length > 0 && <div className="sentFilesSummary">\n'
    '               <p className="eyebrow">{t(\'filesSent\')}</p>\n'
    '               <ul>{files.map((file, index) => <li key={`${file.name}-${index}`}>\n'
    '-                <span className="sentFileIcon" aria-hidden="true">▣</span>\n'
    '-                <span className="sentFileName">{file.name}</span>\n'
    '-                <small>{formatSize(file.size)}</small>\n'
    '+                <LocalFile file={file} language={language}/>\n'
    '               </li>)}</ul>\n'
    '             </div>}\n'
    '           </>}\n'
    '--- a/frontend/src/ReceivedImage.css\n'
    '+++ b/frontend/src/ReceivedImage.css\n'
    '@@ -5,11 +5,14 @@\n'
    '   background: transparent; border: 0; padding: 3px 0; text-align: left;\n'
    '   border-radius: 5px; color: var(--text); font-weight: 600; overflow-wrap: anywhere;\n'
    ' }\n'
    '+.imageTrigger svg { pointer-events: all; }\n'
    '+.imageTrigger svg * { pointer-events: none; }\n'
    ' .imageTrigger svg { flex: none; color: var(--accent); }\n'
    ' .imageTrigger:is(:hover, :focus-visible, [aria-expanded="true"]) span {\n'
    '   color: var(--accent); text-decoration: underline; text-underline-offset: 3px;\n'
    ' }\n'
    ' .imagePopover {\n'
    '+  opacity: 1; transition: opacity 120ms ease;\n'
    '   position: fixed; z-index: 30; pointer-events: none; display: grid; place-items: center;\n'
    '   grid-template: minmax(0, 1fr) / minmax(0, 1fr);\n'
    '   padding: 6px; border: 1px solid var(--border); border-radius: 15px;\n'
    '@@ -17,3 +20,12 @@\n'
    '   color: var(--muted); font-size: 13px;\n'
    ' }\n'
    ' .imagePopover img { width: 100%; height: 100%; object-fit: contain; background: var(--surface-alt); border-radius: 10px; }\n'
    '+\n'
    '+.imagePopover img { animation: previewIn 145ms ease-out both; }\n'
    '+@starting-style { .imagePopover { opacity: 0; } }\n'
    '+.imagePopover.fadingOut { opacity: 0; }\n'
    '+@keyframes previewIn { from { opacity: 0; } to { opacity: 1; } }\n'
    '+\n'
    '+@media (prefers-reduced-motion: reduce) {\n'
    '+  .imagePopover, .imagePopover img, .imagePopover.fadingOut { animation: none; transition: none; }\n'
    '+}\n'
    '--- a/frontend/src/ReceivedImage.tsx\n'
    '+++ b/frontend/src/ReceivedImage.tsx\n'
    '@@ -10,23 +10,44 @@\n'
    ' };\n'
    ' \n'
    ' type Props = {\n'
    '-  transferId: string;\n'
    '-  file: Attachment;\n'
    '+  transferId?: string;\n'
    '+  file: Attachment | File;\n'
    '   language: Language;\n'
    '   size: string;\n'
    ' };\n'
    ' \n'
    ' export default function ReceivedImage({ transferId, file, language, size }: Props) {\n'
    '+  const local = file instanceof File;\n'
    '+  const filename = local ? file.name : file.filename;\n'
    '   const [label, loading, failed] = labels[language];\n'
    '   const trigger = useRef<HTMLButtonElement>(null);\n'
    '   const cached = useRef<Blob | null>(null);\n'
    '+  const [request, setRequest] = useState(0);\n'
    '   const [position, setPosition] = useState<CSSProperties | null>(null);\n'
    "   const [src, setSrc] = useState('');\n"
    '   const [error, setError] = useState(false);\n'
    '+  const hiding = useRef(false);\n'
    '+  const [closing, setClosing] = useState(false);\n'
    '+  useEffect(() => {\n'
    '+    if (!closing) return;\n'
    '+    const timer = window.setTimeout(() => {\n'
    '+      setPosition(null);\n'
    '+      setClosing(false);\n'
    "+    }, window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : 125);\n"
    '+    return () => window.clearTimeout(timer);\n'
    '+  }, [closing]);\n'
    '   const open = position !== null;\n'
    ' \n'
    '+  function hide() {\n'
    '+    hiding.current = true;\n'
    '+    setClosing(true);\n'
    '+  }\n'
    '+\n'
    '   function show() {\n'
    '-    if (open || !trigger.current) return;\n'
    '+    hiding.current = false;\n'
    '+    setClosing(false);\n'
    '+    if (!trigger.current || (open && (!closing || src))) return;\n'
    '+    setRequest(n => n + 1);\n'
    '     const rect = trigger.current.getBoundingClientRect();\n'
    '     const width = Math.min(304, window.innerWidth - 24);\n'
    '     const above = rect.top > window.innerHeight - rect.bottom;\n'
    '@@ -45,7 +66,7 @@\n'
    '     const controller = new AbortController();\n'
    '     const { signal } = controller;\n'
    "     let url = '';\n"
    '-    const close = () => setPosition(null);\n'
    '+    const close = hide;\n'
    "     window.addEventListener('resize', close, { signal });\n"
    "     window.addEventListener('scroll', close, { capture: true, signal });\n"
    "     document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); }, { signal });\n"
    '@@ -55,8 +76,10 @@\n'
    ' \n'
    '     // Avoid fetching full attachments when the pointer just crosses the list.\n'
    '     const timer = window.setTimeout(async () => {\n'
    '+      if (hiding.current) return;\n'
    '       try {\n'
    '-        const blob = cached.current ?? await fetchPreview(transferId, file, signal);\n'
    "+        if (!local && !transferId) throw new Error('Missing transfer');\n"
    '+        const blob = local ? file : cached.current ?? await fetchPreview(transferId!, file, signal);\n'
    '         if (signal.aborted) return;\n'
    '         cached.current = blob;\n'
    '         url = URL.createObjectURL(blob);\n'
    '@@ -64,34 +87,34 @@\n'
    '       } catch {\n'
    '         if (!signal.aborted) setError(true);\n'
    '       }\n'
    '-    }, cached.current ? 0 : 180);\n'
    '+    }, local || cached.current ? 0 : 145);\n'
    '     return () => {\n'
    '       window.clearTimeout(timer);\n'
    '       controller.abort();\n'
    '       if (url) URL.revokeObjectURL(url);\n'
    '     };\n'
    '-  }, [open, transferId, file]);\n'
    '+  }, [open, transferId, file, local, request]);\n'
    ' \n'
    '   return <span className="fileName receivedImage">\n'
    '     <button type="button" ref={trigger} className="imageTrigger"\n'
    "-      aria-label={label + ' · ' + file.filename} aria-expanded={open}\n"
    "+      aria-label={label + ' · ' + filename} aria-expanded={open}\n"
    "       onPointerEnter={e => { if (e.pointerType === 'mouse') show(); }}\n"
    "-      onPointerLeave={e => { if (e.pointerType === 'mouse') setPosition(null); }}\n"
    "+      onPointerLeave={e => { if (e.pointerType === 'mouse') hide(); }}\n"
    "       onFocus={e => { if (e.currentTarget.matches(':focus-visible')) show(); }}\n"
    '-      onBlur={() => setPosition(null)}\n'
    '-      onClick={() => open ? setPosition(null) : show()}>\n'
    '+      onBlur={hide}\n'
    '+      onClick={() => open && !closing ? hide() : show()}>\n'
    '       <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"\n'
    '         strokeWidth="1.7" strokeLinejoin="round" aria-hidden="true">\n'
    '         <rect x="3" y="3" width="18" height="18" rx="4"/>\n'
    '         <circle cx="9" cy="9" r="1.6"/>\n'
    '         <path d="m3 17 5-4 3 2 5-6 5 6"/>\n'
    '       </svg>\n'
    '-      <span>{file.filename}</span>\n'
    '+      <span>{filename}</span>\n'
    '     </button>\n'
    '     <small className="muted">{size}</small>\n'
    '-    {position && <span className="imagePopover" role="status" style={position}>\n'
    '+    {position && <span className={closing ? "imagePopover fadingOut" : "imagePopover"} role="status" style={position}>\n'
    '       {error ? failed : !src ? loading :\n'
    '-        <img src={src} alt={file.filename} onError={() => { cached.current = null; setError(true); }}/>}\n'
    '+        <img src={src} alt={filename} onError={() => { cached.current = null; setError(true); }}/>}\n'
    '     </span>}\n'
    '   </span>;\n'
    ' }\n'
    '--- a/frontend/src/api.ts\n'
    '+++ b/frontend/src/api.ts\n'
    '@@ -47,6 +47,11 @@\n'
    '   }\n'
    '   return sessionInitialization;\n'
    ' }\n'
    "+export const createQr = () => api<{ transfer: Transfer; ticket: string }>('/transfers/qr', { method: 'POST' });\n"
    "+export const claimQr = (ticket: string) => api<Transfer>('/transfers/qr/claim', {\n"
    "+  method: 'POST', headers: { 'Content-Type': 'application/json' },\n"
    '+  body: JSON.stringify({ ticket }), signal: AbortSignal.timeout(10000),\n'
    '+});\n'
    " export const createTransfer = (pattern: string) => api<Transfer>('/transfers', {\n"
    "   method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pattern }),\n"
    ' });\n'
    '--- a/frontend/vite.config.ts\n'
    '+++ b/frontend/vite.config.ts\n'
    '@@ -1,9 +1,19 @@\n'
    "+import { readFileSync } from 'node:fs';\n"
    " import { defineConfig } from 'vite';\n"
    " import react from '@vitejs/plugin-react';\n"
    '+\n'
    '+// Optional trusted LAN certificate for testing phone camera access.\n'
    '+const { SENDIX_TLS_CERT, SENDIX_TLS_KEY } = process.env;\n'
    '+if (Boolean(SENDIX_TLS_CERT) !== Boolean(SENDIX_TLS_KEY)) {\n'
    "+  throw new Error('Set both SENDIX_TLS_CERT and SENDIX_TLS_KEY, or neither.');\n"
    '+}\n'
    ' \n'
    ' export default defineConfig({\n'
    '   plugins: [react()],\n'
    '   server: {\n'
    '+    https: SENDIX_TLS_CERT && SENDIX_TLS_KEY\n'
    '+      ? { cert: readFileSync(SENDIX_TLS_CERT), key: readFileSync(SENDIX_TLS_KEY) }\n'
    '+      : undefined,\n'
    '     port: 5173,\n'
    '     strictPort: true,\n'
    '     proxy: {\n'
    '--- a/scripts/tests/test_m21_preview.py\n'
    '+++ b/scripts/tests/test_m21_preview.py\n'
    '@@ -15,7 +15,7 @@\n'
    "     app, api, ui, css = [(src / name).read_text(encoding='utf-8') for name in\n"
    "                          ('App.tsx','api.ts','ReceivedImage.tsx','ReceivedImage.css')]\n"
    '     inbox = app.split(\'className="surface inbox">\')[-1].split(\'</section>\')[0]\n'
    "-    check(app.count('<ReceivedImage ') == 1 and '<ReceivedImage ' in inbox, 'receiver-only preview')\n"
    "+    check(app.count('<LocalFile ') == 2 and '<ReceivedImage ' in inbox, 'shared sender and receiver previews')\n"
    "     check('download(attachment)' in inbox and 'downloadAll()' in inbox, 'individual and ZIP actions')\n"
    '     check("[\'image/jpeg\', \'image/png\', \'image/webp\'].includes(file.mediaType)" in api, \'supported images\')\n'
    "     check('await checked(`/transfers/${id}/files/${file.id}`, { signal })' in api, 'same-session file request')\n"
    '@@ -97,6 +97,7 @@\n'
    "             page.route('**/api/**',mock)\n"
    '             page.goto(url)\n'
    "             page.locator('button.choice').last.click()\n"
    "+            page.get_by_role('button', name='Use pattern', exact=True).click()\n"
    "             for dot in ['A1','A2','A3','B2','C1','C2']:\n"
    '                 page.locator(\'[aria-label="Dot \'+dot+\'"]\').press(\'Enter\')\n'
    "             page.locator('.patternPanel button[type=submit]').click()\n"
    '@@ -123,7 +124,10 @@\n'
    "                 check(hits==[0,1], 'touch toggle and outside dismissal')\n"
    '             else:\n'
    '                 for i in range(3):\n'
    "-                    triggers.nth(i).locator('svg' if i==0 else 'span').hover()\n"
    "+                    target = triggers.nth(i).locator('svg' if i==0 else 'span')\n"
    '+                    target.scroll_into_view_if_needed()\n'
    '+                    bounds = target.bounding_box()\n'
    "+                    page.mouse.move(bounds['x']+bounds['width']/2, bounds['y']+bounds['height']/2)\n"
    '                     visible(samples[i][0])\n'
    '                     page.mouse.move(2,2)\n'
    "                     pop.wait_for(state='hidden')\n"
).encode("utf-8")

def apply(*args):
    return subprocess.run(['git','apply','--whitespace=nowarn',*args,'-'],input=PATCH,capture_output=True)

if apply('--reverse','--check').returncode == 0:
    print('M22 already installed. No source changes made.')
else:
    checked = apply('--check')
    if checked.returncode:
        raise SystemExit('M21 source differs. Existing source files were left unchanged.\n'+checked.stderr.decode())
    result = apply()
    if result.returncode:
        raise SystemExit(result.stderr.decode())
    print('M22 installed. Install the two frontend dependencies and restart Spring Boot.')
