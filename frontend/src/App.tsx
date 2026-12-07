import { useEffect, useState } from 'react';
import { confirmTransfer, createTransfer, ensureSession, getTransfer, pairTransfer, type Transfer } from './api';
import './App.css';

type Mode = 'home' | 'send' | 'receive';

function App() {
  const [mode, setMode] = useState<Mode>('home');
  const [ready, setReady] = useState(false);
  const [transfer, setTransfer] = useState<Transfer | null>(null);
  const [pairingCode, setPairingCode] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    ensureSession().then(() => { if (active) setReady(true); })
      .catch((e: unknown) => { if (active) setError(e instanceof Error ? e.message : 'Backend unavailable'); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!transfer || transfer.status === 'EXPIRED' || transfer.status === 'CANCELLED') return;
    let active = true;
    let fetching = false;
    const id = transfer.id;
    const timer = window.setInterval(async () => {
      if (fetching) return;
      fetching = true;
      try {
        const next = await getTransfer(id);
        if (active) { setTransfer(next); setError(''); }
      } catch (e) {
        if (active) setError(e instanceof Error ? e.message : 'Could not refresh transfer');
      } finally { fetching = false; }
    }, 1500);
    return () => { active = false; window.clearInterval(timer); };
  }, [transfer?.id, transfer?.status]);

  async function perform(fn: () => Promise<void>) {
    setBusy(true);
    setError('');
    try { await fn(); }
    catch (e) { setError(e instanceof Error ? e.message : 'Unexpected error'); }
    finally { setBusy(false); }
  }

  function reset() {
    setMode('home'); setTransfer(null); setPairingCode(''); setError('');
  }

  function startSend() {
    setMode('send'); setTransfer(null);
    void perform(async () => { setTransfer(await createTransfer()); });
  }

  function startReceive() {
    void perform(async () => {
      const paired = await pairTransfer(pairingCode.trim().toUpperCase());
      setTransfer(await getTransfer(paired.transferId));
    });
  }

  function confirm() {
    if (!transfer) return;
    const id = transfer.id;
    void perform(async () => {
      await confirmTransfer(id);
      setTransfer(await getTransfer(id));
    });
  }

  const mineConfirmed = transfer && (mode === 'send' ? transfer.senderConfirmed : transfer.receiverConfirmed);
  const canConfirm = transfer?.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed;

  return <div className="app">
    <header className="topbar"><button className="logo" onClick={reset}>sendix<span>.</span></button>
      <span className="connection"><i className={ready ? 'online' : ''}/>{ready ? 'Backend connected' : 'Connecting...'}</span>
    </header>
    <main className="main">
      {mode === 'home' ? <>
        <p className="eyebrow">ACCOUNT-FREE FILE TRANSFERS</p>
        <h1>Share a little.<br/><em>Anywhere.</em></h1>
        <p className="intro">Transfer text and small files between your devices using a temporary pairing code.</p>
        <div className="choices">
          <button disabled={!ready || busy} onClick={startSend} className="choice"><span className="symbol">↗</span><strong>Send</strong><small>Create a transfer code for another device</small></button>
          <button disabled={!ready || busy} onClick={() => setMode('receive')} className="choice"><span className="symbol">↙</span><strong>Receive</strong><small>Enter a code and connect to a sender</small></button>
        </div>
      </> : <section className="panel">
        <button className="back" onClick={reset}>← Back to home</button>
        <p className="eyebrow">{mode === 'send' ? 'SENDER DEVICE' : 'RECEIVER DEVICE'}</p>
        <h1>{mode === 'send' ? 'Send a package' : 'Receive a package'}</h1>
        {mode === 'receive' && !transfer && <form onSubmit={e => { e.preventDefault(); startReceive(); }}>
          <label htmlFor="pairing">Pairing code</label>
          <input id="pairing" value={pairingCode} onChange={e => setPairingCode(e.target.value.toUpperCase())} placeholder="A9" maxLength={8} autoComplete="off" required />
          <button className="primary" disabled={!ready || busy}>{busy ? 'Connecting...' : 'Connect devices'}</button>
        </form>}
        {mode === 'send' && !transfer && <p className="muted">Creating your transfer...</p>}
        {mode === 'send' && transfer?.code && <div className="codebox"><span>Share this code within 60 seconds</span><strong>{transfer.code}</strong><small>Use a separate browser profile on the other device</small></div>}
        {transfer && <div className="statusbox"><p className="eyebrow">TRANSFER STATUS</p>
          <h2>{transfer.status.replaceAll('_', ' ')}</h2>
          <p>Sender: <b>{transfer.senderConfirmed ? 'Confirmed' : 'Waiting'}</b></p>
          <p>Receiver: <b>{transfer.receiverConfirmed ? 'Confirmed' : 'Waiting'}</b></p>
          {canConfirm && <button className="primary" disabled={busy} onClick={confirm}>Confirm connection</button>}
          {mineConfirmed && transfer.status === 'WAITING_FOR_CONFIRMATION' && <p className="muted">Waiting for the other person to confirm...</p>}
          {transfer.status === 'TRANSFERRING' && <p className="success">✓ Both devices confirmed. The connection works! Package editor is next.</p>}
          {transfer.status === 'AVAILABLE' && <p className="success">✓ Package available.</p>}
          {transfer.status === 'EXPIRED' && <p className="muted">Code expired. Go back and create a new transfer.</p>}
        </div>}
      </section>}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
    <footer>Sendix · Temporary transfer codes · Local development prototype</footer>
  </div>;
}

export default App;
