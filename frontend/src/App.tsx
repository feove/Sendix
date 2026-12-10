import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import {
  ApiError, completePackage, confirmTransfer, createTransfer, detectDevice, downloadAllFiles, downloadFile,
  ensureSession, getDevices, getFiles, getTexts, getCodes, getTransfer, pairTransfer, verifyShortCode,
  publishDevice, uploadFile, uploadTexts, uploadCodes, validateSelectedFiles,
  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer, type CodeItem,
} from './api';
import { copyText } from './clipboard';
import { translate, type Language } from './i18n';
import { createQr, claimQr } from './api';
import { qrText } from './qrText';
import { QrIcon, Scanner, Ticket } from './QrPairing';
import PatternGrid from './PatternGrid';
import CodeSnippetEditor, { CodePreview } from './CodeSnippet';
import { preflightImages } from './imagePreflight';
import { encodePattern, isValidPattern } from './pattern';
import ReceivedImage from './ReceivedImage';
import { isPreviewImage } from './api';
import { snippetName, newDraft, resolveTitle, toSubmission, type Draft } from './snippetTitles';
import { previousScan, rememberScan } from './scanResume';
import './App.css';

type Mode = 'home' | 'send' | 'receive';
type Theme = 'light' | 'dark';
const MAX_FILE = 10 * 1024 * 1024;
const MAX_PACKAGE = 20 * 1024 * 1024;
const MAX_FILES = 10;
const MAX_TEXTS = 10;
const MAX_CODES = 10;
const ALLOWED_EXTENSIONS = /\.(pdf|png|jpe?g|webp|txt)$/i;
const emptyPair: DevicePair = { sender: null, receiver: null };
const formatSize = (size: number) => size >= 1024 * 1024
  ? `${(size / (1024 * 1024)).toFixed(2)} MiB`
  : `${Math.max(1, Math.ceil(size / 1024))} KiB`;

function LocalFile({ file, language }: {file: File; language: Language}) {
  return /\.(png|jpe?g|webp)$/i.test(file.name)
    ? <ReceivedImage file={file} language={language} size={formatSize(file.size)}/>
    : <span className="fileName">{file.name} <small className="muted">· {formatSize(file.size)}</small></span>;
}

function readPreference<T extends string>(key: string, valid: readonly T[], fallback: T): T {
  try {
    const value = localStorage.getItem(key);
    return valid.find(option => option === value) ?? fallback;
  } catch { return fallback; }
}

function WaitingDots() {
  return <span className="waitingDots" aria-hidden="true">
    <i/><i/><i/>
  </span>;
}

/** Visual 60-second countdown; the transfer expiry remains enforced by Spring Boot. */
function PatternWatch({ seconds, label }: { seconds: number; label: string }) {
  const circumference = 2 * Math.PI * 36;
  const bounded = Math.min(60, Math.max(0, seconds));
  return <div className="patternWatch" role="timer" aria-label={label}>
    <svg className="patternWatchSvg" viewBox="0 0 100 100" aria-hidden="true">
      <circle className="patternWatchTrack" cx="50" cy="50" r="36"/>
      <circle className="patternWatchFill" cx="50" cy="50" r="36"
        strokeDasharray={circumference} strokeDashoffset={circumference * (1 - bounded / 60)}
        transform="rotate(-90 50 50)"/>
    </svg>
    <div className="patternWatchFace"><strong>{bounded}</strong><span>s</span></div>
  </div>;
}

function DeviceCard({ title, info, language }: { title: string; info: DeviceInfo | null; language: Language }) {
  const t = (key: string, ...args: (number | string)[]) => translate(language, key, ...args);
  return <div className="deviceCard">
    <strong>{title}</strong>
    {info ? <>
      <span>{info.deviceType} · {info.operatingSystem}</span>
      <span>{info.browser} · {info.timezone}</span>
      <span>{info.locationLabel ? t('sharedLocation', info.locationLabel) : t('notShared')}</span>
    </> : <span className="muted">{t('unknownDevice')}</span>}
  </div>;
}

/* m17-pattern-ui-polish-v3 */
/* m18-pairing-review-20261208 */
/* m18-final-polish-20261208 */
/* sendix-m19-pattern-hex-code-snippets */
/* sendix-m20-prepare-verify */
const AUTO_CONFIRM_SECONDS = 8;
export default function App() {
  const [language, setLanguage] = useState<Language>(() => readPreference<Language>('sendix-language', ['en', 'fr', 'zh-CN'], 'en'));
  const [theme, setTheme] = useState<Theme>(() => readPreference<Theme>('sendix-theme', ['light', 'dark'], 'light'));
  const t = (key: string, ...args: (number | string)[]) => translate(language, key, ...args);
  const q = qrText[language];
  const [resume] = useState(previousScan);
  const [method, setMethod] = useState<'choose' | 'pattern' | 'scan'>(resume === 'active' ? 'scan' : 'choose');
  const [ticket, setTicket] = useState('');
  const [qrMessage, setQrMessage] = useState<'timeout' | 'rejected' | null>(resume === 'expired' ? 'timeout' : null);
  const [deviceRetry, setDeviceRetry] = useState(false);
  const qrEpoch = useRef(0);
  const [mode, setMode] = useState<Mode>(resume ? 'receive' : 'home');
  const [sendStep, setSendStep] = useState<'prepare' | 'verify'>('prepare');
  const [sendAnimation, setSendAnimation] = useState(false);
  const [ready, setReady] = useState(false);
  const [transfer, setTransfer] = useState<Transfer | null>(null);
  const [devices, setDevices] = useState<DevicePair>(emptyPair);
  const [senderPattern, setSenderPattern] = useState<number[]>([]);
  const [receiverPattern, setReceiverPattern] = useState<number[]>([]);
  const [deviceInfoOpen, setDeviceInfoOpen] = useState(false);
  const [wrongPatternFlash, setWrongPatternFlash] = useState(false);
  const [correctPatternFlash, setCorrectPatternFlash] = useState(false);
  const [autoConfirmPaused, setAutoConfirmPaused] = useState(false);
  const [autoConfirmRemaining, setAutoConfirmRemaining] = useState(AUTO_CONFIRM_SECONDS);
  const retryTimerRef = useRef<number | null>(null)
  const [texts, setTexts] = useState<string[]>([]);
  const [codes, setCodes] = useState<Draft[]>([]);
  const scriptNumber = useRef(0);
  useEffect(() => {
    const next = Math.min(...codes.filter(item => item.due).map(item => item.due));
    if (!Number.isFinite(next)) return;
    const timer = window.setTimeout(() => {
      const now = Date.now();
      setCodes(items => items.map(item => resolveTitle(item, now)));
    }, Math.max(0, next - Date.now()));
    return () => window.clearTimeout(timer);
  }, [codes]);

  useEffect(() => {
    if (method !== 'scan') rememberScan(null);
  }, [method]);
  const [hexInput, setHexInput] = useState('');
  const [hexError, setHexError] = useState('');
  const [files, setFiles] = useState<File[]>([]);
  const [fileInputKey, setFileInputKey] = useState(0);
  const [receivedTexts, setReceivedTexts] = useState<TextItem[]>([]);
  const [receivedCodes, setReceivedCodes] = useState<CodeItem[]>([]);
  const [receivedFiles, setReceivedFiles] = useState<Attachment[]>([]);
  const [loadedId, setLoadedId] = useState('');
  const [busy, setBusy] = useState(false);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
  const [downloadingAll, setDownloadingAll] = useState(false);
  const [progress, setProgress] = useState('');
  const [error, setError] = useState('');
  const [feedback, setFeedback] = useState<{ id: string; message: string } | null>(null);
  const [clock, setClock] = useState(() => Date.now());

  useEffect(() => {
    let active = true;
    ensureSession()
      .then(() => { if (active) setReady(true); })
      .catch(e => { if (active) setError(e instanceof Error ? e.message : 'Backend unavailable'); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    try { localStorage.setItem('sendix-language', language); } catch { /* Storage is optional */ }
    document.documentElement.lang = language;
    document.title = t('title');
  }, [language]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    try { localStorage.setItem('sendix-theme', theme); } catch { /* Storage is optional */ }
  }, [theme]);

  useEffect(() => {
    if (!feedback) return;
    const timeout = window.setTimeout(() => setFeedback(null), 2300);
    return () => clearTimeout(timeout);
  }, [feedback]);

  const countingDown = transfer?.status === 'WAITING_FOR_RECEIVER'
    || (transfer?.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired);
  useEffect(() => {
    if (!countingDown) return;
    const timer = window.setInterval(() => setClock(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [countingDown, transfer?.id]);

  // Poll only while pairing/confirming/uploading. No more endless polling after AVAILABLE.
  useEffect(() => {
    if (!transfer?.id || !['WAITING_FOR_RECEIVER', 'WAITING_FOR_CONFIRMATION', 'TRANSFERRING'].includes(transfer.status)) return;
    let active = true;
    let fetching = false;
    const id = transfer.id;
    const refresh = async () => {
      if (fetching) return;
      fetching = true;
      try {
        const next = await getTransfer(id);
        if (active) {
          setTransfer(next);
          if (ticket && next.status === 'WAITING_FOR_CONFIRMATION') {
            setTicket('');
            setDeviceInfoOpen(true);
          }
        }
        try {
          const pair = await getDevices(id);
          if (active) setDevices(pair);
        } catch (e) {
          // Device information is optional; a failure should not break the transfer status.
          if (active && !(e instanceof ApiError && (e.status === 404 || e.status === 410))) {
            console.warn('Could not refresh device information', e);
          }
        }
      } catch (e) {
        if (!active) return;
        if (e instanceof ApiError && (e.status === 404 || e.status === 410)) {
          setTransfer(current => current?.id === id ? { ...current, status: 'EXPIRED' } : current);
          setError('');
        } else { setError(e instanceof Error ? e.message : 'Cannot refresh transfer'); }
      } finally { fetching = false; }
    };
    const timer = window.setInterval(() => { void refresh(); }, 1500);
    return () => { active = false; window.clearInterval(timer); };
  }, [transfer?.id, transfer?.status, ticket]);

  useEffect(() => {
    if (mode !== 'receive' || !transfer || transfer.status !== 'AVAILABLE' || loadedId === transfer.id) return;
    let active = true;
    const id = transfer.id;
    Promise.all([getTexts(id), getFiles(id), getCodes(id)])
      .then(([textPackage, attachments, codePackage]) => {
        if (active) {
          setReceivedTexts(textPackage.items);
          setReceivedFiles(attachments);
          setReceivedCodes(codePackage.items);
          setLoadedId(id);
          setError('');
        }
      })
      .catch(e => {
        if (!active) return;
        if (e instanceof ApiError && (e.status === 404 || e.status === 410)) {
          setTransfer(current => current?.id === id ? { ...current, status: 'EXPIRED' } : current);
          setError('');
        } else { setError(e instanceof Error ? e.message : 'Unable to load package'); }
      });
    return () => { active = false; };
  }, [mode, transfer, loadedId]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    try { await action(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Unexpected error'); }
    finally { setBusy(false); }
  }

  function clearTransfer() {
    ++qrEpoch.current;
    setMethod('choose');
    setTicket('');
    setQrMessage(null);
    setDeviceRetry(false);
    if (retryTimerRef.current !== null) {
      window.clearTimeout(retryTimerRef.current);
      retryTimerRef.current = null;
    }
    setWrongPatternFlash(false);
    setCorrectPatternFlash(false);
    setAutoConfirmPaused(false);
    setAutoConfirmRemaining(AUTO_CONFIRM_SECONDS);
    setDeviceInfoOpen(false);
    setTransfer(null);
    setDevices(emptyPair);
    setReceivedTexts([]);
    setReceivedCodes([]);
    setReceivedFiles([]);
    setHexInput('');
    setHexError('');
    setLoadedId('');
    setProgress('');
    setError('');
    setFeedback(null);
    setSenderPattern([]);
    setReceiverPattern([]);
  }

  // Clear delayed retry actions when the page unmounts.
  useEffect(() => () => {
    if (retryTimerRef.current !== null) window.clearTimeout(retryTimerRef.current);
  }, []);

  function goHome() { clearTransfer(); setSendStep('prepare'); setMode('home'); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  function newPackage() {
    clearTransfer();
    setSendStep('prepare');
    setTexts([]);
    setCodes([]);
    scriptNumber.current = 0;
    setFiles([]);
    setFileInputKey(value => value + 1);
    setMode('send');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  function receiveAnother() { clearTransfer(); setMode('receive'); window.scrollTo({ top: 0, behavior: 'smooth' }); }

  function continueToVerification() {
    if (busy || !canSend) return;
    void run(async () => {
      // Local checks only; server still validates every file on upload.
      await validateSelectedFiles(files);
      await preflightImages(files);
      setError('');
      setSendStep('verify');
      window.scrollTo({top: 0, behavior: 'smooth'});
    });
  }

  function chooseMethod(message: 'timeout' | 'rejected' | null = null) {
    clearTransfer();
    setQrMessage(message);
  }

  async function shareQrDevice(id: string, epoch: number) {
    try {
      const pair = await publishDevice(id, detectDevice(''));
      if (epoch === qrEpoch.current) {
        setDeviceRetry(false);
        setDevices(pair);
      }
    } catch {
      if (epoch === qrEpoch.current) setDeviceRetry(true);
    }
  }

  function startQr(scanned?: string) {
    if (busy || !ready || (!scanned && (sendStep !== 'verify' || !isSender || !canSend))) return;
    const epoch = ++qrEpoch.current;
    setQrMessage(null);
    setMethod('choose');
    void run(async () => {
      try {
        const offer = scanned ? { transfer: await claimQr(scanned), ticket: '' } : await createQr();
        if (epoch !== qrEpoch.current) return;
        setTicket(offer.ticket);
        setTransfer(offer.transfer);
        setClock(Date.now());
        setDeviceInfoOpen(Boolean(scanned));
        setDevices(emptyPair);
        window.scrollTo({ top: 0, behavior: 'smooth' });
        await shareQrDevice(offer.transfer.id, epoch);
      } catch {
        if (epoch === qrEpoch.current) setQrMessage('rejected');
      }
    });
  }

  function startTransfer() {
    // Never retry an expired transfer. Reset it first; the local package draft stays intact.
    if (sendStep !== 'verify' || codeExpired) return;
    if (!isValidPattern(senderPattern)) { setError(t('patternInvalid')); return; }
    void run(async () => {
      const created = await createTransfer(encodePattern(senderPattern));
      // Reuse the local draft. Old unclaimed transfers expire and are cleaned up by the backend.
      setTransfer(created);
      window.scrollTo({ top: 0, behavior: 'smooth' });
      setDevices(emptyPair);
      setLoadedId('');
      setReceivedTexts([]);
      setReceivedFiles([]);
      setProgress('');
      setClock(Date.now());
      setDevices(await publishDevice(created.id, detectDevice('')));
    });
  }

  function pair() {
    if (busy || wrongPatternFlash) return;
    if (!isValidPattern(receiverPattern)) { setError(t('patternInvalid')); return; }
    void run(async () => {
      let result;
      try {
        result = await pairTransfer(encodePattern(receiverPattern));
      } catch (e) {
        if (e instanceof ApiError && [400, 404, 410].includes(e.status)) {
          // Keep the incorrect trace visible briefly, then clear it for the next attempt.
          // Do not hide the message in the global (receiver-hidden) error panel.
          setWrongPatternFlash(true);
          if (retryTimerRef.current !== null) window.clearTimeout(retryTimerRef.current);
          retryTimerRef.current = window.setTimeout(() => {
            setReceiverPattern([]);
            setWrongPatternFlash(false);
            retryTimerRef.current = null;
          }, 2000);
          return;
        }
        throw e; // 429 rate limiting and network errors must still be displayed.
      }
      setWrongPatternFlash(false);
      // Let the receiver see the successful green drawing for one second.
      setCorrectPatternFlash(true);
      await new Promise<void>(resolve => { window.setTimeout(resolve, 1000); });
      setCorrectPatternFlash(false);
      setTransfer(await getTransfer(result.transferId));
      window.scrollTo({ top: 0, behavior: 'smooth' });
      setDevices(await publishDevice(result.transferId, detectDevice('')));
    });
  }

  function verifyHex() {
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
  function confirm() {
    if (!transfer) return;
    const id = transfer.id;
    void run(async () => {
      await confirmTransfer(id);
      setTransfer(await getTransfer(id));
    });
  }

  function addFiles(event: ChangeEvent<HTMLInputElement>) {
    const picked = Array.from(event.target.files ?? []);
    event.target.value = ''; // Allows choosing the same file again after removal.
    if (!picked.length) return;
    if (files.length + picked.length > MAX_FILES) {
      setError(t('tooManyFiles', MAX_FILES)); return;
    }
    if (picked.some(f => !ALLOWED_EXTENSIONS.test(f.name) || f.size === 0 || f.size > MAX_FILE)) {
      setError(t('invalidFile')); return;
    }
    const total = files.reduce((sum, file) => sum + file.size, 0)
      + picked.reduce((sum, file) => sum + file.size, 0)
      + texts.reduce((sum, text) => sum + new TextEncoder().encode(text).length, 0)
      + codes.reduce((sum, code) => sum + new TextEncoder().encode(code.code).length, 0);
    if (total > MAX_PACKAGE) { setError(t('tooLarge')); return; }
    setFiles(previous => [...previous, ...picked]);
    setError('');
  }

  const nonemptyTexts = texts.filter(text => text.trim().length > 0);
  const nonemptyCodes = codes.filter(code => code.code.trim().length > 0);
  const packageBytes = files.reduce((sum, f) => sum + f.size, 0)
    + nonemptyTexts.reduce((sum, value) => sum + new TextEncoder().encode(value).length, 0)
    + nonemptyCodes.reduce((sum, code) => sum + new TextEncoder().encode(code.code).length, 0);
  const invalidText = nonemptyTexts.some(text => text.length > 10000);
  const canSend = (nonemptyTexts.length + files.length + nonemptyCodes.length > 0)
    && !invalidText && packageBytes <= MAX_PACKAGE
    && nonemptyTexts.length <= MAX_TEXTS && nonemptyCodes.length <= MAX_CODES;
  const isSender = mode === 'send';
  const mineConfirmed = transfer ? (isSender ? transfer.senderConfirmed : transfer.receiverConfirmed) : false;
  const connected = transfer && ['WAITING_FOR_CONFIRMATION', 'TRANSFERRING', 'AVAILABLE'].includes(transfer.status);
  const canAutoConfirm = transfer?.status === 'WAITING_FOR_CONFIRMATION'
    && !transfer.verificationRequired && !mineConfirmed && !autoConfirmPaused && Boolean(devices.sender && devices.receiver);
  const remaining = transfer?.expiresAt
    ? Math.max(0, Math.ceil((Date.parse(transfer.expiresAt) - clock) / 1000)) : 0;
  const codeExpired = isSender && transfer && (
    transfer.status === 'EXPIRED'
    || (transfer.status === 'WAITING_FOR_RECEIVER' && remaining === 0)
    || (transfer.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired && remaining === 0)
  );

  // Each side separately confirms only after a visible review period.
  useEffect(() => {
    if (!canAutoConfirm || !transfer?.id) return;
    const id = transfer.id;
    const started = Date.now();
    const ticker = window.setInterval(() => {
      const elapsed = Math.floor((Date.now() - started) / 1000);
      setAutoConfirmRemaining(Math.max(0, AUTO_CONFIRM_SECONDS - elapsed));
    }, 200);
    const timer = window.setTimeout(() => {
      void run(async () => {
        await confirmTransfer(id);
        setTransfer(await getTransfer(id));
      });
    }, AUTO_CONFIRM_SECONDS * 1000);
    return () => { window.clearTimeout(timer); window.clearInterval(ticker); };
  }, [canAutoConfirm, transfer?.id]); // run uses stable React state setters; read id captured above.

  function finish() {
    if (!transfer || !canSend || busy) return;
    setSendAnimation(true);
    const id = transfer.id;
    void run(async () => {
      try {
        // Check PNG signatures before uploading text or any attachment.
        await validateSelectedFiles(files);
        await preflightImages(files);
        if (nonemptyTexts.length) {
          setProgress(t('uploadingTexts'));
          await uploadTexts(id, nonemptyTexts);
        }
        if (nonemptyCodes.length) {
          setProgress(t('uploadingCodes'));
          await uploadCodes(id, nonemptyCodes.map(toSubmission));
        }
        for (const [index, file] of files.entries()) {
          setProgress(t('uploadingFile', index + 1, files.length, file.name));
          try {
            await uploadFile(id, file);
          } catch (uploadError) {
            const detail = uploadError instanceof Error ? uploadError.message : 'Upload rejected';
            throw new Error(`${file.name}: ${detail}`, {cause: uploadError});
          }
        }
        setProgress(t('finalizing'));
        await completePackage(id);
        setTransfer(await getTransfer(id));
        setProgress(t('readyDownload'));
      } catch (e) {
        setProgress('');
        // A failed preflight hasn't uploaded anything yet, so avoid a misleading warning.
        if (e instanceof Error && e.message.startsWith('The file "')) throw e;
        throw new Error(`${t('uploadFailed')} ${e instanceof Error ? e.message : ''}`, {cause: e});
      }
    }).finally(() => setSendAnimation(false));
  }

  async function copy(value: string, id: string) {
    const ok = await copyText(value);
    if (ok) setFeedback({ id, message: t('copiedText') });
    else setError(t('cannotCopy'));
  }

  async function download(attachment: Attachment) {
    if (!transfer) return;
    setDownloadingId(attachment.id);
    setError('');
    try {
      await downloadFile(transfer.id, attachment);
      setFeedback({ id: `file-${attachment.id}`, message: t('downloadStarted') });
    } catch (e) {
      setError(e instanceof ApiError && (e.status === 404 || e.status === 410)
        ? t('downloadGone') : e instanceof Error ? e.message : 'Could not download file');
    } finally { setDownloadingId(null); }
  }

  async function downloadAll() {
    if (!transfer || receivedFiles.length < 2 || downloadingAll) return;
    setDownloadingAll(true);
    setError('');
    try {
      await downloadAllFiles(transfer.id, receivedFiles);
      setFeedback({ id: 'all-files', message: t('zipDownloadStarted') });
    } catch (e) {
      setError(e instanceof ApiError && (e.status === 404 || e.status === 410)
        ? t('downloadGone') : e instanceof Error ? e.message : t('zipFailed'));
    } finally {
      setDownloadingAll(false);
    }
  }

  function editor() {
    return <><section className="surface editorPanel">
      {texts.map((value, index) => <div className="editorItem" key={index}>
        <div className="itemHeading"><strong>{t('text')} {index + 1}</strong>
          <button type="button" className="removeMinus" aria-label={`${t('remove')} ${t('text')} ${index + 1}`} title={t('remove')} onClick={() => setTexts(previous => previous.filter((_, i) => i !== index))}><span className="removeMinusGlyph" aria-hidden="true"/></button>
        </div>
        <textarea value={value} maxLength={10000} placeholder={t('textPlaceholder')}
          onChange={e => setTexts(previous => previous.map((text, i) => i === index ? e.target.value : text))} />
      </div>)}
      {codes.map((draft,index) => <CodeSnippetEditor key={draft.number} index={index} draft={draft} uiLanguage={language} disabled={busy}
        onChange={next => setCodes(previous => previous.map((code,i)=>i===index?next:code))}
        onRemove={() => setCodes(previous => previous.filter((_,i)=>i!==index))}/>)}
      <div className="sendixEditorButtons">
        <button className="outlineButton" disabled={busy || texts.length >= MAX_TEXTS}
          onClick={() => setTexts(previous => [...previous, ''])}>
          <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>{t('addText')}
        </button>
        <button className="outlineButton" disabled={busy || codes.length >= MAX_CODES}
          onClick={() => {
            const draft = newDraft(++scriptNumber.current);
            setCodes(previous => [...previous, draft]);
          }}>
          <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <rect x="2" y="3" width="20" height="18" rx="4"/><path d="M2 8h20M6 5.5h.01M9 5.5h.01M9 12l-3 2.5L9 17m6-5 3 2.5-3 2.5M13 11.5l-2 6"/>
          </svg>{t('addCode')}
        </button>
      </div>
    </section>
    <section className="surface editorPanel sendixAttachmentsCard">
      <label htmlFor="files" className="fieldLabel">{t('attachments')}</label>
      <input key={fileInputKey} id="files" className="fileInput" type="file"
        accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,image/*,application/pdf,text/plain"
        multiple onChange={addFiles} disabled={busy}/>
      <small className="muted">{t('addPhotosHelp')}</small>
      {files.map((file, index) => <div className="fileRow" key={`${file.name}-${index}`}>
        <LocalFile file={file} language={language}/>
        <button className="removeMinus" disabled={busy} aria-label={`${t('remove')} ${file.name}`} title={t('remove')}
          onClick={() => setFiles(previous => previous.filter((_, i) => i !== index))}><span className="removeMinusGlyph" aria-hidden="true"/></button>
      </div>)}
      <p className="packageSummary">{t('package')}: <b>{formatSize(packageBytes)}</b> / 20 MiB · {files.length}/10 {t('files')}  · {nonemptyTexts.length}/10 {t('texts')} · {nonemptyCodes.length}/10 {t('codes')}</p>
    </section></>;
  }
  function ownDevice() {
    if (!deviceInfoOpen) return null;
    return <section id="sendix-device-details" className="surface deviceSettings">
      <p className="eyebrow">{t('yourDevice')}</p>
      <DeviceCard title={t('detected')} info={detectDevice('')} language={language}/>
    </section>;
  }

  return <div className="app" data-theme={theme}>
    <header className="topbar">
      <button className="brand" onClick={goHome} aria-label="Sendix home"><span className="brandBadge"><img src="/sendix-symbol.png" alt=""/></span>sendix<span>.</span></button>
      <nav className="headerTools" aria-label="Sendix">
        <span className="connection"><i className={ready ? 'online' : ''}/><span>{mode === 'receive' ? t('receiverDevice') : mode === 'send' ? t('senderDevice') : ready ? t('connected') : t('connecting')}</span></span>
        <button className="toolButton" onClick={() => setTheme(previous => previous === 'light' ? 'dark' : 'light')}
          title={theme === 'light' ? t('dark') : t('light')} aria-label={theme === 'light' ? t('dark') : t('light')}>
          {theme === 'light' ? '☾' : '☀'}
        </button>
        <select className="toolButton languageButton m20LocaleSelect" value={language}
          onChange={event => setLanguage(event.target.value as Language)}
          title={t('language')} aria-label={t('language')}>
          <option value="en">EN</option><option value="fr">FR</option>
          <option value="zh-CN">中文</option>
        </select>
        <a className="toolButton tipLink" href="https://paypal.me/feove31" target="_blank"
          rel="noopener noreferrer" title={t('tipHint')} aria-label={t('tipHint')}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" aria-hidden="true">
            <path d="M12 21 3.6 12.6C-2 6.6 6.6-.8 12 5.5 17.4-.8 26 6.6 20.4 12.6Z"/>
          </svg>
          <span>{t('tip')}</span>
        </a>
        <a className="toolButton githubLink" href="https://github.com/feove/Sendix"
          target="_blank" rel="noopener noreferrer" title="Sendix on GitHub" aria-label="Sendix repository on GitHub (opens in a new tab)">
          <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true">
            <path d="M12 .9a11.1 11.1 0 0 0-3.51 21.64c.55.1.76-.24.76-.53v-1.9c-3.09.67-3.74-1.32-3.74-1.32-.5-1.27-1.23-1.61-1.23-1.61-1.01-.69.08-.67.08-.67 1.12.08 1.71 1.15 1.71 1.15 1 .1.36 2.06 2.9 1.48.1-.72.39-1.21.71-1.49-2.47-.28-5.06-1.24-5.06-5.48 0-1.21.43-2.2 1.14-2.98-.11-.28-.5-1.41.11-2.94 0 0 .93-.3 3.05 1.14A10.6 10.6 0 0 1 12 6.15c.95 0 1.91.13 2.8.38 2.12-1.44 3.05-1.14 3.05-1.14.61 1.53.22 2.66.1 2.94.72.78 1.15 1.77 1.15 2.98 0 4.25-2.59 5.19-5.07 5.47.41.35.77 1.04.77 2.1V22c0 .29.21.64.78.53A11.1 11.1 0 0 0 12 .9Z"/>
          </svg>
        </a>
      </nav>
    </header>
    {mode === 'receive' && transfer?.status === 'TRANSFERRING' && (
      <div className="topNoticeWrap">
        <div className="topNotice" role="status" aria-live="polite">
          <span className="noticeActivity" aria-hidden="true"><span/></span>
          <div className="noticeCopy">
            <strong>{t('receiverWaitingTitle')}</strong>
            <span>{t('waitingUpload')} <WaitingDots/></span>
          </div>
        </div>
      </div>
    )}
    {mode === 'receive' && !transfer && error && <div className="topErrorWrap">
      <div role="alert" className="error topError">{error}<button className="dismiss" onClick={() => setError('')} aria-label="Dismiss">×</button></div>
    </div>}
    <main className="main">
      {mode === 'home' ? <section className="hero">
        <span className="heroBadge"><img src="/sendix-symbol.png" alt="Sendix logo" className="heroMark"/></span>
        <p className="eyebrow m20Signature"><em>By Feove</em></p>
        <h1>{t('heroOne')}<br/><em>{t('heroTwo')}</em><span className="heroSpinner" aria-hidden="true"/></h1>
        <div className="choices">
          <button className="choice" disabled={!ready} onClick={() => { clearTransfer(); setSendStep('prepare'); setMode('send'); }}>
            <span className="choiceIcon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M12 16V3m0 0-4 4m4-4 4 4M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg></span><strong>{t('send')}</strong>
          </button>
          <button className="choice" disabled={!ready} onClick={() => { clearTransfer(); setMode('receive'); }}>
            <span className="choiceIcon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round"><path d="M12 3v13m0 0-4-4m4 4 4-4M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2"/></svg></span><strong>{t('receive')}</strong>
          </button>
        </div>
        <p className="homeIntro">{t('homeIntro')}</p>
      </section> : <section className="panel">
        <button className="back" onClick={() => !isSender && !transfer && method !== 'choose' ? chooseMethod() : goHome()}><span className="backArrow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m14 6-6 6 6 6"/></svg></span>{t('back')}</button>
        <div className="panelHeading">
          <h1 className="panelTitle">{t(isSender ? (sendStep === 'prepare' ? 'prepareTitle' : 'verifyTitle') : 'receiveTitle')}</h1>
          {transfer && <button type="button" className={`panelInfoButton ${deviceInfoOpen ? 'panelInfoButtonOpen' : ''}`}
            aria-expanded={deviceInfoOpen} aria-controls="sendix-device-details"
            onClick={() => setDeviceInfoOpen(open => !open)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5h.01"/>
            </svg>
            {t('deviceInformation')}
          </button>}
        </div>
        {isSender && <div className="m20WizardSteps" aria-label="Send steps">
          <span className={sendStep === 'prepare' ? 'm20StepActive' : ''}>{t('wizardPrepare')}</span>
          <span className="m20WizardArrow" aria-hidden="true">→</span>
          <span className={sendStep === 'verify' ? 'm20StepActive' : ''}>{t('wizardVerify')}</span>
        </div>}

        {transfer?.status === 'WAITING_FOR_CONFIRMATION' && !transfer.verificationRequired && <aside className="pairingReviewNotice" role="note">
          <span className="reviewNoticeIcon" aria-hidden="true">ⓘ</span>
          <div><strong>{t('pairingImportant')}</strong><span>{t('reviewDevicesWarning')}</span></div>
        </aside>}

        {!isSender && !transfer && method === 'scan' && !ready && <p role="status">{error || q.connecting}</p>}
        {qrMessage && <p role="status" className="muted">{q[qrMessage]}</p>}
        {deviceRetry && transfer && <div className="surface qrMethods" role="alert">
          {q.device}
          <button className="outlineButton" disabled={busy}
            onClick={() => void run(() => shareQrDevice(transfer.id, qrEpoch.current))}>{q.again}</button>
        </div>}
        {!isSender && !transfer && method === 'choose' && <div className="surface qrMethods">
          {busy ? <p role="status">{q.connecting}</p> : <>
            <button className="outlineButton" disabled={!ready} onClick={() => { setQrMessage(null); setMethod('pattern'); }}>{q.pattern}</button>
            <button className="primary qrButton" disabled={!ready} onClick={() => { setQrMessage(null); rememberScan(Date.now() + 60000); setMethod('scan'); }}><QrIcon/>{q.scan}</button>
          </>}
        </div>}
        {!isSender && !transfer && method === 'scan' && ready && <Scanner language={language}
          onTicket={startQr} onTimeout={() => chooseMethod('timeout')} onCancel={() => chooseMethod()}
          watch={s => <PatternWatch seconds={s} label={t('secondsLeft', s)}/>}/>}
        {isSender && !transfer && sendStep === 'verify' && <div className="qrOption">
          <button type="button" className="primary qrButton" disabled={busy || !ready || !canSend} onClick={() => startQr()}>
            <QrIcon/>{q.show}
          </button>
        </div>}
        {isSender && ticket && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&
          <section className="surface qrPanel">
            {!codeExpired ? <>
              <Ticket ticket={ticket} language={language}/>
              <PatternWatch seconds={remaining} label={t('secondsLeft', remaining)}/>
            </> : <>
              <p role="status">{q.expired}</p>
              <button className="primary qrButton" disabled={busy} onClick={() => { clearTransfer(); startQr(); }}><QrIcon/>{q.retry}</button>
              <button className="outlineButton" disabled={busy} onClick={clearTransfer}>{q.pattern}</button>
            </>}
          </section>}

        {isSender && !ticket && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&
          <section className="surface codeBox patternPanel patternSenderPreview">
            <p className="eyebrow">{t('patternLabel')}</p>
            {!codeExpired ? <div className="patternPreviewRow">
              <PatternGrid value={senderPattern} onChange={() => {}} disabled label={t('patternLabel')}/>
              <PatternWatch seconds={remaining} label={t('secondsLeft', remaining)}/>
            </div> : <>
              <p className="expiredMessage" role="status">{t('pairingExpired')}</p>
              <button type="button" className="primary" onClick={clearTransfer}>{t('makeNewPattern')}</button>
            </>}
          </section>}

        {isSender && transfer?.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired &&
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
        {!transfer && !isSender && method === 'pattern' && <form className="surface patternPanel"
          onSubmit={event => { event.preventDefault(); pair(); }}>
          <label className="fieldLabel">{t('enterPattern')}</label>
          <p className="patternHelp">{t('patternHelp')}</p>
          <PatternGrid value={receiverPattern} onChange={path => { setReceiverPattern(path); setError(''); }}
            disabled={busy || wrongPatternFlash || correctPatternFlash}
            invalid={wrongPatternFlash} success={correctPatternFlash} label={t('enterPattern')}/>
          <div className="patternActions">
            <button type="button" className="outlineButton" onClick={() => setReceiverPattern([])}
              disabled={busy || wrongPatternFlash || receiverPattern.length === 0}>{t('clearPattern')}</button>
            <button type="submit" className="primary" disabled={busy || wrongPatternFlash || !ready || !isValidPattern(receiverPattern)}>
              {busy ? t('connectingDevices') : t('confirmPattern')}
            </button>
          </div>
          {wrongPatternFlash && <p className="patternError" role="alert">{t('wrongPattern')}</p>}
          {correctPatternFlash && <p className="patternSuccess" role="status">{t('correctPattern')}</p>}
          <p className={`patternStatus ${isValidPattern(receiverPattern) && !wrongPatternFlash ? 'patternStatusValid' : ''}`}>
            {t('patternCount', receiverPattern.length)}
          </p>
        </form>}

        {isSender && sendStep === 'verify' && (!transfer || transfer.status === 'CANCELLED') &&
          <section className="surface patternPanel">
            <p className="eyebrow patternCreateTitle">{t('createPattern')}</p>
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

        {!transfer && isSender && sendStep === 'prepare' && <>
        <p className="m20PrepareHint">{t('prepareDescription')}</p>
        {editor()}
        <div className="m20ContinueRow"><button className="primary m20ContinueButton"
          type="button" disabled={busy || !ready || !canSend || invalidText}
          onClick={continueToVerification}>{t('continueVerification')} <span aria-hidden="true">→</span></button></div>
      </>}
      {!transfer && isSender && sendStep === 'verify' && <div className="m20EditRow">
        <button type="button" className="outlineButton" disabled={busy}
          onClick={() => {setSendStep('prepare'); setSenderPattern([]); window.scrollTo({top:0,behavior:'smooth'});}}>{t('editPackage')}</button>
        <span className="muted">{t('draftSummary')}: {files.length} {t('files')} · {nonemptyTexts.length} {t('texts')} · {nonemptyCodes.length} {t('codes')}</span>
      </div>}
      {!transfer && isSender && ownDevice()}
        {!transfer && !isSender && method !== 'scan' && ownDevice()}

        {mode === 'receive' && transfer?.status === 'AVAILABLE' && <section className="surface inbox">
          <h3>{t('received')}</h3>
          {deviceInfoOpen && loadedId === transfer.id && <>
            <div id="sendix-device-details" className="deviceGrid">
              <DeviceCard title={t('sender')} info={devices.sender} language={language}/>
              <DeviceCard title={t('youReceiver')} info={devices.receiver} language={language}/>
            </div>
            <p className="muted caption">{t('peerHint')}</p>
          </>}
          {receivedTexts.map((item, index) => <article key={item.id} className="receivedText">
            <div className="receivedTextHeader">
              <span className="receivedTextLabel">{t('text')} {index + 1}</span>
              <button type="button" className={`copyIconButton ${feedback?.id === `text-${item.id}` ? 'copied' : ''}`}
                title={feedback?.id === `text-${item.id}` ? t('copied') : t('copyText')}
                aria-label={feedback?.id === `text-${item.id}` ? t('copied') : t('copyText')}
                onClick={() => void copy(item.text, `text-${item.id}`)}>
                {feedback?.id === `text-${item.id}`
                  ? <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><path d="m5 12 4 4 10-10" strokeLinecap="round" strokeLinejoin="round"/></svg>
                  : <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" strokeLinecap="round" strokeLinejoin="round"/></svg>}
              </button>
            </div>
            <p className="selectableText">{item.text}</p>
          </article>)}
          {receivedCodes.map((item, index) => <article className="sendixReceivedCode" key={item.id}>
            <div className="sendixReceivedCodeHeader">
              <div className="m20CodeFileIdentity"><span className="m20CodeFileName">{snippetName(item,index)}</span><span className="m20CodeLanguage">{item.language}</span></div>
              <button className="copyIconButton" title={t('copyCodeSnippet')}
                aria-label={t('copyCodeSnippet')} onClick={() => void copy(item.code, `code-${item.id}`)}>
                {feedback?.id === `code-${item.id}` ? '✓' :
                  <svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                    <rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" strokeLinecap="round"/>
                  </svg>}
              </button>
            </div>
            <CodePreview source={item.code} language={item.language} uiLanguage={language}/>
          </article>)}
          {receivedFiles.map(attachment => <div key={attachment.id} className="fileRow">
            {isPreviewImage(attachment) ?
              <ReceivedImage key={transfer.id + attachment.id} transferId={transfer.id} file={attachment}
                language={language} size={formatSize(attachment.sizeBytes)}/> :
              <span className="fileName">{attachment.filename} <small className="muted">· {formatSize(attachment.sizeBytes)}</small></span>}
            <button className={`outlineButton ${feedback?.id === `file-${attachment.id}` ? 'pulseSuccess' : ''}`}
              disabled={downloadingAll || downloadingId === attachment.id} onClick={() => void download(attachment)}>
              {downloadingId === attachment.id ? t('downloading') : feedback?.id === `file-${attachment.id}` ? `✓ ${t('downloadStarted')}` : t('download')}
            </button>
          </div>)}
          {!loadedId && <p className="muted">{t('loading')}</p>}
          {loadedId === transfer.id && <div className="receiverActions">
            <button className="outlineButton" disabled={downloadingAll} onClick={receiveAnother}>{t('receiveAgain')}</button>
            {receivedFiles.length > 1 && <button className={`primary ${feedback?.id === 'all-files' ? 'pulseSuccess' : ''}`}
              disabled={downloadingAll || downloadingId !== null}
              onClick={() => void downloadAll()}>
              {downloadingAll ? t('preparingZip') : feedback?.id === 'all-files' ? `✓ ${t('zipDownloadStarted')}` : t('downloadAll')}
            </button>}
          </div>}
        </section>}

        {transfer && !(mode === 'receive' && transfer.status === 'AVAILABLE' && loadedId === transfer.id) && <section className="surface statusBox">
          <p className="eyebrow">{t('status')}</p>
          <div className="statusTitle"><span className={`stateDot state-${transfer.status}`}/><h2>{t(`status_${transfer.status}`)}</h2></div>
          <div className="confirmationRow"><span>{t('sender')}:</span><strong>{transfer.senderConfirmed ? t('confirmed') : <>{t('waiting')} <WaitingDots/></>}</strong>
            <span>{t('receiverParty')}:</span><strong>{transfer.receiverConfirmed ? t('confirmed') : <>{t('waiting')} <WaitingDots/></>}</strong></div>
          {deviceInfoOpen && isSender && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') && <div id="sendix-device-details" className="singleDevice">
            <DeviceCard title={t('yourDevice')} info={devices.sender} language={language}/>
          </div>}
          {connected && deviceInfoOpen && <>
            <div id="sendix-device-details" className="deviceGrid">
              <DeviceCard title={isSender ? t('youSender') : t('sender')} info={devices.sender} language={language}/>
              <DeviceCard title={isSender ? t('receiverParty') : t('youReceiver')} info={devices.receiver} language={language}/>
            </div>
            <p className="muted caption">{t('peerHint')}</p>
          </>}
          {canAutoConfirm && <div className="autoConfirmPanel" role="status" aria-live="off">
            <div className="autoConfirmHeading"><span>{t('autoConfirming')}</span><strong>{autoConfirmRemaining}s</strong></div>
            <div className="autoConfirmBar" aria-hidden="true"><span style={{ width: `${100 * (AUTO_CONFIRM_SECONDS - autoConfirmRemaining) / AUTO_CONFIRM_SECONDS}%` }}/></div>
            <button type="button" className="autoConfirmPause" onClick={() => setAutoConfirmPaused(true)}>{t('pauseConfirmation')}</button>
          </div>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !transfer.verificationRequired && !mineConfirmed && !canAutoConfirm && <button className="primary confirmConnectionButton"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>{t('confirm')}</button>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && mineConfirmed && <p className="muted">{t('waitingOther')}</p>}
          {transfer.status === 'TRANSFERRING' && isSender && <p className="success">✓ {t('bothConfirmed')}</p>}
          {progress && <p className="success" role="status">{progress}</p>}
          {transfer.status === 'AVAILABLE' && isSender && <>
            <p className="success">✓ {t('availableSender')}</p>
            <div className="actionRow">
              <button className="primary" disabled={busy} onClick={() => { clearTransfer(); setMode('send'); }}>{t('sendAgain')}</button>
              <button className="outlineButton" disabled={busy} onClick={newPackage}>{t('newPackage')}</button>
            </div>
            <p className="muted caption">{t('samePackageHint')}</p>
            {files.length > 0 && <div className="sentFilesSummary">
              <p className="eyebrow">{t('filesSent')}</p>
              <ul>{files.map((file, index) => <li key={`${file.name}-${index}`}>
                <LocalFile file={file} language={language}/>
              </li>)}</ul>
            </div>}
          </>}
          {(transfer.status === 'EXPIRED' || transfer.status === 'CANCELLED') && !isSender && <>
            <p className="muted">{t('expiredReceiver')}</p>
            <button className="outlineButton" onClick={receiveAnother}>{t('receiveAgain')}</button>
          </>}
        </section>}

        {isSender && transfer?.status === 'TRANSFERRING' && <>
          <div className="sendAction">
            <button className={`primary finishButton ${sendAnimation ? 'm20Sending' : ''}`} disabled={busy || !canSend} onClick={finish}>
              {busy ? (progress || t('finalizing')) : t('finish')}
              {(!busy || sendAnimation) && <span className="m20UploadArrow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 16V3m0 0-4 4m4-4 4 4M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg></span>}
              {sendAnimation && <span className="m20SendBubbles" aria-hidden="true"><i/><i/><i/></span>}
            </button>
          </div>
        <p className="m20LockedDraft muted">{t('draftSummary')}: {files.length} {t('files')} · {nonemptyTexts.length} {t('texts')} · {nonemptyCodes.length} {t('codes')}</p>
      </>}

      </section>}
      {error && !(mode === 'receive' && !transfer) && <div role="alert" className="error">{error} <button className="dismiss" onClick={() => setError('')} aria-label="Dismiss">×</button></div>}
    </main>
    {feedback && <div key={feedback.id} className="toast" role="status">✓ {feedback.message}</div>}
    <footer className="m20Footer"><em>By Feove</em></footer>
  </div>;
}
