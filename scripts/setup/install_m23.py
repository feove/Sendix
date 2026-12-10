#!/usr/bin/env python3
"""Apply M23 on top of M22 without replacing unrelated work. Requires Git."""
from pathlib import Path
import subprocess

for name in ['frontend/src/scanResume.ts','frontend/src/snippetTitles.ts','scripts/tests/test_m23.cjs',
             'frontend/src/QrPairing.tsx','frontend/src/ReceivedImage.tsx']:
    if not Path(name).is_file():
        raise SystemExit('Extract the entire ZIP in the Sendix M22 repository root first. Missing '+name)

# Explicit unified diff. Each literal is one line, including its line ending.
PATCH = (
    '--- a/frontend/src/App.css\n'
    '+++ b/frontend/src/App.css\n'
    '@@ -731,10 +731,10 @@\n'
    ' .sendixHexValue { min-width:3.7ch; text-align:center; }\n'
    ' .sendixHexInput { max-width:4.4ch; text-align:center; padding:14px; border:1px solid var(--border); border-radius:12px; background:var(--surface); }\n'
    ' .sendixHexPanel { text-align:center; }\n'
    '-.autoConfirmPanel { position:relative; padding-right:100px; }\n'
    '-.autoConfirmPause { position:absolute; right:12px; top:50%; transform:translateY(-50%); background:var(--surface); padding:7px 12px; border:1px solid var(--border); border-radius:9px; text-decoration:none; color:var(--text); font-weight:700; }\n'
    '+.autoConfirmPanel { gap: 12px; }\n'
    '+.autoConfirmPause { position:static; align-self:flex-end; max-width:100%; white-space:normal; background:var(--surface); padding:8px 14px; border:1px solid var(--border); border-radius:9px; text-decoration:none; color:var(--text); font-weight:700; }\n'
    ' .autoConfirmPause:hover { border-color:var(--primary); }\n'
    '-@media (max-width:440px) { .sendixHexLayout { gap:12px; } .sendixHexPanel .patternWatch { width:75px; height:75px; } .autoConfirmPanel {padding-right:70px;} .autoConfirmPause {right:6px;padding:6px 8px;} }\n'
    '+@media (max-width:440px) { .sendixHexLayout { gap:12px; } .sendixHexPanel .patternWatch { width:75px; height:75px; } .autoConfirmPause {width:100%;} }\n'
    ' \n'
    ' /* sendix-m19-ui-polish: center the 2-digit code, with watch centered in right gutter. */\n'
    ' .sendixHexPanel .sendixHexLayout {\n'
    '@@ -812,3 +812,26 @@\n'
    ' @keyframes m20Bubble {0%{transform:translateY(10px) scale(.5);opacity:0}25%{opacity:.65}100%{transform:translateY(-45px) scale(1.4);opacity:0}}\n'
    ' @media(max-width:560px){.m20WizardSteps{gap:5px; font-size:11px; flex-wrap:wrap}.m20WizardSteps span:not(.m20WizardArrow){padding:7px 8px}.m20ContinueRow .primary{width:100%}.m20CodeFileIdentity{flex:1}}\n'
    ' @media(prefers-reduced-motion:reduce){.finishButton.m20Sending .m20UploadArrow,.m20SendBubbles i{animation:none!important}.m20SendBubbles{display:none}}\n'
    '+\n'
    '+.tipLink { text-decoration: none; gap: 6px; font-size: 13px; }\n'
    '+.tipLink svg { color: #dc476e; fill: #ee4a7615; }\n'
    '+.tipLink:hover svg { fill: #ee4a7640; }\n'
    '+@media (max-width: 700px) {\n'
    '+  .tipLink span { display: none; }\n'
    '+  .tipLink { padding-inline: 8px; }\n'
    '+  .headerTools { gap: 5px; }\n'
    '+  .topbar { gap: 6px; padding-inline: 10px; }\n'
    '+  .headerTools .connection span { max-width: 78px; }\n'
    '+}\n'
    '+@media (max-width: 490px) {\n'
    '+  .headerTools .connection span { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }\n'
    '+  .headerTools .toolButton { min-width: 32px; height: 35px; padding: 5px 6px; }\n'
    '+  .headerTools .m20LocaleSelect { width: 64px; }\n'
    '+  .topbar .brand { font-size: 20px; gap: 5px; }\n'
    '+  .brand .brandBadge { width: 30px; height: 30px; }\n'
    '+}\n'
    '+@media (max-width: 345px) {\n'
    '+  .topbar { padding-inline: 7px; }\n'
    '+  .headerTools { gap: 3px; }\n'
    '+  .headerTools .m20LocaleSelect { width: 57px; }\n'
    '+}\n'
    '--- a/frontend/src/App.tsx\n'
    '+++ b/frontend/src/App.tsx\n'
    '@@ -3,7 +3,7 @@\n'
    '   ApiError, completePackage, confirmTransfer, createTransfer, detectDevice, downloadAllFiles, downloadFile,\n'
    '   ensureSession, getDevices, getFiles, getTexts, getCodes, getTransfer, pairTransfer, verifyShortCode,\n'
    '   publishDevice, uploadFile, uploadTexts, uploadCodes, validateSelectedFiles,\n'
    '-  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer, type CodeItem, type CodeSnippetDraft,\n'
    '+  type Attachment, type DeviceInfo, type DevicePair, type TextItem, type Transfer, type CodeItem,\n'
    " } from './api';\n"
    " import { copyText } from './clipboard';\n"
    " import { translate, type Language } from './i18n';\n"
    '@@ -11,11 +11,13 @@\n'
    " import { qrText } from './qrText';\n"
    " import { QrIcon, Scanner, Ticket } from './QrPairing';\n"
    " import PatternGrid from './PatternGrid';\n"
    "-import CodeSnippetEditor, { CodePreview, snippetName } from './CodeSnippet';\n"
    "+import CodeSnippetEditor, { CodePreview } from './CodeSnippet';\n"
    " import { preflightImages } from './imagePreflight';\n"
    " import { encodePattern, isValidPattern } from './pattern';\n"
    " import ReceivedImage from './ReceivedImage';\n"
    " import { isPreviewImage } from './api';\n"
    "+import { snippetName, newDraft, resolveTitle, toSubmission, type Draft } from './snippetTitles';\n"
    "+import { previousScan, rememberScan } from './scanResume';\n"
    " import './App.css';\n"
    ' \n'
    " type Mode = 'home' | 'send' | 'receive';\n"
    '@@ -88,12 +90,13 @@\n'
    "   const [theme, setTheme] = useState<Theme>(() => readPreference<Theme>('sendix-theme', ['light', 'dark'], 'light'));\n"
    '   const t = (key: string, ...args: (number | string)[]) => translate(language, key, ...args);\n'
    '   const q = qrText[language];\n'
    "-  const [method, setMethod] = useState<'choose' | 'pattern' | 'scan'>('choose');\n"
    '+  const [resume] = useState(previousScan);\n'
    "+  const [method, setMethod] = useState<'choose' | 'pattern' | 'scan'>(resume === 'active' ? 'scan' : 'choose');\n"
    "   const [ticket, setTicket] = useState('');\n"
    "-  const [qrMessage, setQrMessage] = useState<'timeout' | 'rejected' | null>(null);\n"
    "+  const [qrMessage, setQrMessage] = useState<'timeout' | 'rejected' | null>(resume === 'expired' ? 'timeout' : null);\n"
    '   const [deviceRetry, setDeviceRetry] = useState(false);\n'
    '   const qrEpoch = useRef(0);\n'
    "-  const [mode, setMode] = useState<Mode>('home');\n"
    "+  const [mode, setMode] = useState<Mode>(resume ? 'receive' : 'home');\n"
    "   const [sendStep, setSendStep] = useState<'prepare' | 'verify'>('prepare');\n"
    '   const [sendAnimation, setSendAnimation] = useState(false);\n'
    '   const [ready, setReady] = useState(false);\n'
    '@@ -108,7 +111,21 @@\n'
    '   const [autoConfirmRemaining, setAutoConfirmRemaining] = useState(AUTO_CONFIRM_SECONDS);\n'
    '   const retryTimerRef = useRef<number | null>(null)\n'
    '   const [texts, setTexts] = useState<string[]>([]);\n'
    '-  const [codes, setCodes] = useState<CodeSnippetDraft[]>([]);\n'
    '+  const [codes, setCodes] = useState<Draft[]>([]);\n'
    '+  const scriptNumber = useRef(0);\n'
    '+  useEffect(() => {\n'
    '+    const next = Math.min(...codes.filter(item => item.due).map(item => item.due));\n'
    '+    if (!Number.isFinite(next)) return;\n'
    '+    const timer = window.setTimeout(() => {\n'
    '+      const now = Date.now();\n'
    '+      setCodes(items => items.map(item => resolveTitle(item, now)));\n'
    '+    }, Math.max(0, next - Date.now()));\n'
    '+    return () => window.clearTimeout(timer);\n'
    '+  }, [codes]);\n'
    '+\n'
    '+  useEffect(() => {\n'
    "+    if (method !== 'scan') rememberScan(null);\n"
    '+  }, [method]);\n'
    "   const [hexInput, setHexInput] = useState('');\n"
    "   const [hexError, setHexError] = useState('');\n"
    '   const [files, setFiles] = useState<File[]>([]);\n'
    '@@ -149,12 +166,13 @@\n'
    '     return () => clearTimeout(timeout);\n'
    '   }, [feedback]);\n'
    ' \n'
    "+  const countingDown = transfer?.status === 'WAITING_FOR_RECEIVER'\n"
    "+    || (transfer?.status === 'WAITING_FOR_CONFIRMATION' && transfer.verificationRequired);\n"
    '   useEffect(() => {\n'
    "-    if (!transfer || !['WAITING_FOR_RECEIVER', 'WAITING_FOR_CONFIRMATION'].includes(transfer.status)\n"
    "-      || (transfer.status === 'WAITING_FOR_CONFIRMATION' && !transfer.verificationRequired)) return;\n"
    '+    if (!countingDown) return;\n'
    '     const timer = window.setInterval(() => setClock(Date.now()), 1000);\n'
    '     return () => clearInterval(timer);\n'
    '-  }, [mode, transfer?.id, transfer?.status, transfer?.verificationRequired]);\n'
    '+  }, [countingDown, transfer?.id]);\n'
    ' \n'
    '   // Poll only while pairing/confirming/uploading. No more endless polling after AVAILABLE.\n'
    '   useEffect(() => {\n'
    '@@ -217,7 +235,7 @@\n'
    "         } else { setError(e instanceof Error ? e.message : 'Unable to load package'); }\n"
    '       });\n'
    '     return () => { active = false; };\n'
    '-  }, [mode, transfer?.id, transfer?.status, loadedId]);\n'
    '+  }, [mode, transfer, loadedId]);\n'
    ' \n'
    '   async function run(action: () => Promise<void>) {\n'
    '     setBusy(true);\n'
    '@@ -268,6 +286,7 @@\n'
    "     setSendStep('prepare');\n"
    '     setTexts([]);\n'
    '     setCodes([]);\n'
    '+    scriptNumber.current = 0;\n'
    '     setFiles([]);\n'
    '     setFileInputKey(value => value + 1);\n'
    "     setMode('send');\n"
    '@@ -451,7 +470,6 @@\n'
    '     if (!canAutoConfirm || !transfer?.id) return;\n'
    '     const id = transfer.id;\n'
    '     const started = Date.now();\n'
    '-    setAutoConfirmRemaining(AUTO_CONFIRM_SECONDS);\n'
    '     const ticker = window.setInterval(() => {\n'
    '       const elapsed = Math.floor((Date.now() - started) / 1000);\n'
    '       setAutoConfirmRemaining(Math.max(0, AUTO_CONFIRM_SECONDS - elapsed));\n'
    '@@ -480,7 +498,7 @@\n'
    '         }\n'
    '         if (nonemptyCodes.length) {\n'
    "           setProgress(t('uploadingCodes'));\n"
    '-          await uploadCodes(id, nonemptyCodes);\n'
    '+          await uploadCodes(id, nonemptyCodes.map(toSubmission));\n'
    '         }\n'
    '         for (const [index, file] of files.entries()) {\n'
    "           setProgress(t('uploadingFile', index + 1, files.length, file.name));\n"
    '@@ -488,7 +506,7 @@\n'
    '             await uploadFile(id, file);\n'
    '           } catch (uploadError) {\n'
    "             const detail = uploadError instanceof Error ? uploadError.message : 'Upload rejected';\n"
    '-            throw new Error(`${file.name}: ${detail}`);\n'
    '+            throw new Error(`${file.name}: ${detail}`, {cause: uploadError});\n'
    '           }\n'
    '         }\n'
    "         setProgress(t('finalizing'));\n"
    '@@ -499,7 +517,7 @@\n'
    "         setProgress('');\n"
    "         // A failed preflight hasn't uploaded anything yet, so avoid a misleading warning.\n"
    '         if (e instanceof Error && e.message.startsWith(\'The file "\')) throw e;\n'
    "-        throw new Error(`${t('uploadFailed')} ${e instanceof Error ? e.message : ''}`);\n"
    "+        throw new Error(`${t('uploadFailed')} ${e instanceof Error ? e.message : ''}`, {cause: e});\n"
    '       }\n'
    '     }).finally(() => setSendAnimation(false));\n'
    '   }\n'
    '@@ -547,7 +565,7 @@\n'
    "         <textarea value={value} maxLength={10000} placeholder={t('textPlaceholder')}\n"
    '           onChange={e => setTexts(previous => previous.map((text, i) => i === index ? e.target.value : text))} />\n'
    '       </div>)}\n'
    '-      {codes.map((draft,index) => <CodeSnippetEditor key={index} index={index} draft={draft} uiLanguage={language} disabled={busy}\n'
    '+      {codes.map((draft,index) => <CodeSnippetEditor key={draft.number} index={index} draft={draft} uiLanguage={language} disabled={busy}\n'
    '         onChange={next => setCodes(previous => previous.map((code,i)=>i===index?next:code))}\n'
    '         onRemove={() => setCodes(previous => previous.filter((_,i)=>i!==index))}/>)}\n'
    '       <div className="sendixEditorButtons">\n'
    '@@ -556,8 +574,13 @@\n'
    '           <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>{t(\'addText\')}\n'
    '         </button>\n'
    '         <button className="outlineButton" disabled={busy || codes.length >= MAX_CODES}\n'
    "-          onClick={() => setCodes(previous => [...previous, {title:'',language:'python',code:''}])}>\n"
    '-          <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true"><path d="m8 8-4 4 4 4m8-8 4 4-4 4m-4-11-4 14"/></svg>{t(\'addCode\')}\n'
    '+          onClick={() => {\n'
    '+            const draft = newDraft(++scriptNumber.current);\n'
    '+            setCodes(previous => [...previous, draft]);\n'
    '+          }}>\n'
    '+          <svg className="sendixInlineIcon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">\n'
    '+            <rect x="2" y="3" width="20" height="18" rx="4"/><path d="M2 8h20M6 5.5h.01M9 5.5h.01M9 12l-3 2.5L9 17m6-5 3 2.5-3 2.5M13 11.5l-2 6"/>\n'
    "+          </svg>{t('addCode')}\n"
    '         </button>\n'
    '       </div>\n'
    '     </section>\n'
    '@@ -586,7 +609,7 @@\n'
    '   return <div className="app" data-theme={theme}>\n'
    '     <header className="topbar">\n'
    '       <button className="brand" onClick={goHome} aria-label="Sendix home"><span className="brandBadge"><img src="/sendix-symbol.png" alt=""/></span>sendix<span>.</span></button>\n'
    '-      <nav className="headerTools" aria-label="Preferences">\n'
    '+      <nav className="headerTools" aria-label="Sendix">\n'
    '         <span className="connection"><i className={ready ? \'online\' : \'\'}/><span>{mode === \'receive\' ? t(\'receiverDevice\') : mode === \'send\' ? t(\'senderDevice\') : ready ? t(\'connected\') : t(\'connecting\')}</span></span>\n'
    '         <button className="toolButton" onClick={() => setTheme(previous => previous === \'light\' ? \'dark\' : \'light\')}\n'
    "           title={theme === 'light' ? t('dark') : t('light')} aria-label={theme === 'light' ? t('dark') : t('light')}>\n"
    '@@ -598,6 +621,13 @@\n'
    '           <option value="en">EN</option><option value="fr">FR</option>\n'
    '           <option value="zh-CN">中文</option>\n'
    '         </select>\n'
    '+        <a className="toolButton tipLink" href="https://paypal.me/feove31" target="_blank"\n'
    '+          rel="noopener noreferrer" title={t(\'tipHint\')} aria-label={t(\'tipHint\')}>\n'
    '+          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.9" strokeLinejoin="round" aria-hidden="true">\n'
    '+            <path d="M12 21 3.6 12.6C-2 6.6 6.6-.8 12 5.5 17.4-.8 26 6.6 20.4 12.6Z"/>\n'
    '+          </svg>\n'
    "+          <span>{t('tip')}</span>\n"
    '+        </a>\n'
    '         <a className="toolButton githubLink" href="https://github.com/feove/Sendix"\n'
    '           target="_blank" rel="noopener noreferrer" title="Sendix on GitHub" aria-label="Sendix repository on GitHub (opens in a new tab)">\n'
    '           <svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true">\n'
    '@@ -659,6 +689,7 @@\n'
    "           <div><strong>{t('pairingImportant')}</strong><span>{t('reviewDevicesWarning')}</span></div>\n"
    '         </aside>}\n'
    ' \n'
    '+        {!isSender && !transfer && method === \'scan\' && !ready && <p role="status">{error || q.connecting}</p>}\n'
    '         {qrMessage && <p role="status" className="muted">{q[qrMessage]}</p>}\n'
    '         {deviceRetry && transfer && <div className="surface qrMethods" role="alert">\n'
    '           {q.device}\n'
    '@@ -668,10 +699,10 @@\n'
    '         {!isSender && !transfer && method === \'choose\' && <div className="surface qrMethods">\n'
    '           {busy ? <p role="status">{q.connecting}</p> : <>\n'
    '             <button className="outlineButton" disabled={!ready} onClick={() => { setQrMessage(null); setMethod(\'pattern\'); }}>{q.pattern}</button>\n'
    '-            <button className="primary qrButton" disabled={!ready} onClick={() => { setQrMessage(null); setMethod(\'scan\'); }}><QrIcon/>{q.scan}</button>\n'
    '+            <button className="primary qrButton" disabled={!ready} onClick={() => { setQrMessage(null); rememberScan(Date.now() + 60000); setMethod(\'scan\'); }}><QrIcon/>{q.scan}</button>\n'
    '           </>}\n'
    '         </div>}\n'
    "-        {!isSender && !transfer && method === 'scan' && <Scanner language={language}\n"
    "+        {!isSender && !transfer && method === 'scan' && ready && <Scanner language={language}\n"
    "           onTicket={startQr} onTimeout={() => chooseMethod('timeout')} onCancel={() => chooseMethod()}\n"
    "           watch={s => <PatternWatch seconds={s} label={t('secondsLeft', s)}/>}/>}\n"
    '         {isSender && !transfer && sendStep === \'verify\' && <div className="qrOption">\n'
    '--- a/frontend/src/CodeSnippet.css\n'
    '+++ b/frontend/src/CodeSnippet.css\n'
    '@@ -35,3 +35,20 @@\n'
    ' .codeToken-string { color:#baf1c7; }\n'
    ' .codeToken-comment { color:#c2cfdf; }\n'
    ' .codeToken-number { color:#ffe0a0; }\n'
    '+\n'
    '+.sendixCodeOptions { align-items: end; }\n'
    '+.scriptTitle { overflow-wrap: anywhere; min-width: 0; }\n'
    '+.scriptTitleField { flex: 1 1 252px; min-width: 0; display: grid; gap: 6px; }\n'
    '+.scriptTitleField input { width: 100%; }\n'
    '+.scriptLabel, .titleActivity { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }\n'
    '+.scriptLabel { justify-content: space-between; font-size: 12px; font-weight: 650; color: var(--muted); }\n'
    '+.titleActivity { color: var(--accent); font-size: 11px; }\n'
    '+.titleActivity i { width: 12px; height: 12px; border: 2px solid var(--border); border-top-color: currentColor; border-radius: 50%; }\n'
    '+@media (prefers-reduced-motion: no-preference) {\n'
    '+  .titleActivity i { animation: suggestSpin .8s linear infinite; }\n'
    '+}\n'
    '+@keyframes suggestSpin { to { transform: rotate(360deg); } }\n'
    '+.sendixEditorButtons button:last-child .sendixInlineIcon { width: 19px; height: 19px; vertical-align: -4px; }\n'
    '+@media (max-width: 560px) {\n'
    '+  .sendixCodeOptions select { flex: 1 1 100%; }\n'
    '+}\n'
    '--- a/frontend/src/CodeSnippet.tsx\n'
    '+++ b/frontend/src/CodeSnippet.tsx\n'
    '@@ -1,13 +1,7 @@\n'
    " import { useId, useMemo, useState } from 'react';\n"
    "-import type { CodeSnippetDraft } from './api';\n"
    " import { translate, type Language } from './i18n';\n"
    "+import { CODE_LANGUAGES, changeCode, chooseLanguage, toSubmission, type Draft } from './snippetTitles';\n"
    " import './CodeSnippet.css';\n"
    '-\n'
    "-export const CODE_LANGUAGES = ['python', 'java', 'bash', 'javascript', 'typescript', 'json', 'html', 'css', 'sql', 'text'] as const;\n"
    '-\n'
    '-export function snippetName(item: CodeSnippetDraft, index: number): string {\n'
    '-  return item.title.trim() || `${item.language}-script-${index + 1}`;\n'
    '-}\n'
    ' \n'
    ' /** Intentionally renders React text nodes (not HTML), preventing pasted scripts executing. */\n'
    ' function coloredLine(line: string, language: string) {\n'
    '@@ -59,31 +53,41 @@\n'
    ' }\n'
    ' \n'
    " export default function CodeSnippetEditor({draft, index, onChange, onRemove, disabled, uiLanguage = 'en'}: {\n"
    '-  draft: CodeSnippetDraft;\n'
    '+  draft: Draft;\n'
    '   index: number;\n'
    '-  onChange: (next: CodeSnippetDraft) => void;\n'
    '+  onChange: (next: Draft) => void;\n'
    '   onRemove: () => void;\n'
    '   disabled: boolean;\n'
    '   uiLanguage?: Language;\n'
    ' }) {\n'
    '   return <div className="sendixCodeEditor">\n'
    '-    <div className="itemHeading"><strong>{snippetName(draft, index)}</strong>\n'
    '+    <div className="itemHeading"><strong className="scriptTitle">{draft.title.trim() || \'script-\' + draft.number}</strong>\n'
    '       <button type="button" className="removeMinus" disabled={disabled} onClick={onRemove} aria-label={`${translate(uiLanguage, \'removeSnippet\')} ${index+1}`}>\n'
    '         <span className="removeMinusGlyph" aria-hidden="true"/>\n'
    '       </button>\n'
    '     </div>\n'
    '     <div className="sendixCodeOptions">\n'
    "-      <input aria-label={translate(uiLanguage, 'codeTitle')} maxLength={120} value={draft.title}\n"
    "-        placeholder={snippetName({...draft,title:''},index)} disabled={disabled}\n"
    '-        onChange={event=>onChange({...draft,title:event.target.value})}/>\n'
    '+      <label className="scriptTitleField">\n'
    '+        <span className="scriptLabel">{translate(uiLanguage, \'codeTitle\')}\n'
    '+          {draft.due > 0 && !draft.customTitle && <span className="titleActivity" role="status">\n'
    '+            <i aria-hidden="true"/>{translate(uiLanguage, \'suggesting\')}\n'
    '+          </span>}\n'
    '+        </span>\n'
    "+        <input aria-label={translate(uiLanguage, 'codeTitle')} maxLength={120} value={draft.title}\n"
    "+          placeholder={'script-' + draft.number} disabled={disabled}\n"
    '+          onChange={event => onChange({...draft, title: event.target.value, customTitle: true})}\n'
    '+          onBlur={() => {\n'
    '+            if (!draft.title.trim()) onChange({...draft, customTitle: false, title: toSubmission({...draft, due: 0}).title});\n'
    '+          }}/>\n'
    '+      </label>\n'
    "       <select aria-label={translate(uiLanguage, 'codeLanguage')} value={draft.language} disabled={disabled}\n"
    '-        onChange={event=>onChange({...draft,language:event.target.value})}>\n'
    '+        onChange={event=>onChange(chooseLanguage(draft, event.target.value))}>\n'
    '         {CODE_LANGUAGES.map(language=><option key={language} value={language}>{language}</option>)}\n'
    '       </select>\n'
    '     </div>\n'
    '     <textarea className="sendixCodeTextarea" aria-label={`${translate(uiLanguage, \'codeSource\')} ${index + 1}`} value={draft.code}\n'
    "       placeholder={translate(uiLanguage, 'codePlaceholder')} maxLength={10000} spellCheck={false} disabled={disabled}\n"
    '-      onChange={event=>onChange({...draft,code:event.target.value})}/>\n'
    '+      onChange={event=>onChange(changeCode(draft, event.target.value, Date.now()))}/>\n'
    '     {draft.code && <CodePreview source={draft.code} language={draft.language} uiLanguage={uiLanguage}/>}\n'
    '   </div>;\n'
    ' }\n'
    '--- a/frontend/src/QrPairing.css\n'
    '+++ b/frontend/src/QrPairing.css\n'
    '@@ -15,3 +15,8 @@\n'
    ' @keyframes scanQr { from { top: 6%; } to { top: 94%; } }\n'
    ' .qrPanel .patternWatch { width: 84px; height: 84px; flex-basis: 84px; }\n'
    ' .qrPanel .patternWatchFace strong { font-size: 24px; }\n'
    '+\n'
    '+.scanWindow[hidden] { display: none; }\n'
    '+.qrPhotoActions { display: flex; flex-wrap: wrap; gap: 10px; justify-content: center; }\n'
    '+.qrPhotoActions button { min-height: 44px; }\n'
    '+.scanWindow.scanPending { position: absolute; pointer-events: none; width: 1px; height: 1px; opacity: 0; }\n'
    '--- a/frontend/src/QrPairing.tsx\n'
    '+++ b/frontend/src/QrPairing.tsx\n'
    '@@ -3,6 +3,7 @@\n'
    " import type { Language } from './i18n';\n"
    " import './QrPairing.css';\n"
    ' \n'
    "+import { scanEnd } from './scanResume';\n"
    " import { qrText } from './qrText';\n"
    ' \n'
    ' export function QrIcon() {\n'
    '@@ -32,15 +33,19 @@\n'
    '   const video = useRef<HTMLVideoElement>(null);\n'
    '   const photo = useRef<HTMLInputElement>(null);\n'
    '   const [seconds, setSeconds] = useState(60);\n'
    '-  const [fallback, setFallback] = useState(false);\n'
    "+  const canStream = window.isSecureContext && typeof navigator.mediaDevices?.getUserMedia === 'function';\n"
    '+  const [fallback, setFallback] = useState(!canStream);\n'
    '   const [invalid, setInvalid] = useState(false);\n'
    '+  const [playing, setPlaying] = useState(false);\n'
    '+  const [reading, setReading] = useState(false);\n'
    '+  const library = useRef<HTMLInputElement>(null);\n'
    '   const accept = useEffectEvent(onTicket);\n'
    '   const expire = useEffectEvent(onTimeout);\n'
    ' \n'
    '   useEffect(() => {\n'
    '-    const end = Date.now() + 60000;\n'
    '+    const end = scanEnd() || Date.now() + 60000;\n'
    '     const player = video.current!;\n'
    '-    const input = photo.current!;\n'
    '+    const inputs = [photo.current!, library.current!];\n'
    "     const canvas = document.createElement('canvas');\n"
    "     const ctx = canvas.getContext('2d', { willReadFrequently: true });\n"
    '     let stream: MediaStream | undefined;\n'
    '@@ -74,17 +79,25 @@\n'
    '       const read = await decoder;\n'
    '       if (!active()) return;\n'
    "       if (!ctx || !read) throw new Error('Decoder unavailable');\n"
    '-      const ratio = Math.min(1, (still ? 1400 : 720) / Math.max(width, height));\n'
    '-      canvas.width = Math.max(1, Math.round(width * ratio));\n'
    '-      canvas.height = Math.max(1, Math.round(height * ratio));\n'
    '-      ctx.drawImage(source, 0, 0, canvas.width, canvas.height);\n'
    '-      const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);\n'
    "-      const text = read(pixels.data, pixels.width, pixels.height, { inversionAttempts: 'dontInvert' })?.data;\n"
    "-      const match = /^sendix:v1:([A-Za-z0-9_-]{43})$/.exec(text ?? '');\n"
    '-      if (match && active()) {\n'
    '-        stop();\n'
    '-        accept(match[1]);\n'
    '-      } else if (still || text) setInvalid(true);\n'
    '+      // Try the complete photo, then the center at higher effective resolution.\n'
    '+      // Bound the canvas allocation even for multi-megapixel phone images.\n'
    '+      for (const crop of still ? [1, 0.68, 0.38] : [1]) {\n'
    '+        const w = width * crop, h = height * crop;\n'
    '+        const ratio = Math.min(1, (still ? 1280 : 800) / Math.max(w, h));\n'
    '+        canvas.width = Math.max(1, Math.round(w * ratio));\n'
    '+        canvas.height = Math.max(1, Math.round(h * ratio));\n'
    '+        ctx.drawImage(source, (width - w) / 2, (height - h) / 2, w, h, 0, 0, canvas.width, canvas.height);\n'
    '+        const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);\n'
    "+        const text = read(pixels.data, pixels.width, pixels.height, { inversionAttempts: 'dontInvert' })?.data;\n"
    "+        const match = /^sendix:v1:([A-Za-z0-9_-]{43})$/.exec(text ?? '');\n"
    '+        if (match && active()) {\n'
    '+          stop();\n'
    '+          accept(match[1]);\n'
    '+          return;\n'
    '+        }\n'
    '+        if (text && !still) setInvalid(true);\n'
    '+      }\n'
    '+      if (still && active()) setInvalid(true);\n'
    '     }\n'
    '     function unavailable() {\n'
    '       if (!active()) return;\n'
    '@@ -113,42 +126,74 @@\n'
    '         stream = camera;\n'
    '         player.srcObject = camera;\n'
    '         await player.play();\n'
    '-        if (active()) void scan();\n'
    '+        if (active()) { setPlaying(true); void scan(); }\n'
    '       } catch { unavailable(); }\n'
    '     }\n'
    '-    async function readPhoto() {\n'
    '+    async function readPhoto(event: Event) {\n'
    '+      const input = event.currentTarget as HTMLInputElement;\n'
    '       const file = input.files?.[0];\n'
    "       input.value = '';\n"
    '       if (!file || !active()) return;\n'
    '-      const url = URL.createObjectURL(file);\n'
    '+      setReading(true);\n'
    '+      setInvalid(false);\n'
    '       try {\n'
    '-        const image = new Image();\n'
    '-        image.src = url;\n'
    '-        await image.decode();\n'
    '-        if (active()) await decode(image, image.naturalWidth, image.naturalHeight, true);\n'
    "+        if (typeof createImageBitmap === 'function') {\n"
    "+          const bitmap = await createImageBitmap(file, { resizeWidth: 1600, resizeQuality: 'high' })\n"
    '+            .catch(() => null);\n'
    '+          if (bitmap) {\n'
    '+            try { if (active()) await decode(bitmap, bitmap.width, bitmap.height, true); }\n'
    '+            finally { bitmap.close(); }\n'
    '+            return;\n'
    '+          }\n'
    '+        }\n'
    '+        const url = URL.createObjectURL(file);\n'
    '+        try {\n'
    '+          const image = new Image();\n'
    '+          image.src = url;\n'
    '+          await image.decode();\n'
    '+          if (active()) await decode(image, image.naturalWidth, image.naturalHeight, true);\n'
    '+        } finally { URL.revokeObjectURL(url); }\n'
    '       } catch { if (active()) setInvalid(true); }\n'
    '-      finally { URL.revokeObjectURL(url); }\n'
    '-    }\n'
    "-    input.addEventListener('change', readPhoto);\n"
    '-    function leave() { if (!stopped) { stop(); expire(); } }\n'
    '+      finally { if (active()) setReading(false); }\n'
    '+    }\n'
    "+    inputs.forEach(input => input.addEventListener('change', readPhoto));\n"
    '+    // A native camera picker can temporarily hide a tab. Keep its deadline\n'
    '+    // and its input listeners alive so the returning photo can be processed.\n'
    '+    function leave() {\n'
    '+      if (!stopped && stream) {\n'
    '+        release();\n'
    '+        setPlaying(false);\n'
    '+        setFallback(true);\n'
    '+      }\n'
    '+    }\n'
    '+    function resume() { if (active()) setSeconds(Math.ceil((end - Date.now()) / 1000)); }\n'
    "     window.addEventListener('pagehide', leave);\n"
    '-    const startTimer = window.setTimeout(start, 0);\n'
    "+    window.addEventListener('pageshow', resume);\n"
    '+    const startTimer = canStream ? window.setTimeout(start, 0) : 0;\n'
    '     return () => {\n'
    '       window.clearTimeout(startTimer);\n'
    "-      input.removeEventListener('change', readPhoto);\n"
    "+      inputs.forEach(input => input.removeEventListener('change', readPhoto));\n"
    "       window.removeEventListener('pagehide', leave);\n"
    "+      window.removeEventListener('pageshow', resume);\n"
    '       stop();\n'
    '     };\n'
    '-  }, []);\n'
    '+  }, [canStream]);\n'
    ' \n'
    '   return <section className="surface qrPanel">\n'
    '-    <p className="patternHelp">{fallback ? label.blocked : label.point}</p>\n'
    '-    <div className="scanWindow" hidden={fallback}>\n'
    '+    <p className="patternHelp">{fallback ? label.blocked : playing ? label.point : label.opening}</p>\n'
    '+    <div className={playing ? "scanWindow" : "scanWindow scanPending"} hidden={fallback}>\n'
    '       <video ref={video} muted playsInline autoPlay aria-label={label.scan}/>\n'
    '       <div className="scanGuide" aria-hidden="true"><i/></div>\n'
    '     </div>\n'
    '     <input hidden ref={photo} type="file" accept="image/*" capture="environment"/>\n'
    '-    {fallback && <button className="primary qrButton" onClick={() => photo.current?.click()}><QrIcon/>{label.photo}</button>}\n'
    '+    <input hidden ref={library} type="file" accept="image/*"/>\n'
    '+    {fallback && <div className="qrPhotoActions">\n'
    '+      <button type="button" className="primary qrButton" disabled={reading} onClick={() => photo.current?.click()}>\n'
    '+        <QrIcon/>{label.photo}\n'
    '+      </button>\n'
    '+      <button type="button" className="outlineButton" disabled={reading} onClick={() => library.current?.click()}>{label.gallery}</button>\n'
    '+    </div>}\n'
    '+    {reading && <p role="status">{label.reading}</p>}\n'
    '     {invalid && <p role="status" className="muted">{label.invalid}</p>}\n'
    '     {watch(seconds)}\n'
    '     <button className="outlineButton" onClick={onCancel}>{label.back}</button>\n'
    '--- a/frontend/src/i18n.ts\n'
    '+++ b/frontend/src/i18n.ts\n'
    '@@ -17,7 +17,7 @@\n'
    "     continueVerification: 'Continue to verification', editPackage: 'Edit package',\n"
    "     wizardPrepare: '1 · Prepare package', wizardVerify: '2 · Verify connection',\n"
    "     draftSummary: 'Package to send', sendingPackage: 'Sending package…',\n"
    "-    hidePreview: 'Hide preview', showPreview: 'Show preview', codeTitle: 'Code title (optional)',\n"
    "+    hidePreview: 'Hide preview', showPreview: 'Show preview', codeTitle: 'Script title', suggesting: 'Suggesting a title…', tip: 'Tip', tipHint: 'Tip Feove on PayPal (opens in a new tab)',\n"
    "     codeLanguage: 'Code language', codeSource: 'Source code', codePlaceholder: 'Paste your code or shell commands…',\n"
    "     removeSnippet: 'Remove code snippet', codePreview: 'code preview',\n"
    "     send: 'Send', receive: 'Receive', homeIntro: 'Prepare a package, pair your devices, confirm who you are connecting to, and transfer.',\n"
    '@@ -89,7 +89,7 @@\n'
    "     continueVerification: 'Continuer vers la vérification', editPackage: 'Modifier le paquet',\n"
    "     wizardPrepare: '1 · Préparer', wizardVerify: '2 · Vérifier',\n"
    "     draftSummary: 'Contenu à envoyer', sendingPackage: 'Envoi en cours…',\n"
    "-    hidePreview: 'Masquer l’aperçu', showPreview: 'Afficher l’aperçu', codeTitle: 'Titre du code (facultatif)',\n"
    "+    hidePreview: 'Masquer l’aperçu', showPreview: 'Afficher l’aperçu', codeTitle: 'Titre du script', suggesting: 'Suggestion en cours…', tip: 'Soutenir', tipHint: 'Soutenir Feove sur PayPal (nouvel onglet)',\n"
    "     codeLanguage: 'Langage', codeSource: 'Code source', codePlaceholder: 'Colle ton code ou tes commandes…',\n"
    "     removeSnippet: 'Retirer le code', codePreview: 'aperçu du code',\n"
    "     send: 'Envoyer', receive: 'Recevoir', homeIntro: 'Prépare un paquet, associe tes appareils, vérifie la connexion, puis transfère.',\n"
    '@@ -289,7 +289,7 @@\n'
    '     sendingPackage: "正在发送内容…",\n'
    '     hidePreview: "隐藏预览",\n'
    '     showPreview: "显示预览",\n'
    '-    codeTitle: "代码标题（可选）",\n'
    "+    codeTitle: '脚本标题', suggesting: '正在生成标题…', tip: '打赏', tipHint: '通过 PayPal 打赏 Feove（新标签页）',\n"
    '     codeLanguage: "代码语言",\n'
    '     codeSource: "源代码",\n'
    '     codePlaceholder: "粘贴代码或终端命令…",\n'
    '--- a/frontend/src/qrText.ts\n'
    '+++ b/frontend/src/qrText.ts\n'
    '@@ -1,5 +1,6 @@\n'
    ' export const qrText = {\n'
    '   en: {\n'
    "+    opening: 'Opening camera…', gallery: 'Choose QR image', reading: 'Reading QR code…',\n"
    "     show: 'Display QR code', scan: 'Scan QR code', pattern: 'Use pattern', back: 'Choose another method',\n"
    "     point: 'Center the sender’s QR code in the frame.', offer: 'Scan with Sendix on the receiving phone.',\n"
    "     blocked: 'Live scanning needs HTTPS and camera permission. Take a photo of the QR code or use a pattern.',\n"
    '@@ -9,6 +10,7 @@\n'
    "     device: 'Could not share device details. Try again.', again: 'Retry',\n"
    '   },\n'
    '   fr: {\n'
    "+    opening: 'Ouverture de la caméra…', gallery: 'Choisir une image', reading: 'Lecture du QR code…',\n"
    "     show: 'Afficher le QR code', scan: 'Scanner un QR code', pattern: 'Utiliser un motif', back: 'Changer de méthode',\n"
    "     point: 'Centre le QR code de l’expéditeur dans le cadre.', offer: 'Scanne avec Sendix sur le téléphone qui reçoit le paquet.',\n"
    "     blocked: 'Le scan en direct nécessite HTTPS et l’accès à la caméra. Prends une photo du QR code ou utilise un motif.',\n"
    '@@ -18,6 +20,7 @@\n'
    "     device: 'Envoi des informations de l’appareil impossible.', again: 'Réessayer',\n"
    '   },\n'
    "   'zh-CN': {\n"
    "+    opening: '正在打开相机…', gallery: '选择二维码图片', reading: '正在识别二维码…',\n"
    "     show: '显示二维码', scan: '扫描二维码', pattern: '使用图案', back: '选择其他方式',\n"
    "     point: '将发送方的二维码对准扫描框。', offer: '请在接收手机上使用 Sendix 扫描。',\n"
    "     blocked: '实时扫描需要 HTTPS 和相机权限。请拍摄二维码或使用图案。', photo: '拍摄二维码',\n"
    '--- a/scripts/tests/test_m20_source.sh\n'
    '+++ b/scripts/tests/test_m20_source.sh\n'
    '@@ -28,14 +28,16 @@\n'
    '     (\'Chinese translations are present\', "\'zh-CN\': {" in i and "\'en\' | \'fr\' | \'zh-CN\'" in i),\n'
    '     (\'localized preview labels\', "translate(uiLanguage, expanded ? \'hidePreview\' : \'showPreview\')" in c),\n'
    "     ('code preview uses selected language', 'CodePreview source={item.code} language={item.language} uiLanguage={language}' in a),\n"
    "-    ('code editor uses selected language', 'CodeSnippetEditor key={index} index={index} draft={draft} uiLanguage={language}' in a),\n"
    "+    ('code editor uses selected language', 'CodeSnippetEditor key={draft.number} index={index} draft={draft} uiLanguage={language}' in a),\n"
    "     ('received code filename and clipboard icon', 'm20CodeFileName' in a and 'aria-label={t(\\'copyCodeSnippet\\')}' in a),\n"
    "     ('Information toggle preserved', 'panelInfoButton' in a),\n"
    "     ('attachments remain separate from editor', 'sendixAttachmentsCard' in a),\n"
    "     ('source formatting remains non-executable React text', 'coloredLine(line, language)' in c and 'dangerouslySetInnerHTML' not in c),\n"
    ' ]\n'
    "-for filename in ('sendix-home.png','sendix-editor.png','sendix-pattern.png','sendix-badge.png'):\n"
    "+for filename in ('sendix-home.png','sendix-editor.png','sendix-pattern.png'):\n"
    "     checks.append((f'README asset {filename}', (root/'docs/assets'/filename).is_file() and f'docs/assets/{filename}' in md))\n"
    "+logo = '.github/sendix_logo_readme.png'\n"
    "+checks.append(('README logo', (root/logo).is_file() and logo in md))\n"
    " checks.append(('README contributions', 'pull request' in md.lower() and 'fork' in md.lower()))\n"
    ' for desc,passed in checks:\n'
    "     print(('PASS' if passed else 'FAIL')+': '+desc)\n"
    '--- a/scripts/tests/test_m22_scanner.cjs\n'
    '+++ b/scripts/tests/test_m22_scanner.cjs\n'
    '@@ -8,28 +8,35 @@\n'
    '  let now=0,idx=0,stops=0,tick,unmount\n'
    '  const api={useEffectEvent:f=>f,useEffect:fn=>{unmount=fn},useRef:()=>{let ref={};refs.push(ref);return ref},useState:i=>{let n=states.length;states.push(i);return [i,s=>states[n]=s]}}\n'
    "  const jsqr=()=>({data: mode==='foreign'?'https://example.org/':'sendix:v1:'+'x'.repeat(43)})\n"
    '- const win={setTimeout(f){timers.set(++idx,f);return idx},clearTimeout(n){timers.delete(n)},setInterval(f){tick=f;return 1},clearInterval(){},addEventListener(){},removeEventListener(){}}\n'
    '+ const win={isSecureContext:mode!=="http",setTimeout(f){timers.set(++idx,f);return idx},clearTimeout(n){timers.delete(n)},setInterval(f){tick=f;return 1},clearInterval(){},addEventListener(){},removeEventListener(){}}\n'
    '  const doc={createElement(){return {getContext:()=>({drawImage(){},getImageData(){return {data:[],width:4,height:4}}})}}}\n'
    "  const nav={mediaDevices:{async getUserMedia(){if(mode==='blocked') throw Error();return {getTracks:()=>[{stop(){stops++}}]}}}}\n"
    '  let exp={}\n'
    "  new Function('require','exports','window','document','navigator','Date',code)(\n"
    "- n=>({'react':api,'react/jsx-runtime':real,'./qrText':{qrText:{en:{}}},'jsqr':jsqr}[n]||{}),exp,win,doc,nav,{now:()=>now})\n"
    "+ n=>({'react':api,'react/jsx-runtime':real,'./scanResume':{scanEnd:()=>0},'./qrText':{qrText:{en:{}}},'jsqr':jsqr}[n]||{}),exp,win,doc,nav,{now:()=>now})\n"
    "  exp.Scanner({language:'en',watch:()=>null,onTimeout:()=>result.push('timeout'),onTicket:t=>result.push(t)})\n"
    '  refs[0].current={readyState:3,videoWidth:4,videoHeight:4,async play(){}}\n'
    '  refs[1].current={addEventListener(){},removeEventListener(){}}\n'
    '+ refs[2].current={addEventListener(){},removeEventListener(){}}\n'
    '  const cleanup=unmount()\n'
    '- const pending=timers.get(1)()\n'
    '+ const pending=timers.get(1)?.()\n'
    "  if(mode==='late')cleanup()\n"
    '  await pending\n'
    '  await new Promise(r=>setImmediate(r))\n'
    "- if(mode==='blocked')assert.equal(states[1],true)\n"
    "+ if(mode==='blocked'||mode==='http')assert.equal(states[1],true)\n"
    "+ if(mode==='http'){\n"
    '+   assert.equal(timers.size,0)\n'
    '+   assert.equal(result.length,0)\n'
    '+   now=60000; tick()\n'
    "+   assert.deepEqual(result,['timeout'])\n"
    '+ }\n'
    "  if(mode==='valid')assert.deepEqual(result,['x'.repeat(43)])\n"
    "  if(mode==='foreign'||mode==='blocked'){\n"
    "    assert.deepEqual(result,[]); now=60000;tick();assert.deepEqual(result,['timeout'])\n"
    '  }\n'
    "  if(mode==='late')assert.deepEqual(result,[])\n"
    '  cleanup()\n'
    "- assert.equal(stops,mode==='blocked'?0:1)\n"
    "+ assert.equal(stops,(mode==='blocked'||mode==='http')?0:1)\n"
    "  console.log('PASS: mocked scanner '+mode)\n"
    ' }\n'
    "-;(async()=>{for(let mode of ['valid','foreign','late','blocked'])await run(mode)})()\n"
    "+;(async()=>{for(let mode of ['valid','foreign','late','blocked','http'])await run(mode)})()\n"
).encode("utf-8")

def apply(*args):
    return subprocess.run(['git','apply','--whitespace=nowarn',*args,'-'],input=PATCH,capture_output=True)

if apply('--reverse','--check').returncode == 0:
    print('M23 already installed. No source changes made.')
else:
    checked = apply('--check')
    if checked.returncode:
        raise SystemExit('M22 source differs. Existing source files were left unchanged.\n'+checked.stderr.decode())
    result = apply()
    if result.returncode:
        raise SystemExit(result.stderr.decode())
    print('M23 installed. Run the tests and frontend build. No new dependencies.')
