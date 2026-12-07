import { useEffect, useState, type ChangeEvent } from 'react';
import {
  ApiError, completePackage, confirmTransfer, createTransfer, detectDevice, downloadFile,
  ensureSession, getDevices, getFiles, getTexts, getTransfer, pairTransfer,
  publishDevice, uploadFile, uploadTexts,
  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer,
} from './api';
import { copyText } from './clipboard';
import { translate, type Language } from './i18n';
import './App.css';

type Mode = 'home' | 'send' | 'receive';
type Theme = 'light' | 'dark';
const MAX_FILE = 10 * 1024 * 1024;
const MAX_PACKAGE = 20 * 1024 * 1024;
const MAX_FILES = 10;
const MAX_TEXTS = 10;
const ALLOWED_EXTENSIONS = /\.(pdf|png|jpe?g|webp|txt)$/i;
const emptyPair: DevicePair = { sender: null, receiver: null };
const formatSize = (size: number) => size >= 1024 * 1024
  ? `${(size / (1024 * 1024)).toFixed(2)} MiB`
  : `${Math.max(1, Math.ceil(size / 1024))} KiB`;

function readPreference<T extends string>(key: string, valid: readonly T[], fallback: T): T {
  try {
    const value = localStorage.getItem(key);
    return valid.find(option => option === value) ?? fallback;
  } catch { return fallback; }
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

export default function App() {
  const [language, setLanguage] = useState<Language>(() => readPreference<Language>('sendix-language', ['en', 'fr'], 'en'));
  const [theme, setTheme] = useState<Theme>(() => readPreference<Theme>('sendix-theme', ['light', 'dark'], 'light'));
  const t = (key: string, ...args: (number | string)[]) => translate(language, key, ...args);
  const [mode, setMode] = useState<Mode>('home');
  const [ready, setReady] = useState(false);
  const [transfer, setTransfer] = useState<Transfer | null>(null);
  const [devices, setDevices] = useState<DevicePair>(emptyPair);
  const [locationLabel, setLocationLabel] = useState('');
  const [pairingCode, setPairingCode] = useState('');
  const [texts, setTexts] = useState<string[]>(['']);
  const [files, setFiles] = useState<File[]>([]);
  const [fileInputKey, setFileInputKey] = useState(0);
  const [receivedTexts, setReceivedTexts] = useState<TextItem[]>([]);
  const [receivedFiles, setReceivedFiles] = useState<Attachment[]>([]);
  const [loadedId, setLoadedId] = useState('');
  const [busy, setBusy] = useState(false);
  const [downloadingId, setDownloadingId] = useState<string | null>(null);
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

  useEffect(() => {
    if (mode !== 'send' || transfer?.status !== 'WAITING_FOR_RECEIVER') return;
    const timer = window.setInterval(() => setClock(Date.now()), 1000);
    return () => clearInterval(timer);
  }, [mode, transfer?.id, transfer?.status]);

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
        if (active) setTransfer(next);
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
          setTransfer(current => current?.id === id ? { ...current, status: 'EXPIRED', code: null } : current);
          setError('');
        } else { setError(e instanceof Error ? e.message : 'Cannot refresh transfer'); }
      } finally { fetching = false; }
    };
    const timer = window.setInterval(() => { void refresh(); }, 1500);
    return () => { active = false; window.clearInterval(timer); };
  }, [transfer?.id, transfer?.status]);

  useEffect(() => {
    if (mode !== 'receive' || !transfer || transfer.status !== 'AVAILABLE' || loadedId === transfer.id) return;
    let active = true;
    const id = transfer.id;
    Promise.all([getTexts(id), getFiles(id)])
      .then(([textPackage, attachments]) => {
        if (active) {
          setReceivedTexts(textPackage.items);
          setReceivedFiles(attachments);
          setLoadedId(id);
          setError('');
        }
      })
      .catch(e => {
        if (!active) return;
        if (e instanceof ApiError && (e.status === 404 || e.status === 410)) {
          setTransfer(current => current?.id === id ? { ...current, status: 'EXPIRED', code: null } : current);
          setError('');
        } else { setError(e instanceof Error ? e.message : 'Unable to load package'); }
      });
    return () => { active = false; };
  }, [mode, transfer?.id, transfer?.status, loadedId]);

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError('');
    try { await action(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Unexpected error'); }
    finally { setBusy(false); }
  }

  function clearTransfer() {
    setTransfer(null);
    setDevices(emptyPair);
    setReceivedTexts([]);
    setReceivedFiles([]);
    setLoadedId('');
    setProgress('');
    setError('');
    setFeedback(null);
    setPairingCode('');
  }

  function goHome() { clearTransfer(); setMode('home'); window.scrollTo({ top: 0, behavior: 'smooth' }); }
  function newPackage() {
    clearTransfer();
    setTexts(['']);
    setFiles([]);
    setFileInputKey(value => value + 1);
    setMode('send');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  function receiveAnother() { clearTransfer(); setMode('receive'); window.scrollTo({ top: 0, behavior: 'smooth' }); }

  function startTransfer() {
    void run(async () => {
      const created = await createTransfer();
      // Reuse the local draft. Old unclaimed transfers expire and are cleaned up by the backend.
      setTransfer(created);
      window.scrollTo({ top: 0, behavior: 'smooth' });
      setDevices(emptyPair);
      setLoadedId('');
      setReceivedTexts([]);
      setReceivedFiles([]);
      setProgress('');
      setClock(Date.now());
      setDevices(await publishDevice(created.id, detectDevice(locationLabel)));
    });
  }

  function pair() {
    void run(async () => {
      const result = await pairTransfer(pairingCode.trim().toUpperCase());
      setTransfer(await getTransfer(result.transferId));
      window.scrollTo({ top: 0, behavior: 'smooth' });
      setDevices(await publishDevice(result.transferId, detectDevice(locationLabel)));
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
      + texts.reduce((sum, text) => sum + new TextEncoder().encode(text).length, 0);
    if (total > MAX_PACKAGE) { setError(t('tooLarge')); return; }
    setFiles(previous => [...previous, ...picked]);
    setError('');
  }

  const nonemptyTexts = texts.filter(text => text.trim().length > 0);
  const packageBytes = files.reduce((sum, f) => sum + f.size, 0)
    + nonemptyTexts.reduce((sum, value) => sum + new TextEncoder().encode(value).length, 0);
  const invalidText = nonemptyTexts.some(text => text.length > 10000);
  const canSend = (nonemptyTexts.length + files.length > 0)
    && !invalidText && packageBytes <= MAX_PACKAGE && nonemptyTexts.length <= MAX_TEXTS;
  const isSender = mode === 'send';
  const mineConfirmed = transfer ? (isSender ? transfer.senderConfirmed : transfer.receiverConfirmed) : false;
  const connected = transfer && ['WAITING_FOR_CONFIRMATION', 'TRANSFERRING', 'AVAILABLE'].includes(transfer.status);
  const remaining = transfer?.expiresAt
    ? Math.max(0, Math.ceil((Date.parse(transfer.expiresAt) - clock) / 1000)) : 0;
  const codeExpired = isSender && transfer && (
    transfer.status === 'EXPIRED'
    || (transfer.status === 'WAITING_FOR_RECEIVER' && remaining === 0)
  );

  function finish() {
    if (!transfer || !canSend) return;
    const id = transfer.id;
    void run(async () => {
      try {
        if (nonemptyTexts.length) {
          setProgress(t('uploadingTexts'));
          await uploadTexts(id, nonemptyTexts);
        }
        for (const [index, file] of files.entries()) {
          setProgress(t('uploadingFile', index + 1, files.length, file.name));
          await uploadFile(id, file);
        }
        setProgress(t('finalizing'));
        await completePackage(id);
        setTransfer(await getTransfer(id));
        setProgress(t('readyDownload'));
      } catch (e) {
        setProgress('');
        throw new Error(`${t('uploadFailed')} ${e instanceof Error ? e.message : ''}`);
      }
    });
  }

  async function copy(value: string, id: string) {
    const ok = await copyText(value);
    if (ok) setFeedback({ id, message: id === 'code' ? t('copied') : t('copiedText') });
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

  function editor() {
    return <section className="surface editorPanel">
      <p className="eyebrow">{t('editor')}</p>
      {texts.map((value, index) => <div className="editorItem" key={index}>
        <div className="itemHeading"><strong>{t('text')} {index + 1}</strong>
          <button type="button" className="subtleButton" onClick={() => setTexts(previous => previous.filter((_, i) => i !== index))}>{t('remove')}</button>
        </div>
        <textarea value={value} maxLength={10000} placeholder={t('textPlaceholder')}
          onChange={e => setTexts(previous => previous.map((text, i) => i === index ? e.target.value : text))} />
      </div>)}
      <button className="outlineButton" disabled={busy || texts.length >= MAX_TEXTS}
        onClick={() => setTexts(previous => [...previous, ''])}>{t('addText')}</button>
      <label htmlFor="files" className="fieldLabel">{t('attachments')}</label>
      <input key={fileInputKey} id="files" className="fileInput" type="file"
        accept=".pdf,.png,.jpg,.jpeg,.webp,.txt,image/*,application/pdf,text/plain"
        multiple onChange={addFiles} disabled={busy}/>
      <small className="muted">{t('addPhotosHelp')}</small>
      {files.map((file, index) => <div className="fileRow" key={`${file.name}-${index}`}>
        <span className="fileName">{file.name} <small className="muted">· {formatSize(file.size)}</small></span>
        <button className="subtleButton" disabled={busy}
          onClick={() => setFiles(previous => previous.filter((_, i) => i !== index))}>{t('remove')}</button>
      </div>)}
      <p className="packageSummary">{t('package')}: <b>{formatSize(packageBytes)}</b> / 20 MiB · {files.length}/10 {t('files')} · {nonemptyTexts.length}/10 {t('texts')}</p>
    </section>;
  }

  function ownDevice() {
    return <section className="surface deviceSettings">
      <p className="eyebrow">{t('yourDevice')}</p>
      <DeviceCard title={t('detected')} info={detectDevice(locationLabel)} language={language}/>
      <label htmlFor="locationLabel" className="fieldLabel">{t('optionalLocation')}</label>
      <input id="locationLabel" className="textInput" value={locationLabel}
        onChange={e => setLocationLabel(e.target.value)} maxLength={80} placeholder={t('locationPlaceholder')}/>
      <p className="muted caption">{t('locationHint')}</p>
    </section>;
  }

  return <div className="app" data-theme={theme}>
    <header className="topbar">
      <button className="brand" onClick={goHome} aria-label="Sendix home"><img src="/sendix-mark.png" alt=""/>sendix<span>.</span></button>
      <nav className="headerTools" aria-label="Preferences">
        <span className="connection"><i className={ready ? 'online' : ''}/><span>{ready ? t('connected') : t('connecting')}</span></span>
        <button className="toolButton" onClick={() => setTheme(previous => previous === 'light' ? 'dark' : 'light')}
          title={theme === 'light' ? t('dark') : t('light')} aria-label={theme === 'light' ? t('dark') : t('light')}>
          {theme === 'light' ? '☾' : '☀'}
        </button>
        <button className="toolButton languageButton" onClick={() => setLanguage(previous => previous === 'en' ? 'fr' : 'en')}
          title={t('language')} aria-label={t('language')}>{language.toUpperCase()} <span>⌄</span></button>
      </nav>
    </header>
    <main className="main">
      {mode === 'home' ? <section className="hero">
        <img src="/sendix-mark.png" alt="Sendix logo" className="heroMark"/>
        <p className="eyebrow">{t('tagline')}</p>
        <h1>{t('heroOne')}<br/><em>{t('heroTwo')}</em></h1>
        <div className="choices">
          <button className="choice" disabled={!ready} onClick={() => { clearTransfer(); setMode('send'); }}>
            <span className="choiceIcon">↗</span><strong>{t('send')}</strong>
          </button>
          <button className="choice" disabled={!ready} onClick={() => { clearTransfer(); setMode('receive'); }}>
            <span className="choiceIcon">↙</span><strong>{t('receive')}</strong>
          </button>
        </div>
        <p className="homeIntro">{t('homeIntro')}</p>
      </section> : <section className="panel">
        <button className="back" onClick={goHome}>← {t('back')}</button>
        <p className="eyebrow">{t(isSender ? 'senderDevice' : 'receiverDevice')}</p>
        <h1 className="panelTitle">{t(isSender ? 'sendTitle' : 'receiveTitle')}</h1>

        {/* The pairing code always appears above peer/device information. */}
        {isSender && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') && <section className="surface codeBox">
          <p className="eyebrow">{t('pairingLabel')}</p>
          {!codeExpired && transfer.code ? <>
            <strong className="pairingDigits">{transfer.code}</strong>
            <p className="muted codeHint">{t('pairingValid', remaining)}</p>
            <button className="outlineButton" onClick={() => void copy(transfer.code!, 'code')}>{feedback?.id === 'code' ? `✓ ${t('copied')}` : t('copyCode')}</button>
          </> : <>
            <p className="expiredMessage">{t('pairingExpired')}</p>
            <button className="primary" disabled={busy} onClick={startTransfer}>{busy ? t('generating') : t('newCode')}</button>
            <p className="muted caption">{t('newCodeHint')}</p>
          </>}
        </section>}

        {!transfer && !isSender && <form className="surface" onSubmit={event => { event.preventDefault(); pair(); }}>
          <label htmlFor="pairing" className="fieldLabel">{t('enterCode')}</label>
          <input id="pairing" className="pairingInput" value={pairingCode} required autoComplete="off"
            onChange={event => setPairingCode(event.target.value.toUpperCase())} maxLength={8} placeholder="A9"/>
          <button className="primary" disabled={busy || !ready}>{busy ? t('connectingDevices') : t('connect')}</button>
        </form>}

        {!transfer && isSender && <>{editor()}{ownDevice()}
          <button className="primary mainAction" disabled={busy || !ready || !canSend} onClick={startTransfer}>
            {busy ? t('generating') : t('generate')}
          </button>
        </>}
        {!transfer && !isSender && ownDevice()}

        {transfer && <section className="surface statusBox">
          <p className="eyebrow">{t('status')}</p>
          <div className="statusTitle"><span className={`stateDot state-${transfer.status}`}/><h2>{t(`status_${transfer.status}`)}</h2></div>
          <div className="confirmationRow"><span>{t('sender')}:</span><strong>{transfer.senderConfirmed ? t('confirmed') : t('waiting')}</strong>
            <span>{t('receiverParty')}:</span><strong>{transfer.receiverConfirmed ? t('confirmed') : t('waiting')}</strong></div>
          {isSender && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') && <div className="singleDevice">
            <DeviceCard title={t('yourDevice')} info={devices.sender} language={language}/>
          </div>}
          {connected && <>
            <div className="deviceGrid">
              <DeviceCard title={isSender ? t('youSender') : t('sender')} info={devices.sender} language={language}/>
              <DeviceCard title={isSender ? t('receiverParty') : t('youReceiver')} info={devices.receiver} language={language}/>
            </div>
            <p className="muted caption">{t('peerHint')}</p>
          </>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && <button className="primary"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>{t('confirm')}</button>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && mineConfirmed && <p className="muted">{t('waitingOther')}</p>}
          {transfer.status === 'TRANSFERRING' && isSender && <p className="success">✓ {t('bothConfirmed')}</p>}
          {transfer.status === 'TRANSFERRING' && !isSender && <p className="muted">{t('waitingUpload')}</p>}
          {progress && <p className="success" role="status">{progress}</p>}
          {transfer.status === 'AVAILABLE' && isSender && <>
            <p className="success">✓ {t('availableSender')}</p>
            <div className="actionRow">
              <button className="primary" disabled={busy} onClick={startTransfer}>{t('sendAgain')}</button>
              <button className="outlineButton" disabled={busy} onClick={newPackage}>{t('newPackage')}</button>
            </div>
            <p className="muted caption">{t('samePackageHint')}</p>
          </>}
          {(transfer.status === 'EXPIRED' || transfer.status === 'CANCELLED') && !isSender && <>
            <p className="muted">{t('expiredReceiver')}</p>
            <button className="outlineButton" onClick={receiveAnother}>{t('receiveAgain')}</button>
          </>}
        </section>}

        {isSender && transfer?.status === 'TRANSFERRING' && <>
          {editor()}
          <button className="primary mainAction" disabled={busy || !canSend} onClick={finish}>
            {busy ? (progress || t('finalizing')) : t('finish')}
          </button>
        </>}
        {isSender && transfer?.status === 'WAITING_FOR_CONFIRMATION' && editor()}
        {isSender && (transfer?.status === 'WAITING_FOR_RECEIVER' || transfer?.status === 'EXPIRED') && editor()}
        {mode === 'receive' && transfer?.status === 'AVAILABLE' && <section className="surface inbox">
          <h3>{t('received')}</h3>
          {receivedTexts.map(item => <article key={item.id} className="receivedText">
            <p className="selectableText">{item.text}</p>
            <button className={`outlineButton ${feedback?.id === `text-${item.id}` ? 'pulseSuccess' : ''}`}
              onClick={() => void copy(item.text, `text-${item.id}`)}>
              {feedback?.id === `text-${item.id}` ? `✓ ${t('copied')}` : t('copyText')}
            </button>
          </article>)}
          {receivedFiles.map(attachment => <div key={attachment.id} className="fileRow">
            <span className="fileName">{attachment.filename} <small className="muted">· {formatSize(attachment.sizeBytes)}</small></span>
            <button className={`outlineButton ${feedback?.id === `file-${attachment.id}` ? 'pulseSuccess' : ''}`}
              disabled={downloadingId === attachment.id} onClick={() => void download(attachment)}>
              {downloadingId === attachment.id ? t('downloading') : feedback?.id === `file-${attachment.id}` ? `✓ ${t('downloadStarted')}` : t('download')}
            </button>
          </div>)}
          {!loadedId && <p className="muted">{t('loading')}</p>}
          {loadedId === transfer.id && <button className="outlineButton receiveAnother" onClick={receiveAnother}>{t('receiveAgain')}</button>}
        </section>}
      </section>}
      {error && <div role="alert" className="error">{error} <button className="dismiss" onClick={() => setError('')} aria-label="Dismiss">×</button></div>}
    </main>
    {feedback && <div key={feedback.id} className="toast" role="status">✓ {feedback.message}</div>}
    <footer>{t('devOnly')}</footer>
  </div>;
}
