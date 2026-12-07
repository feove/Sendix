import { useEffect, useState, type ChangeEvent } from 'react';
import {
  completePackage, confirmTransfer, createTransfer, detectDevice, downloadFile,
  ensureSession, getDevices, getFiles, getTexts, getTransfer, pairTransfer,
  publishDevice, uploadFile, uploadTexts,
  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer,
} from './api';
import './App.css';

type Mode = 'home' | 'send' | 'receive';
const MAX_FILE = 10 * 1024 * 1024;
const MAX_PACKAGE = 20 * 1024 * 1024;
const MAX_FILES = 10;
const MAX_TEXTS = 10;
const bytes = (size: number) => `${(size / 1024 / 1024).toFixed(2)} MiB`;
function DeviceCard({ title, info }: { title: string; info: DeviceInfo | null }) {
  return <div className="deviceCard"><strong>{title}</strong>
    {info ? <>
      <span>{info.deviceType} · {info.operatingSystem}</span>
      <span>{info.browser} · {info.timezone}</span>
      <span>{info.locationLabel ? `Location (shared): ${info.locationLabel}` : 'Location: not shared'}</span>
    </> : <span className="muted">Waiting for device information...</span>}
  </div>;
}

export default function App() {
  const [mode, setMode] = useState<Mode>('home');
  const [ready, setReady] = useState(false);
  const [transfer, setTransfer] = useState<Transfer | null>(null);
  const [devices, setDevices] = useState<DevicePair>({ sender: null, receiver: null });
  const [locationLabel, setLocationLabel] = useState('');
  const [pairingCode, setPairingCode] = useState('');
  const [texts, setTexts] = useState<string[]>(['']);
  const [files, setFiles] = useState<File[]>([]);
  const [receivedTexts, setReceivedTexts] = useState<TextItem[]>([]);
  const [receivedFiles, setReceivedFiles] = useState<Attachment[]>([]);
  const [busy, setBusy] = useState(false);
  const [progress, setProgress] = useState('');
  const [error, setError] = useState('');
  const [loadedId, setLoadedId] = useState('');

  useEffect(() => {
    let active = true;
    ensureSession().then(() => { if (active) setReady(true); })
      .catch(e => { if (active) setError(e instanceof Error ? e.message : 'Backend unavailable'); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!transfer?.id || transfer.status === 'EXPIRED' || transfer.status === 'CANCELLED') return;
    let active = true;
    let fetching = false;
    const id = transfer.id;
    const refresh = async () => {
      if (fetching) return;
      fetching = true;
      try {
        const [next, info] = await Promise.all([getTransfer(id), getDevices(id)]);
        if (active) { setTransfer(next); setDevices(info); }
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : 'Cannot refresh transfer');
      } finally { fetching = false; }
    };
    const timer = window.setInterval(() => { void refresh(); }, 1500);
    return () => { active = false; clearInterval(timer); };
  }, [transfer?.id, transfer?.status]);

  useEffect(() => {
    if (mode !== 'receive' || !transfer || transfer.status !== 'AVAILABLE' || loadedId === transfer.id) return;
    let active = true;
    const id = transfer.id;
    Promise.all([getTexts(id), getFiles(id)]).then(([txt, attachments]) => {
      if (active) { setReceivedTexts(txt.items); setReceivedFiles(attachments); setLoadedId(id); }
    }).catch(e => { if (active) setError(e instanceof Error ? e.message : 'Unable to load package'); });
    return () => { active = false; };
  }, [mode, transfer?.id, transfer?.status, loadedId]);

  async function run(action: () => Promise<void>) {
    setBusy(true); setError('');
    try { await action(); } catch (e) { setError(e instanceof Error ? e.message : 'Unexpected error'); }
    finally { setBusy(false); }
  }
  function reset() {
    setMode('home'); setTransfer(null); setDevices({ sender: null, receiver: null });
    setLoadedId(''); setReceivedTexts([]); setReceivedFiles([]);
    setPairingCode(''); setProgress(''); setError('');
  }
  function prepareSend() { setMode('send'); setError(''); }
  function send() {
    void run(async () => {
      const created = await createTransfer();
      setTransfer(created);
      setDevices(await publishDevice(created.id, detectDevice(locationLabel)));
    });
  }
  function receive() {
    void run(async () => {
      const paired = await pairTransfer(pairingCode.trim().toUpperCase());
      const id = paired.transferId;
      setTransfer(await getTransfer(id));
      setDevices(await publishDevice(id, detectDevice(locationLabel)));
    });
  }
  function confirm() {
    if (!transfer) return;
    const id = transfer.id;
    void run(async () => { await confirmTransfer(id); setTransfer(await getTransfer(id)); });
  }
  function addFiles(event: ChangeEvent<HTMLInputElement>) {
    const picked = Array.from(event.target.files ?? []);
    if (picked.length + files.length > MAX_FILES) { setError(`Maximum ${MAX_FILES} files`); return; }
    if (picked.some(f => !/\.(pdf|png|txt)$/i.test(f.name) || f.size === 0 || f.size > MAX_FILE)) {
      setError('Select PDF, PNG or TXT files between 1 byte and 10 MiB'); return;
    }
    setFiles(prev => [...prev, ...picked]); setError(''); event.target.value = '';
  }
  const nonemptyTexts = texts.map(t => t.trim()).filter(Boolean);
  const packageBytes = files.reduce((n, f) => n + f.size, 0) + new TextEncoder().encode(nonemptyTexts.join('')).length;
  const invalidText = nonemptyTexts.some(t => t.length > 10000);
  const canSend = (nonemptyTexts.length + files.length > 0) && packageBytes <= MAX_PACKAGE && !invalidText;
  function finish() {
    if (!transfer || !canSend) return;
    const id = transfer.id;
    void run(async () => {
      if (nonemptyTexts.length) { setProgress('Uploading text entries...'); await uploadTexts(id, nonemptyTexts); }
      for (const [index, file] of files.entries()) {
        setProgress(`Uploading ${index + 1}/${files.length}: ${file.name}`);
        await uploadFile(id, file);
      }
      setProgress('Finalizing package...');
      await completePackage(id);
      setTransfer(await getTransfer(id));
      setProgress('Package ready for download!');
    });
  }
  const isSender = mode === 'send';
  const mineConfirmed = transfer ? (isSender ? transfer.senderConfirmed : transfer.receiverConfirmed) : false;
  const connected = transfer && ['WAITING_FOR_CONFIRMATION', 'TRANSFERRING', 'AVAILABLE'].includes(transfer.status);
  const otherInfo = isSender ? devices.receiver : devices.sender;
  const ownInfo = isSender ? devices.sender : devices.receiver;

  return <div className="app">
    <header className="topbar"><button className="logo" onClick={reset}>sendix<span>.</span></button>
      <span className="connection"><i className={ready ? 'online' : ''}/>{ready ? 'Backend connected' : 'Connecting...'}</span>
    </header>
    <main className="main">
      {mode === 'home' ? <>
        <p className="eyebrow">ACCOUNT-FREE FILE TRANSFERS</p>
        <h1>Share a little.<br/><em>Anywhere.</em></h1>
        <p className="intro">Prepare a package, pair devices, confirm who you're connecting to, then transfer.</p>
        <div className="choices">
          <button disabled={!ready} onClick={prepareSend} className="choice"><span className="symbol">↗</span><strong>Send</strong><small>Prepare text and files</small></button>
          <button disabled={!ready} onClick={() => setMode('receive')} className="choice"><span className="symbol">↙</span><strong>Receive</strong><small>Enter a temporary pairing code</small></button>
        </div>
      </> : <section className="panel wide">
        <button className="back" onClick={reset}>← Back to home</button>
        <p className="eyebrow">{isSender ? 'SENDER DEVICE' : 'RECEIVER DEVICE'}</p>
        <h1>{isSender ? 'Send a package' : 'Receive a package'}</h1>

        {!transfer && <>
          <div className="statusbox">
            <p className="eyebrow">YOUR DEVICE</p>
            <DeviceCard title="Detected information" info={detectDevice(locationLabel)}/>
            <label htmlFor="locationLabel">Optional location label to share</label>
            <input id="locationLabel" className="textInput" placeholder="e.g. Bangkok, Thailand" value={locationLabel}
              maxLength={80} onChange={e => setLocationLabel(e.target.value)} />
            <small className="muted">This is self-entered. We do not request GPS or IP geolocation. Both devices will see it.</small>
          </div>
          {isSender ? <div className="statusbox">
            <p className="eyebrow">PACKAGE EDITOR</p>
            {texts.map((text, index) => <div key={index} className="editorItem">
              <div className="itemHeading"><strong>Text {index + 1}</strong>
                <button className="smallButton" onClick={() => setTexts(old => old.filter((_, i) => i !== index))}>Remove</button></div>
              <textarea value={text} maxLength={10000} placeholder="Paste text, a link, or a note..."
                onChange={e => setTexts(old => old.map((v, i) => i === index ? e.target.value : v))} />
            </div>)}
            <button className="secondary" disabled={texts.length >= MAX_TEXTS} onClick={() => setTexts(old => [...old, ''])}>+ Add text</button>
            <label htmlFor="files">Attachments · PDF, PNG, TXT · max 10 MiB/file</label>
            <input id="files" className="fileInput" type="file" accept=".pdf,.png,.txt" multiple onChange={addFiles} />
            {files.map((file, i) => <div className="fileRow" key={`${file.name}-${i}`}><span>{file.name} · {bytes(file.size)}</span>
              <button className="smallButton" onClick={() => setFiles(old => old.filter((_, n) => i !== n))}>Remove</button></div>)}
            <p className="muted">Package: {bytes(packageBytes)} / 20 MiB · {files.length}/10 files · {nonemptyTexts.length}/10 texts</p>
            <button className="primary" disabled={busy || !canSend} onClick={send}>Generate pairing code</button>
          </div> : <form onSubmit={e => { e.preventDefault(); receive(); }} className="statusbox">
            <label htmlFor="pairing">Pairing code</label>
            <input id="pairing" value={pairingCode} onChange={e => setPairingCode(e.target.value.toUpperCase())}
              placeholder="A9" maxLength={8} autoComplete="off" required />
            <button className="primary" disabled={busy || !ready}>{busy ? 'Connecting...' : 'Connect devices'}</button>
          </form>}
        </>}

        {isSender && transfer?.code && <div className="codebox"><span>Pair your devices within 60 seconds</span>
          <strong>{transfer.code}</strong><small>The package is ready locally; nothing has been uploaded yet.</small></div>}
        {transfer && <div className="statusbox"><p className="eyebrow">TRANSFER STATUS</p>
          <h2>{transfer.status.replaceAll('_', ' ')}</h2>
          <p>Sender: <b>{transfer.senderConfirmed ? 'Confirmed' : 'Waiting'}</b></p>
          <p>Receiver: <b>{transfer.receiverConfirmed ? 'Confirmed' : 'Waiting'}</b></p>
          {connected && <><div className="deviceGrid">
            <DeviceCard title={isSender ? 'You · sender' : 'Sender'} info={isSender ? ownInfo : otherInfo}/>
            <DeviceCard title={isSender ? 'Receiver' : 'You · receiver'} info={isSender ? otherInfo : ownInfo}/>
          </div><p className="muted hint">Device details are reported by each browser and may be inaccurate. Only confirm if you expect this connection.</p></>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && <button className="primary"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>Confirm this connection</button>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && mineConfirmed && <p className="muted">Waiting for the other device to confirm...</p>}
          {transfer.status === 'TRANSFERRING' && isSender && <>
            <p className="success">✓ Both devices confirmed. Your package is ready to upload.</p>
            <p>{nonemptyTexts.length} text entries · {files.length} attachments · {bytes(packageBytes)}</p>
            <button className="primary" disabled={busy || !canSend} onClick={finish}>Finish &amp; Send</button>
          </>}
          {transfer.status === 'TRANSFERRING' && !isSender && <p className="muted">Waiting for the sender to upload the package...</p>}
          {progress && <p className="success" role="status">{progress}</p>}
          {transfer.status === 'AVAILABLE' && isSender && <p className="success">✓ Package available for the receiver.</p>}
          {transfer.status === 'AVAILABLE' && !isSender && <div className="inbox">
            <h3>Received package</h3>
            {receivedTexts.map(t => <div key={t.id} className="receivedText"><p>{t.text}</p>
              <button className="secondary" onClick={() => void navigator.clipboard?.writeText(t.text)}>Copy text</button></div>)}
            {receivedFiles.map(a => <div className="fileRow" key={a.id}><span>{a.filename} · {bytes(a.sizeBytes)}</span>
              <button className="secondary" onClick={() => void run(() => downloadFile(transfer.id, a))}>Download</button></div>)}
            {!loadedId && <p className="muted">Loading received items...</p>}
          </div>}
          {transfer.status === 'EXPIRED' && <p className="muted">Transfer expired. Go back to start again.</p>}
        </div>}
      </section>}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
    <footer>Sendix · Anonymous device pairing · Development only</footer>
  </div>;
}
