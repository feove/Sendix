#!/usr/bin/env python3
"""Sendix M18: receiver copy action, successful gesture, reviewed auto-confirm and timer.

Applies a checked, all-or-nothing patch to the M17 polished React frontend.
No environment variables, credentials, database files, or backend code are changed.
"""
from pathlib import Path
import os
import tempfile

ROOT = Path(__file__).resolve().parents[2]
CHANGES = {}


def load(path):
    dest = ROOT / path
    if not dest.is_file():
        raise SystemExit(f"M18 installation stopped: missing {path}; no changes applied")
    return dest.read_text(encoding="utf8")


def once(text, old, new, path):
    count = text.count(old)
    if count != 1:
        raise SystemExit(f"M18 installation stopped: expected one anchor in {path}, found {count}: {old[:100]!r}. No changes applied")
    return text.replace(old, new, 1)


APP = 'frontend/src/App.tsx'
a = load(APP)
if 'm18-pairing-review-20261208' in a:
    print('M18 is already installed. No changes made.')
    raise SystemExit(0)

# The original code was provided as the M17 v3 version; refuse unknown variants.
for required in ('m17-pattern-ui-polish-v3', 'wrongPatternFlash', 'panelInfoButton', 'PatternGrid', 'WAITING_FOR_CONFIRMATION'):
    if required not in a:
        raise SystemExit(f'M18 installation stopped: M17 prerequisite {required!r} not found. No changes applied')

a = once(a,
'''function DeviceCard({ title, info, language }: { title: string; info: DeviceInfo | null; language: Language }) {''',
'''/** Visual 60-second countdown; the transfer expiry remains enforced by Spring Boot. */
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

function DeviceCard({ title, info, language }: { title: string; info: DeviceInfo | null; language: Language }) {''', APP)

a = once(a,
'''/* m17-pattern-ui-polish-v3 */''',
'''/* m17-pattern-ui-polish-v3 */
/* m18-pairing-review-20261208 */
const AUTO_CONFIRM_SECONDS = 8;''', APP)

a = once(a,
'''  const [wrongPatternFlash, setWrongPatternFlash] = useState(false);''',
'''  const [wrongPatternFlash, setWrongPatternFlash] = useState(false);
  const [correctPatternFlash, setCorrectPatternFlash] = useState(false);
  const [autoConfirmPaused, setAutoConfirmPaused] = useState(false);
  const [autoConfirmRemaining, setAutoConfirmRemaining] = useState(AUTO_CONFIRM_SECONDS);''', APP)

# Derive a single stable boolean so polling/re-rendering the transfer does not restart the countdown.
a = once(a,
'''  const connected = transfer && ['WAITING_FOR_CONFIRMATION', 'TRANSFERRING', 'AVAILABLE'].includes(transfer.status);''',
'''  const connected = transfer && ['WAITING_FOR_CONFIRMATION', 'TRANSFERRING', 'AVAILABLE'].includes(transfer.status);
  const canAutoConfirm = transfer?.status === 'WAITING_FOR_CONFIRMATION'
    && !mineConfirmed && !autoConfirmPaused && Boolean(devices.sender && devices.receiver);''', APP)

# Run the timer only after both devices have published metadata; cancellation on every state transition.
a = once(a,
'''  function finish() {''',
'''  // Each side separately confirms only after a visible review period.
  useEffect(() => {
    if (!canAutoConfirm || !transfer?.id) return;
    const id = transfer.id;
    const started = Date.now();
    setAutoConfirmRemaining(AUTO_CONFIRM_SECONDS);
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

  function finish() {''', APP)

a = once(a,
'''    setWrongPatternFlash(false);
    setDeviceInfoOpen(false);''',
'''    setWrongPatternFlash(false);
    setCorrectPatternFlash(false);
    setAutoConfirmPaused(false);
    setAutoConfirmRemaining(AUTO_CONFIRM_SECONDS);
    setDeviceInfoOpen(false);''', APP)

a = once(a,
'''      setWrongPatternFlash(false);
      setTransfer(await getTransfer(result.transferId));''',
'''      setWrongPatternFlash(false);
      // Let the receiver see the successful green drawing for one second.
      setCorrectPatternFlash(true);
      await new Promise<void>(resolve => { window.setTimeout(resolve, 1000); });
      setCorrectPatternFlash(false);
      setTransfer(await getTransfer(result.transferId));''', APP)

# Sender preview clock and expired state: only a 'new pattern' action, never a disabled OK.
a = once(a,
'''            {!codeExpired ? <>
              <PatternGrid value={senderPattern} onChange={() => {}} disabled label={t('patternLabel')}/>
              <p className="muted codeHint">{t('patternValid', remaining)}</p>
            </> : <>
              <p className="expiredMessage" role="status">{t('pairingExpired')}</p>
              <p className="muted caption">{t('newCodeHint')}</p>
              <div className="patternActions">
                <button type="button" className="outlineButton" onClick={clearTransfer}>{t('clearPattern')}</button>
                <button type="button" className="primary" disabled>{t('confirmPattern')}</button>
              </div>
            </>}''',
'''            {!codeExpired ? <div className="patternPreviewRow">
              <PatternGrid value={senderPattern} onChange={() => {}} disabled label={t('patternLabel')}/>
              <PatternWatch seconds={remaining} label={t('secondsLeft', remaining)}/>
            </div> : <>
              <p className="expiredMessage" role="status">{t('pairingExpired')}</p>
              <p className="muted caption">{t('newCodeHint')}</p>
              <button type="button" className="primary" onClick={clearTransfer}>{t('makeNewPattern')}</button>
            </>}''', APP)

# Receiver feedback: success makes the stroke green and announces success, then changes page.
a = once(a,
'''          <PatternGrid value={receiverPattern} onChange={path => { setReceiverPattern(path); setError(''); }}
            disabled={busy || wrongPatternFlash} invalid={wrongPatternFlash} label={t('enterPattern')}/>''',
'''          <PatternGrid value={receiverPattern} onChange={path => { setReceiverPattern(path); setError(''); }}
            disabled={busy || wrongPatternFlash || correctPatternFlash}
            invalid={wrongPatternFlash} success={correctPatternFlash} label={t('enterPattern')}/>''', APP)

a = once(a,
'''          {wrongPatternFlash && <p className="patternError" role="alert">{t('wrongPattern')}</p>}
          <p className={`patternStatus ${isValidPattern(receiverPattern) && !wrongPatternFlash ? 'patternStatusValid' : ''}`}>''',
'''          {wrongPatternFlash && <p className="patternError" role="alert">{t('wrongPattern')}</p>}
          {correctPatternFlash && <p className="patternSuccess" role="status">{t('correctPattern')}</p>}
          <p className={`patternStatus ${isValidPattern(receiverPattern) && !wrongPatternFlash ? 'patternStatusValid' : ''}`}>''', APP)

# Clipboard icon aligned to the text label (top right) instead of a wide text button below.
a = once(a,
'''          {receivedTexts.map(item => <article key={item.id} className="receivedText">
            <p className="selectableText">{item.text}</p>
            <button className={`outlineButton ${feedback?.id === `text-${item.id}` ? 'pulseSuccess' : ''}`}
              onClick={() => void copy(item.text, `text-${item.id}`)}>
              {feedback?.id === `text-${item.id}` ? `✓ ${t('copied')}` : t('copyText')}
            </button>
          </article>)}''',
'''          {receivedTexts.map((item, index) => <article key={item.id} className="receivedText">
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
          </article>)}''', APP)

# Notice placed directly below panel title, outside the navbar. The button opens existing Information card.
a = once(a,
'''        </div>

        {isSender && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&''',
'''        </div>

        {transfer?.status === 'WAITING_FOR_CONFIRMATION' && <aside className="pairingReviewNotice" role="note">
          <span className="reviewNoticeIcon" aria-hidden="true">ⓘ</span>
          <div><strong>{t('pairingImportant')}</strong><span>{t('reviewDevicesWarning')}</span></div>
          <button type="button" className="reviewInfoLink" onClick={() => { setDeviceInfoOpen(true); setAutoConfirmPaused(true); }}>{t('deviceInformation')}</button>
        </aside>}

        {isSender && transfer && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') &&''', APP)

# Status panel replaces the approval action with 8s progress; user can pause to review and confirm manually.
a = once(a,
'''          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && <button className="primary confirmConnectionButton"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>{t('confirm')}</button>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && mineConfirmed && <p className="muted">{t('waitingOther')}</p>}''',
'''          {canAutoConfirm && <div className="autoConfirmPanel" role="status" aria-live="off">
            <div className="autoConfirmHeading"><span>{t('autoConfirming')}</span><strong>{autoConfirmRemaining}s</strong></div>
            <div className="autoConfirmBar" aria-hidden="true"><span style={{ width: `${100 * (AUTO_CONFIRM_SECONDS - autoConfirmRemaining) / AUTO_CONFIRM_SECONDS}%` }}/></div>
            <button type="button" className="autoConfirmPause" onClick={() => setAutoConfirmPaused(true)}>{t('pauseConfirmation')}</button>
          </div>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && !canAutoConfirm && <button className="primary confirmConnectionButton"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>{t('confirm')}</button>}
          {transfer.status === 'WAITING_FOR_CONFIRMATION' && mineConfirmed && <p className="muted">{t('waitingOther')}</p>}''', APP)

CHANGES[APP] = a

GRID = 'frontend/src/PatternGrid.tsx'
g = load(GRID)
g = once(g,
"export default function PatternGrid({ value, onChange, disabled = false, invalid = false, label = 'Pattern' }: {",
"export default function PatternGrid({ value, onChange, disabled = false, invalid = false, success = false, label = 'Pattern' }: {", GRID)
g = once(g,
'''  invalid?: boolean;
  label?: string;''',
'''  invalid?: boolean;
  success?: boolean;
  label?: string;''', GRID)
g = once(g,
"${invalid ? 'patternGridInvalid' : ''}`}",
"${invalid ? 'patternGridInvalid' : ''} ${success ? 'patternGridSuccess' : ''}`}", GRID)
CHANGES[GRID] = g

LOCALE = 'frontend/src/i18n.ts'
l = load(LOCALE)
l = once(l,
"deviceInformation: 'Information',",
"""deviceInformation: 'Information',
    pairingImportant: 'Important', reviewDevicesWarning: 'Check the sender and receiver information before connecting.',
    autoConfirming: 'Confirming connection automatically', pauseConfirmation: 'Pause and review',
    correctPattern: 'Correct pattern!', makeNewPattern: 'Make a new pattern', secondsLeft: '{0} seconds remaining',""", LOCALE)
l = once(l,
"deviceInformation: 'Informations',",
"""deviceInformation: 'Informations',
    pairingImportant: 'Important', reviewDevicesWarning: 'Vérifie les informations de l’expéditeur et du destinataire avant la connexion.',
    autoConfirming: 'Confirmation automatique de la connexion', pauseConfirmation: 'Mettre en pause et vérifier',
    correctPattern: 'Motif correct !', makeNewPattern: 'Créer un nouveau motif', secondsLeft: 'Encore {0} secondes',""", LOCALE)
CHANGES[LOCALE] = l

APP_CSS = 'frontend/src/App.css'
c = load(APP_CSS)
if '/* M18 UI - review and countdown */' in c:
    raise SystemExit('M18 installation stopped: CSS already patched, sources inconsistent. No changes applied')
c += '''

/* M18 UI - review and countdown */
.receivedTextHeader { display:flex; align-items:center; justify-content:space-between; gap:12px; margin-bottom:8px; }
.receivedTextLabel { color:var(--muted); font-size:.8rem; font-weight:750; letter-spacing:.02em; }
.copyIconButton { appearance:none; border:0; background:transparent; color:var(--muted); cursor:pointer; display:inline-grid;
  place-items:center; width:34px; height:34px; border-radius:9px; flex:none; padding:7px; transition:background-color .15s, color .15s; }
.copyIconButton svg { width:19px; height:19px; }
.copyIconButton:hover, .copyIconButton:focus-visible { background:var(--surface-alt); color:var(--text); }
.copyIconButton.copied { color:var(--success); }
.copyIconButton:focus-visible { outline:2px solid var(--focus); outline-offset:2px; }
.patternPreviewRow { width:100%; display:flex; align-items:center; justify-content:center; gap:16px; flex-wrap:wrap; }
.patternPreviewRow .patternGridWrap { margin:0; width:min(100%,230px); }
.patternWatch { position:relative; width:104px; height:104px; display:grid; place-items:center; flex:0 0 104px; }
.patternWatchSvg { width:100%; height:100%; transform:rotate(0deg); }
.patternWatchTrack, .patternWatchFill { fill:none; stroke-width:6; }
.patternWatchTrack { stroke:var(--border); }
.patternWatchFill { stroke:var(--primary); stroke-linecap:round; transition:stroke-dashoffset .7s linear; }
.patternWatchFace { position:absolute; display:flex; align-items:baseline; justify-content:center; gap:2px; font-variant-numeric:tabular-nums; }
.patternWatchFace strong { font-size:30px; font-weight:800; letter-spacing:-.06em; color:var(--text); }
.patternWatchFace span { font-size:13px; font-weight:650; color:var(--muted); }
.pairingReviewNotice { display:flex; align-items:center; gap:10px; flex-wrap:wrap; padding:11px 13px; margin:0 0 14px;
  border:1px solid var(--border); background:var(--surface-alt); border-radius:12px; }
.reviewNoticeIcon { font-size:21px; color:var(--primary); flex:0 0 auto; }
.pairingReviewNotice > div { flex:1 1 200px; display:flex; flex-direction:column; gap:2px; }
.pairingReviewNotice strong { color:var(--text); font-size:12px; }
.pairingReviewNotice span:not(.reviewNoticeIcon) { color:var(--muted); font-size:12px; line-height:1.4; }
.reviewInfoLink { appearance:none; border:1px solid var(--border); background:var(--surface); padding:7px 10px; border-radius:9px;
  cursor:pointer; color:var(--text); font-size:12px; font-weight:700; }
.reviewInfoLink:hover { color:var(--primary); border-color:var(--primary); }
.autoConfirmPanel { display:flex; flex-direction:column; gap:8px; margin-top:22px; padding:12px 13px;
  border-radius:12px; border:1px solid var(--border); background:var(--surface-alt); }
.autoConfirmHeading { display:flex; gap:10px; align-items:center; justify-content:space-between; color:var(--text); font-size:13px; }
.autoConfirmHeading strong { font-variant-numeric:tabular-nums; }
.autoConfirmBar { height:6px; border-radius:999px; overflow:hidden; background:var(--border); }
.autoConfirmBar > span { display:block; height:100%; border-radius:inherit; background:var(--primary); transition:width .2s linear; }
.autoConfirmPause { align-self:flex-start; appearance:none; background:transparent; border:0; padding:2px 0; color:var(--muted);
  font-size:12px; text-decoration:underline; cursor:pointer; }
.autoConfirmPause:hover { color:var(--text); }
@media (max-width:410px) {
  .patternWatch { width:86px; height:86px; flex-basis:86px; }
  .patternWatchFace strong { font-size:26px; }
  .patternPreviewRow { gap:10px; }
  .patternPreviewRow .patternGridWrap { width:min(100%,220px); }
}
'''
CHANGES[APP_CSS] = c

GRID_CSS = 'frontend/src/PatternGrid.css'
c = load(GRID_CSS)
if '/* M18 successful gesture highlight */' in c:
    raise SystemExit('M18 installation stopped: grid CSS already patched, sources inconsistent. No changes applied')
c += '''

/* M18 successful gesture highlight, overriding per-segment color styles. */
.patternGridSuccess { border-color:var(--success); }
.patternGridSuccess .patternTrace,
.patternGridSuccess .patternTail { stroke:var(--success) !important; }
.patternGridSuccess .patternSelected { fill:var(--success) !important; stroke:var(--success) !important; }
.patternGridSuccess .patternStartRing { stroke:var(--success) !important; }
.patternSuccess { color:var(--success); font-weight:800; font-size:14px; margin:3px 0; text-align:center; }
'''
CHANGES[GRID_CSS] = c

TEST = 'scripts/tests/test_ui_refinements.sh'
t = load(TEST)
old_test_line = next((line for line in t.splitlines(keepends=True) if "'expired sender has reset and disabled OK'" in line), None)
if old_test_line is None:
    raise SystemExit('M18 installation stopped: expected M17 expiry test not found. No changes applied')
new_test_line = " 'expired sender offers new pattern without OK': 'onClick={clearTransfer}' in app and 'makeNewPattern' in app and 'className=\"primary\" disabled>' not in app and \"if (codeExpired) return;\" in app,\n"
# Convert the new test to valid Python syntax; preserve the test dictionary indentation.
new_test_line = ' '+repr('expired sender offers new pattern without OK')+': '+    '\'onClick={clearTransfer}\' in app and \'makeNewPattern\' in app and \'className="primary" disabled>\' not in app and "if (codeExpired) return;" in app,'+'\n'
t = once(t, old_test_line, new_test_line, TEST)
CHANGES[TEST] = t

# Preflight all files before any source is written.
for relative, contents in CHANGES.items():
    if not contents:
        raise SystemExit(f'M18 installation stopped: empty patched file {relative}')
for relative, contents in CHANGES.items():
    dest = ROOT / relative
    fd, tmp = tempfile.mkstemp(prefix='.sendix-m18-', dir=dest.parent)
    try:
        os.chmod(tmp, dest.stat().st_mode & 0o777)
        with os.fdopen(fd, 'w', encoding='utf8') as stream:
            stream.write(contents)
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    print(f'Updated: {relative}')
print('M18 UI installed: compact copy buttons, green success, 8-second auto-confirm review, pause, new pattern, circular countdown.')
