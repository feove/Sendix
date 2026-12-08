#!/usr/bin/env python3
"""M17 UI refinements for Sendix. Checked source edits; leaves secrets untouched.

Targets the installed M17-v2 pattern code. All matching is validated before writes.
"""
from pathlib import Path
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[2]
patches = {}

def load(path):
    target = ROOT / path
    if not target.is_file():
        raise SystemExit(f'M17 UI: required file missing: {path}')
    return target.read_text(encoding='utf-8')

def replace_once(body, before, after, path):
    count = body.count(before)
    if count != 1:
        raise SystemExit(f'M17 UI: expected one match ({count} found) in {path}: {before[:100]!r}. No files modified.')
    return body.replace(before, after, 1)

def regex_once(body, pattern, substitute, path):
    result, count = re.subn(pattern, substitute, body, flags=re.S)
    if count != 1:
        raise SystemExit(f'M17 UI: expected one regex match ({count} found) in {path}: {pattern[:100]!r}. No files modified.')
    return result

app = 'frontend/src/App.tsx'
src = load(app)
if 'deviceInfoOpen' in src and 'wrongPatternFlash' in src:
    raise SystemExit('M17 UI: update already installed. Nothing to change.')
src = replace_once(src, "import { useEffect, useState, type ChangeEvent } from 'react';",
                   "import { useEffect, useRef, useState, type ChangeEvent } from 'react';", app)
src = replace_once(src, '  const [texts, setTexts] = useState<string[]>([\'\']);',
                   '  const [texts, setTexts] = useState<string[]>([]);', app)
src = replace_once(src, "    setTexts(['']);", "    setTexts([]);", app)
src = replace_once(src, '  const [receiverPattern, setReceiverPattern] = useState<number[]>([]);', '''  const [receiverPattern, setReceiverPattern] = useState<number[]>([]);
  const [deviceInfoOpen, setDeviceInfoOpen] = useState(false);
  const [wrongPatternFlash, setWrongPatternFlash] = useState(false);
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);''', app)
src = replace_once(src, '  function clearTransfer() {\n    setTransfer(null);', '''  function clearTransfer() {
    if (retryTimerRef.current !== null) {
      window.clearTimeout(retryTimerRef.current);
      retryTimerRef.current = null;
    }
    setWrongPatternFlash(false);
    setDeviceInfoOpen(false);
    setTransfer(null);''', app)
src = replace_once(src, '''  function goHome() { clearTransfer(); setMode('home'); window.scrollTo({ top: 0, behavior: 'smooth' }); }''', '''  // Clear delayed retry actions when the page unmounts.
  useEffect(() => () => {
    if (retryTimerRef.current !== null) window.clearTimeout(retryTimerRef.current);
  }, []);

  function goHome() { clearTransfer(); setMode('home'); window.scrollTo({ top: 0, behavior: 'smooth' }); }''', app)
src = replace_once(src, '''  function startTransfer() {
    if (!isValidPattern(senderPattern))''', '''  function startTransfer() {
    // Never retry an expired transfer. Reset it first; the local package draft stays intact.
    if (codeExpired) return;
    if (!isValidPattern(senderPattern))''', app)
src = regex_once(src, r'  function pair\(\) \{\n[\s\S]*?\n  \}\n\n  function confirm\(\)', '''  function pair() {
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
          }, 1400);
          return;
        }
        throw e; // 429 rate limiting and network errors must still be displayed.
      }
      setWrongPatternFlash(false);
      setTransfer(await getTransfer(result.transferId));
      window.scrollTo({ top: 0, behavior: 'smooth' });
      setDevices(await publishDevice(result.transferId, detectDevice('')));
    });
  }

  function confirm()''', app)
# A CSS-drawn minus is geometrically centered regardless of font glyph metrics.
count = src.count('>−</button>')
if count != 2:
    raise SystemExit(f'M17 UI: expected two remove-minus controls; found {count}. No files modified.')
src = src.replace('>−</button>', '><span className="removeMinusGlyph" aria-hidden="true"/></button>')
src = replace_once(src, '''  function ownDevice() {
    return <section className="surface deviceSettings">''', '''  function ownDevice() {
    if (!deviceInfoOpen) return null;
    return <section id="sendix-device-details" className="surface deviceSettings">''', app)
src = replace_once(src, '''        <div className="panelHeading">
          <h1 className="panelTitle">{t(isSender ? 'sendTitle' : 'receiveTitle')}</h1>
        </div>''', '''        <div className="panelHeading">
          <h1 className="panelTitle">{t(isSender ? 'sendTitle' : 'receiveTitle')}</h1>
          <button type="button" className={`panelInfoButton ${deviceInfoOpen ? 'panelInfoButtonOpen' : ''}`}
            aria-expanded={deviceInfoOpen} aria-controls="sendix-device-details"
            onClick={() => setDeviceInfoOpen(open => !open)}>
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
              strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <circle cx="12" cy="12" r="9"/><path d="M12 11v5"/><path d="M12 7.5h.01"/>
            </svg>
            {t('deviceInformation')}
          </button>
        </div>''', app)
src = replace_once(src, '''            {!codeExpired ? <>
              <PatternGrid value={senderPattern} onChange={() => {}} disabled label={t('patternLabel')}/>
              <p className="muted codeHint">{t('patternValid', remaining)}</p>
            </> : <>
              <p className="expiredMessage">{t('pairingExpired')}</p>
              <p className="muted caption">{t('newCodeHint')}</p>
            </>}''', '''            {!codeExpired ? <>
              <PatternGrid value={senderPattern} onChange={() => {}} disabled label={t('patternLabel')}/>
              <p className="muted codeHint">{t('patternValid', remaining)}</p>
            </> : <>
              <p className="expiredMessage" role="status">{t('pairingExpired')}</p>
              <p className="muted caption">{t('newCodeHint')}</p>
              <div className="patternActions">
                <button type="button" className="outlineButton" onClick={clearTransfer}>{t('clearPattern')}</button>
                <button type="button" className="primary" disabled>{t('confirmPattern')}</button>
              </div>
            </>}''', app)
src = replace_once(src, '''          <PatternGrid value={receiverPattern} onChange={setReceiverPattern}
            disabled={busy} label={t('enterPattern')}/>''', '''          <PatternGrid value={receiverPattern} onChange={path => { setReceiverPattern(path); setError(''); }}
            disabled={busy || wrongPatternFlash} invalid={wrongPatternFlash} label={t('enterPattern')}/>''', app)
src = replace_once(src, '''              disabled={busy || receiverPattern.length === 0}>{t('clearPattern')}</button>
            <button type="submit" className="primary" disabled={busy || !ready || !isValidPattern(receiverPattern)}>''', '''              disabled={busy || wrongPatternFlash || receiverPattern.length === 0}>{t('clearPattern')}</button>
            <button type="submit" className="primary" disabled={busy || wrongPatternFlash || !ready || !isValidPattern(receiverPattern)}>''', app)
src = replace_once(src, '''          <p className={`patternStatus ${isValidPattern(receiverPattern) ? 'patternStatusValid' : ''}`}>
            {t('patternCount', receiverPattern.length)}
          </p>''', '''          {wrongPatternFlash && <p className="patternError" role="alert">{t('wrongPattern')}</p>}
          <p className={`patternStatus ${isValidPattern(receiverPattern) && !wrongPatternFlash ? 'patternStatusValid' : ''}`}>
            {t('patternCount', receiverPattern.length)}
          </p>''', app)
src = replace_once(src, "        {isSender && (!transfer || codeExpired || transfer.status === 'CANCELLED') &&",
                   "        {isSender && (!transfer || transfer.status === 'CANCELLED') &&", app)
src = replace_once(src, '''            <p className="patternHelp">{t('patternHelp')}</p>
            <PatternGrid value={senderPattern} onChange={setSenderPattern}''', '''            <p className="patternHelp">{t('patternHelp')}</p>
            <p className="patternOrderHint">{t('patternOrderHint')}</p>
            <PatternGrid value={senderPattern} onChange={setSenderPattern}''', app)
src = replace_once(src, '''          {isSender && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') && <div className="singleDevice">''', '''          {deviceInfoOpen && isSender && (transfer.status === 'WAITING_FOR_RECEIVER' || transfer.status === 'EXPIRED') && <div id="sendix-device-details" className="singleDevice">''', app)
src = replace_once(src, '''          {connected && <>
            <div className="deviceGrid">''', '''          {connected && deviceInfoOpen && <>
            <div id="sendix-device-details" className="deviceGrid">''', app)
patches[app] = src

# Add only new language strings and adjust wrong-pattern copy.
i18n = 'frontend/src/i18n.ts'
src = load(i18n)
src = replace_once(src,
    "    yourDevice: 'YOUR DEVICE', detected: 'Detected information',",
    "    deviceInformation: 'Information', patternOrderHint: 'Colored dots are numbered in order (1 = start).',\n    yourDevice: 'YOUR DEVICE', detected: 'Detected information',", i18n)
src = replace_once(src,
    "    yourDevice: 'TON APPAREIL', detected: 'Informations détectées',",
    "    deviceInformation: 'Informations', patternOrderHint: 'Les points colorés sont numérotés dans l’ordre (1 = départ).',\n    yourDevice: 'TON APPAREIL', detected: 'Informations détectées',", i18n)
src = replace_once(src,
    "    wrongPattern: 'Incorrect or expired pattern. Clear and try again.',",
    "    wrongPattern: 'Wrong draw — try again.',", i18n)
src = replace_once(src,
    "    wrongPattern: 'Motif incorrect ou expiré. Efface et réessaie.',",
    "    wrongPattern: 'Mauvais motif — réessaie.',", i18n)
patches[i18n] = src

css = 'frontend/src/App.css'
src = load(css)
if '/* M17 UI refinements */' in src:
    raise SystemExit('M17 UI: CSS already patched. Nothing to change.')
src += '''

/* M17 UI refinements — no changes to theme, navigation or main layout. */
.panelInfoButton {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 12px;
  min-height: 38px;
  margin-left: auto;
  border: 1px solid var(--border);
  border-radius: 10px;
  color: var(--text);
  background: var(--surface);
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
}
.panelInfoButton svg { width: 18px; height: 18px; flex: none; }
.panelInfoButton:hover, .panelInfoButtonOpen { color: var(--accent); border-color: var(--accent); }
.panelInfoButtonOpen { background: var(--surface-alt); }
.panelHeading .panelTitle { min-width: 0; }
/* Keep the panel toggle outside the navigation bar on mobile too. */
@media (max-width: 650px) {
  .panelHeading .panelTitle { flex: 1 1 170px; }
  .panelInfoButton { padding: 8px 9px; }
}
/* Draw the minus as a 2px CSS rule: precisely centered regardless of font metrics. */
.removeMinus {
  display: inline-grid;
  place-items: center;
  width: 29px;
  height: 29px;
  flex: 0 0 29px;
  min-width: 29px;
  padding: 0;
  font-size: 0;
  line-height: 0;
}
.removeMinusGlyph { display: block; width: 11px; height: 2px; border-radius: 3px; background: currentColor; }
.patternError {
  padding: 9px 15px;
  margin: 3px 0;
  border: 1px solid var(--danger);
  border-radius: 9px;
  background: var(--danger-surface);
  color: var(--danger);
  font-size: 14px;
  font-weight: 750;
  text-align: center;
}
.patternOrderHint { margin: 0; font-size: 12px; color: var(--muted); text-align: center; }
'''
patches[css] = src

# PatternGrid is M17-owned; change only the old SVG logic, leave the event handling untouched.
grid = 'frontend/src/PatternGrid.tsx'
src = load(grid)
src = replace_once(src,
    'const coordinates = Array.from({ length: 9 }, (_, index) => coordinate(index));', '''const coordinates = Array.from({ length: 9 }, (_, index) => coordinate(index));
// First dot is orange; each successive dot/segment has a distinct, numbered color.
const stepColors = ['#d97706', '#0d9488', '#0284c7', '#2563eb', '#6d28d9', '#a21caf', '#be185d', '#e11d48', '#0f766e'];''', grid)
src = replace_once(src,
    '''  disabled?: boolean;
  label?: string;''', '''  disabled?: boolean;
  invalid?: boolean;
  label?: string;''', grid)
src = replace_once(src,
    "export default function PatternGrid({ value, onChange, disabled = false, label = 'Pattern' }: {",
    "export default function PatternGrid({ value, onChange, disabled = false, invalid = false, label = 'Pattern' }: {", grid)
src = replace_once(src,
    "return <div className={`patternGridWrap ${disabled ? 'patternGridDisabled' : ''}`}>",
    "return <div className={`patternGridWrap ${disabled ? 'patternGridDisabled' : ''} ${invalid ? 'patternGridInvalid' : ''}`}>", grid)
src = replace_once(src,
    '''      <polyline points={line.map(point => `${point.x},${point.y}`).join(' ')}
        fill="none" className="patternTrace"/>''', '''      {line.slice(1).map((point, segment) => <line key={`segment-${segment}`}
        x1={line[segment].x} y1={line[segment].y} x2={point.x} y2={point.y}
        className="patternTrace" style={{ stroke: stepColors[segment + 1] }}/>) }''', grid)
src = replace_once(src, '''          <circle cx={point.x} cy={point.y} r={step >= 0 ? 12 : 9}
            className={`patternDot ${step >= 0 ? 'patternSelected' : ''}`}/>
          {step >= 0 && <circle cx={point.x} cy={point.y} r={3.6} className="patternDotCore"/>}''', '''          {step === 0 && <circle cx={point.x} cy={point.y} r={22}
            className="patternStartRing" style={{ stroke: stepColors[0] }}/>}
          <circle cx={point.x} cy={point.y} r={step >= 0 ? 15 : 9}
            className={`patternDot ${step >= 0 ? 'patternSelected' : ''}`}
            style={step >= 0 ? { fill: stepColors[step], stroke: stepColors[step] } : undefined}/>
          {step >= 0 && <text x={point.x} y={point.y} textAnchor="middle"
            dominantBaseline="central" className="patternStepNumber">{step + 1}</text>}''', grid)
patches[grid] = src

gridcss = 'frontend/src/PatternGrid.css'
src = load(gridcss)
src += '''
/* Colored drawing order, visible in light and dark themes. */
.patternStepNumber { fill:#fff; font-size:12px; font-weight:800; pointer-events:none; user-select:none; }
.patternStartRing { fill:none; stroke-width:2.8px; opacity:.9; pointer-events:none; }
.patternGridInvalid .patternTrace, .patternGridInvalid .patternTail { stroke:var(--danger) !important; }
.patternGridInvalid .patternDot.patternSelected { fill:var(--danger) !important; stroke:var(--danger) !important; }
.patternGridInvalid .patternStartRing { stroke:var(--danger) !important; }
'''
patches[gridcss] = src

# At this point every expected anchor has matched; write atomically per-file.
for relative, content in patches.items():
    dest = ROOT / relative
    fd, tmpname = tempfile.mkstemp(prefix='sendix-ui-', dir=dest.parent)
    try:
        os.fchmod(fd, dest.stat().st_mode & 0o777)
        with os.fdopen(fd, 'w', encoding='utf-8') as out:
            out.write(content)
        os.replace(tmpname, dest)
    finally:
        if os.path.exists(tmpname):
            os.unlink(tmpname)
    print('Updated:', relative)
print('SUCCESS: collapsible device information, optional text, smaller minus, expiry reset, wrong-draw retry, colored ordered dots.')
