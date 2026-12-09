#!/usr/bin/env python3
"""Sendix M20: atomic source-checked frontend UX + translations upgrade.

Run from a local M19 checkout after applying the M19 UI polish patch.
No backend, Flyway, credentials or deployed services are modified.
"""
from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGETS = {
    'frontend/src/App.tsx',
    'frontend/src/App.css',
    'frontend/src/i18n.ts',
    'frontend/src/CodeSnippet.tsx',
    'frontend/src/CodeSnippet.css',
}
MARKER = 'sendix-m20-prepare-verify'


def replace_once(src: str, old: str, new: str, where: str) -> str:
    count = src.count(old)
    if count != 1:
        raise ValueError(f'{where}: expected exactly one source anchor ({count}): {old[:120]!r}')
    return src.replace(old, new, 1)


def regex_once(src: str, pattern: str, replacement: str, where: str) -> str:
    result, count = re.subn(pattern, lambda _m: replacement, src, count=2, flags=re.S)
    if count != 1:
        raise ValueError(f'{where}: expected one structural match ({count}): {pattern[:110]}')
    return result


ZH = {
    'title':'Sendix — 跨设备分享文件', 'madeBy':'由', 'additionalInfo':'更多信息',
    'locationField':'可选：分享城市或地区', 'contact':'联系方式与项目链接', 'email':'邮箱',
    'scrollToExplore':'了解使用方式', 'journeyEyebrow':'一个连接 · 两台设备',
    'journeyTitle':'轻松完成设备间传送', 'journeyDescription':'在一台设备上准备，在另一台设备上接收。',
    'journeyAria':'展示发送方与接收方之间文件传送的示意图',
    'journeyStep1':'准备', 'journeyStep2':'配对', 'journeyStep3':'传输',
    'connected':'已连接服务器', 'connecting':'正在连接…', 'language':'语言',
    'light':'浅色主题', 'dark':'深色主题', 'back':'返回首页',
    'tagline':'By Feove', 'heroOne':'更简单地', 'heroTwo':'分享任何内容。',
    'send':'发送', 'receive':'接收', 'homeIntro':'准备内容、配对设备、确认连接，然后传送。',
    'devOnly':'By Feove', 'senderDevice':'发送设备', 'receiverDevice':'接收设备',
    'sendTitle':'发送内容', 'receiveTitle':'接收内容', 'editor':'内容编辑器',
    'text':'文本', 'remove':'移除', 'textPlaceholder':'粘贴文字、笔记或链接…',
    'addText':'添加文本', 'attachments':'附件 · PDF、PNG、JPG、JPEG、WebP、TXT · 单个最大 10 MiB',
    'addPhotos':'选择文件或照片', 'addPhotosHelp':'最多 10 个文件，合计 20 MiB。暂不支持 HEIC。',
    'package':'内容包', 'files':'文件', 'texts':'文本',
    'generate':'生成配对码', 'generating':'正在创建…', 'pairingLabel':'配对码',
    'pairingValid':'请在 {0} 秒内在另一台设备上输入此码', 'pairingExpired':'配对已过期。',
    'newCode':'生成新码', 'newCodeHint':'内容仍保留在本设备上。',
    'copyCode':'复制代码', 'copied':'已复制！', 'cannotCopy':'无法自动复制，请手动选择并复制。',
    'preparedLocally':'内容仍在本设备上，尚未上传。',
    'yourDevice':'你的设备', 'detected':'检测到的信息',
    'optionalLocation':'可选的分享位置', 'locationPlaceholder':'例如：曼谷，泰国',
    'locationHint':'仅向已配对设备显示，不访问 GPS 或 IP 位置。',
    'notShared':'位置：未分享', 'sharedLocation':'分享的位置：{0}',
    'unknownDevice':'等待设备信息…', 'enterCode':'配对码', 'connect':'连接设备',
    'connectingDevices':'正在连接…', 'status':'传输状态', 'sender':'发送方',
    'receiverParty':'接收方', 'confirmed':'已确认', 'waiting':'等待中',
    'youSender':'你 · 发送方', 'youReceiver':'你 · 接收方',
    'peerHint':'设备信息由浏览器提供，可能不准确。请确认连接对象。',
    'confirm':'确认此连接', 'waitingOther':'等待另一台设备确认…',
    'bothConfirmed':'两台设备已确认，可以发送内容。',
    'finish':'完成并发送', 'uploadingTexts':'正在上传文本…',
    'uploadingFile':'正在上传 {0}/{1}：{2}', 'finalizing':'正在完成传送…',
    'readyDownload':'已可下载内容！', 'waitingUpload':'等待发送方上传内容…',
    'receiverWaitingTitle':'已连接，准备接收。', 'readyToSend':'一切准备就绪',
    'editBelow':'发送前仍可编辑内容。', 'availableSender':'接收方现在可以下载内容。',
    'received':'收到的内容', 'loading':'正在加载…', 'copyText':'复制文本',
    'download':'下载', 'downloading':'正在下载…', 'downloadStarted':'已开始下载',
    'copiedText':'文本已复制', 'downloadGone':'此文件不可用，内容包可能已经过期。',
    'sendAgain':'再次发送', 'newPackage':'新建内容包', 'receiveAgain':'再接收一次',
    'samePackageHint':'再次发送会沿用当前内容并创建新的配对。',
    'expired':'传输已过期。本机的草稿仍保留。',
    'expiredReceiver':'配对已过期或内容不可用。请重新绘制图案。',
    'noItems':'请至少添加一条文本、一段代码或一个文件。',
    'tooManyFiles':'最多 {0} 个附件。',
    'invalidFile':'文件不受支持或为空。请选择不超过 10 MiB 的 PDF、PNG、JPG、WebP 或 UTF-8 TXT。',
    'tooLarge':'内容包超过 20 MiB。', 'invalidTexts':'每段文本最多 10,000 字符。',
    'uploadFailed':'上传失败，部分内容可能已送达服务器。请避免反复重试，必要时创建新的传输。',
    'photoNote':'支持 JPEG、PNG 和 WebP 照片。',
    'status_WAITING_FOR_RECEIVER':'等待接收方',
    'status_WAITING_FOR_CONFIRMATION':'等待连接确认',
    'status_TRANSFERRING':'可以发送', 'status_AVAILABLE':'可下载',
    'status_CANCELLED':'已取消', 'status_EXPIRED':'已过期',
    'patternLabel':'你的连接图案', 'createPattern':'绘制连接图案',
    'patternHelp':'连接 6–9 个圆点，可点击或拖动。',
    'patternOrderHint':'数字表示绘制顺序。', 'patternInvalid':'请连接 6–9 个不同圆点，并至少转向两次。',
    'patternCount':'已选 {0} 个圆点', 'clearPattern':'重置', 'confirmPattern':'确定',
    'enterPattern':'绘制连接图案', 'wrongPattern':'图案错误，请重试。',
    'patternValid':'请在 {0} 秒内在另一台设备上绘制图案。',
    'deviceInformation':'设备信息', 'pairingImportant':'重要提醒',
    'reviewDevicesWarning':'连接前请核对发送方和接收方的设备信息。',
    'autoConfirming':'正在自动确认连接', 'pauseConfirmation':'暂停',
    'correctPattern':'图案正确！', 'makeNewPattern':'重新绘制图案',
    'secondsLeft':'剩余 {0} 秒',
    'addCode':'添加代码', 'codes':'代码片段', 'uploadingCodes':'正在上传代码片段…',
    'shortCodeTitle':'验证码', 'shortCodeHintSender':'请告诉接收方这两个字符。',
    'shortCodeHintReceiver':'输入发送方屏幕上的两个字符。',
    'wrongHexCode':'验证码错误，请重试。', 'verifyShortCode':'验证代码',
    'copyCodeSnippet':'复制代码',
    'prepareTitle':'准备你的内容包', 'verifyTitle':'验证连接',
    'prepareDescription':'添加文本、代码或文件，然后继续连接设备。',
    'continueVerification':'继续验证连接', 'editPackage':'返回编辑内容',
    'wizardPrepare':'1 · 准备内容', 'wizardVerify':'2 · 验证连接',
    'draftSummary':'待发送内容', 'sendingPackage':'正在发送内容…',
    'hidePreview':'隐藏预览', 'showPreview':'显示预览', 'codeTitle':'代码标题（可选）',
    'codeLanguage':'代码语言', 'codeSource':'源代码', 'codePlaceholder':'粘贴代码或终端命令…',
    'removeSnippet':'移除代码片段', 'codePreview':'代码预览',
    'filesSent':'已发送的文件', 'downloadAll':'下载全部文件', 'preparingZip':'正在准备 ZIP…',
    'zipDownloadStarted':'正在下载 ZIP', 'zipFailed':'无法下载 ZIP。',
}


def chinese_locale(src: str) -> str:
    rel = 'frontend/src/i18n.ts'
    src = replace_once(src, "export type Language = 'en' | 'fr';", "export type Language = 'en' | 'fr' | 'zh-CN';", rel)
    # The English block is the canonical list of keys, including M17/M18/M19 keys.
    if '  en: {' not in src or '  fr: {' not in src:
        raise ValueError('Cannot locate English/French locale objects')
    english = src.split('  en: {', 1)[1].split('  fr: {', 1)[0]
    keys = []
    for match in re.finditer(r'(?:(?<=\n)|(?<=,))\s*([A-Za-z][A-Za-z_0-9]*)\s*:\s*[\'\"]', english):
        key = match.group(1)
        if key not in keys:
            keys.append(key)
    if len(keys) < 110 or 'send' not in keys or 'verifyShortCode' not in keys:
        raise ValueError(f'Unexpected M19 translation set ({len(keys)} keys), refusing incomplete locale')
    missing = [k for k in keys if k not in ZH]
    # Preserve compatibility with future noncritical translation keys: English fallback,
    # never a missing-key string in the UI. Unknown keys are disclosed to the installer user.
    if missing:
        print('M20 notice: untranslated new keys use English fallback:', ', '.join(missing))
    values = [f'    {key}: {quote_js(ZH[key])},' for key in keys if key in ZH]
    for key in ('prepareTitle', 'verifyTitle', 'prepareDescription','continueVerification',
                'editPackage','wizardPrepare','wizardVerify','draftSummary','sendingPackage',
                'hidePreview','showPreview','codeTitle','codeLanguage','codeSource','codePlaceholder','removeSnippet','codePreview'):
        if key not in keys:
            values.append(f'    {key}: {quote_js(ZH[key])},')
    insertion = "\n  'zh-CN': {\n" + '\n'.join(values) + '\n  },\n'
    end = src.rfind('\n};')
    if end == -1:
        raise ValueError('Could not locate translation object closing brace')
    # Only inject into the translations object, not into the translate() function.
    before_translate = src.find('export function translate')
    if before_translate != -1 and end > before_translate:
        end = src.rfind('\n};', 0, before_translate)
    if end == -1:
        raise ValueError('Could not locate final locale brace')
    src = src[:end] + insertion + src[end:]
    # Add wizard-specific labels to EN and FR by inserting near a known key.
    src = replace_once(src, "    send: 'Send', receive: 'Receive',", """    prepareTitle: 'Prepare your package', verifyTitle: 'Verify the connection',
    prepareDescription: 'Add text, code, or files before connecting your devices.',
    continueVerification: 'Continue to verification', editPackage: 'Edit package',
    wizardPrepare: '1 · Prepare package', wizardVerify: '2 · Verify connection',
    draftSummary: 'Package to send', sendingPackage: 'Sending package…',
    hidePreview: 'Hide preview', showPreview: 'Show preview', codeTitle: 'Code title (optional)',
    codeLanguage: 'Code language', codeSource: 'Source code', codePlaceholder: 'Paste your code or shell commands…',
    removeSnippet: 'Remove code snippet', codePreview: 'code preview',
    send: 'Send', receive: 'Receive',""", rel)
    src = replace_once(src, "    send: 'Envoyer', receive: 'Recevoir',", """    prepareTitle: 'Prépare ton paquet', verifyTitle: 'Vérifie la connexion',
    prepareDescription: 'Ajoute du texte, du code ou des fichiers avant de connecter les appareils.',
    continueVerification: 'Continuer vers la vérification', editPackage: 'Modifier le paquet',
    wizardPrepare: '1 · Préparer', wizardVerify: '2 · Vérifier',
    draftSummary: 'Contenu à envoyer', sendingPackage: 'Envoi en cours…',
    hidePreview: 'Masquer l’aperçu', showPreview: 'Afficher l’aperçu', codeTitle: 'Titre du code (facultatif)',
    codeLanguage: 'Langage', codeSource: 'Code source', codePlaceholder: 'Colle ton code ou tes commandes…',
    removeSnippet: 'Retirer le code', codePreview: 'aperçu du code',
    send: 'Envoyer', receive: 'Recevoir',""", rel)
    return src


def quote_js(value: str) -> str:
    import json
    return json.dumps(value, ensure_ascii=False)


def change_app(src: str) -> str:
    rel = 'frontend/src/App.tsx'
    if 'sendix-m19-pattern-hex-code-snippets' not in src or 'sendixHexPanel' not in src:
        raise ValueError('M19 Pattern + Hex + Code must be installed first')
    src = replace_once(src, '/* sendix-m19-pattern-hex-code-snippets */',
                       f'/* sendix-m19-pattern-hex-code-snippets */\n/* {MARKER} */', rel)
    src = replace_once(src,
                       "readPreference<Language>('sendix-language', ['en', 'fr'], 'en')",
                       "readPreference<Language>('sendix-language', ['en', 'fr', 'zh-CN'], 'en')", rel)
    src = replace_once(src,
                       "  const [mode, setMode] = useState<Mode>('home');",
                       "  const [mode, setMode] = useState<Mode>('home');\n"
                       "  const [sendStep, setSendStep] = useState<'prepare' | 'verify'>('prepare');\n"
                       "  const [sendAnimation, setSendAnimation] = useState(false);", rel)
    src = replace_once(src,
                       "function goHome() { clearTransfer(); setMode('home');",
                       "function goHome() { clearTransfer(); setSendStep('prepare'); setMode('home');", rel)
    src = replace_once(src,
                       "  function newPackage() {\n    clearTransfer();",
                       "  function newPackage() {\n    clearTransfer();\n    setSendStep('prepare');", rel)
    src = replace_once(src,
                       """<button className="choice" disabled={!ready} onClick={() => { clearTransfer(); setMode('send'); }}>""",
                       """<button className="choice" disabled={!ready} onClick={() => { clearTransfer(); setSendStep('prepare'); setMode('send'); }}>""", rel)
    # First step must validate the package, not create a server-side transfer.
    src = replace_once(src,
                       "  function startTransfer() {",
                       """  function continueToVerification() {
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

  function startTransfer() {""", rel)
    # Optional fast runtime check (the sender button is always in Verify step).
    src = replace_once(src,
                       "    if (codeExpired) return;",
                       "    if (sendStep !== 'verify' || codeExpired) return;", rel)
    # Ensure successful completion is actual backend completion; animation runs while request is active.
    src = replace_once(src,
                       "  function finish() {\n    if (!transfer || !canSend) return;",
                       "  function finish() {\n    if (!transfer || !canSend || busy) return;\n    setSendAnimation(true);", rel)
    # Async run returns Promise<void>. Use finally even on failed upload.
    src = replace_once(src,
                       """    });
  }

  async function copy(""",
                       """    }).finally(() => setSendAnimation(false));
  }

  async function copy(""", rel)
    # Change frontend selector from a binary toggle into a proper select element.
    src = regex_once(src,
                     r'\s*<button className="toolButton languageButton" onClick=\{\(\) => setLanguage\(previous => previous === \'en\' \? \'fr\' : \'en\'\)\}.*?</button>',
                     '''
        <select className="toolButton languageButton m20LocaleSelect" value={language}
          onChange={event => setLanguage(event.target.value as Language)}
          title={t('language')} aria-label={t('language')}>
          <option value="en">EN</option><option value="fr">FR</option>
          <option value="zh-CN">中文</option>
        </select>''', rel)
    src = replace_once(src,
                       "<p className=\"eyebrow\">{t('tagline')}</p>",
                       "<p className=\"eyebrow m20Signature\"><em>By Feove</em></p>", rel)
    src = replace_once(src,
                       "<footer>{t('devOnly')}</footer>",
                       "<footer className=\"m20Footer\"><em>By Feove</em></footer>", rel)
    src = replace_once(src,
                       "<h1 className=\"panelTitle\">{t(isSender ? 'sendTitle' : 'receiveTitle')}</h1>",
                       "<h1 className=\"panelTitle\">{t(isSender ? (sendStep === 'prepare' ? 'prepareTitle' : 'verifyTitle') : 'receiveTitle')}</h1>", rel)
    # Insert stepper directly after panel heading, before pairing widgets.
    src = replace_once(src,
                       """        </div>

        {transfer?.status === 'WAITING_FOR_CONFIRMATION'""",
                       """        </div>
        {isSender && <div className="m20WizardSteps" aria-label="Send steps">
          <span className={sendStep === 'prepare' ? 'm20StepActive' : ''}>{t('wizardPrepare')}</span>
          <span className="m20WizardArrow" aria-hidden="true">→</span>
          <span className={sendStep === 'verify' ? 'm20StepActive' : ''}>{t('wizardVerify')}</span>
        </div>}

        {transfer?.status === 'WAITING_FOR_CONFIRMATION'""", rel)
    src = replace_once(src,
                       "{isSender && (!transfer || transfer.status === 'CANCELLED') &&",
                       "{isSender && sendStep === 'verify' && (!transfer || transfer.status === 'CANCELLED') &&", rel)
    # Keep draft editing at step 1 only; provide an edit action in step 2 before a transfer exists.
    src = replace_once(src,
                       """      {!transfer && isSender && <>{editor()}{ownDevice()}</>}""",
                       """      {!transfer && isSender && sendStep === 'prepare' && <>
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
      {!transfer && isSender && ownDevice()}""", rel)
    # Once verified, show summary and button, not editable fields mixed with verification.
    src = replace_once(src,
                       """          {editor()}
        </>}
        {isSender && transfer?.status === 'WAITING_FOR_CONFIRMATION' && editor()}
        {isSender && (transfer?.status === 'WAITING_FOR_RECEIVER' || transfer?.status === 'EXPIRED') && editor()}""",
                       """        <p className="m20LockedDraft muted">{t('draftSummary')}: {files.length} {t('files')} · {nonemptyTexts.length} {t('texts')} · {nonemptyCodes.length} {t('codes')}</p>
      </>}""", rel)
    src = replace_once(src,
                       """<button className="primary finishButton" disabled={busy || !canSend} onClick={finish}>""",
                       """<button className={`primary finishButton ${sendAnimation ? 'm20Sending' : ''}`} disabled={busy || !canSend} onClick={finish}>""", rel)
    src = replace_once(src,
                       """{!busy && <span aria-hidden="true">↗</span>}""",
                       """{(!busy || sendAnimation) && <span className="m20UploadArrow" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 16V3m0 0-4 4m4-4 4 4M4 16v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg></span>}
              {sendAnimation && <span className="m20SendBubbles" aria-hidden="true"><i/><i/><i/></span>}""", rel)
    # Make received code filename and language clear in a proper file-like header.
    src = replace_once(src,
                       """<div className="sendixReceivedCodeHeader"><strong>{snippetName(item,index)}</strong>
              <button className="copyIconButton""",
                       """<div className="sendixReceivedCodeHeader">
              <div className="m20CodeFileIdentity"><span className="m20CodeFileName">{snippetName(item,index)}</span><span className="m20CodeLanguage">{item.language}</span></div>
              <button className="copyIconButton""", rel)
    src = replace_once(src,
                       """{feedback?.id === `code-${item.id}` ? '✓' : '⧉'}""",
                       """{feedback?.id === `code-${item.id}` ? '✓' :
                  <svg viewBox="0 0 24 24" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
                    <rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2" strokeLinecap="round"/>
                  </svg>}""", rel)
    src = replace_once(src,
                       '<CodeSnippetEditor key={index} index={index} draft={draft} disabled={busy}',
                       '<CodeSnippetEditor key={index} index={index} draft={draft} uiLanguage={language} disabled={busy}', rel)
    src = replace_once(src,
                       '<CodePreview source={item.code} language={item.language}/>',
                       '<CodePreview source={item.code} language={item.language} uiLanguage={language}/>', rel)
    return src


def change_code_snippet(src: str) -> str:
    rel='frontend/src/CodeSnippet.tsx'
    src=replace_once(src, "import type { CodeSnippetDraft } from './api';",
      "import type { CodeSnippetDraft } from './api';\nimport { translate, type Language } from './i18n';", rel)
    src=replace_once(src,
      "export function CodePreview({source, language}: {source: string; language: string}) {",
      "export function CodePreview({source, language, uiLanguage = 'en'}: {source: string; language: string; uiLanguage?: Language}) {", rel)
    src=replace_once(src, "{expanded ? 'Hide preview' : 'Show preview'}",
      "{translate(uiLanguage, expanded ? 'hidePreview' : 'showPreview')}", rel)
    src=replace_once(src, 'aria-label={`${language} code preview`}',
      """aria-label={`${language} ${translate(uiLanguage, 'codePreview')}`}""", rel)
    src=replace_once(src,
      "export default function CodeSnippetEditor({draft, index, onChange, onRemove, disabled}: {",
      "export default function CodeSnippetEditor({draft, index, onChange, onRemove, disabled, uiLanguage = 'en'}: {", rel)
    src=replace_once(src, "  disabled: boolean;\n}) {",
      "  disabled: boolean;\n  uiLanguage?: Language;\n}) {", rel)
    src=replace_once(src, 'aria-label={`Remove snippet ${index+1}`}',
      """aria-label={`${translate(uiLanguage, 'removeSnippet')} ${index+1}`}""", rel)
    src=replace_once(src, 'aria-label="Code title (optional)"',
      """aria-label={translate(uiLanguage, 'codeTitle')}""", rel)
    src=replace_once(src, 'aria-label="Code language"',
      """aria-label={translate(uiLanguage, 'codeLanguage')}""", rel)
    src=replace_once(src, 'aria-label={`Source code ${index + 1}`}',
      """aria-label={`${translate(uiLanguage, 'codeSource')} ${index + 1}`}""", rel)
    src=replace_once(src, 'placeholder="Paste your code or shell commands…"',
      """placeholder={translate(uiLanguage, 'codePlaceholder')}""", rel)
    src=replace_once(src, '<CodePreview source={draft.code} language={draft.language}/ >',
      '<CodePreview source={draft.code} language={draft.language} uiLanguage={uiLanguage}/>', rel)
    return src


CSS = '''
/* sendix-m20-prepare-verify: preserve existing theme and pattern visuals. */
.m20LocaleSelect {appearance:auto; min-width:70px; max-width:96px; cursor:pointer; padding:7px 10px; font-size:12px; font-weight:700; line-height:1.3; font-family:inherit;}
.m20Signature em,.m20Footer em {font-style:italic; font-weight:600; letter-spacing:.07em; text-transform:none;}
.hero h1 {line-height:1.17;}
.hero h1 em {display:inline-block; margin-top:.13em;}
.m20WizardSteps {display:flex; align-items:center; gap:10px; margin:0 0 20px; color:var(--muted); font-size:13px; font-weight:650;}
.m20WizardSteps span:not(.m20WizardArrow) {padding:8px 12px; border:1px solid var(--border); border-radius:9px;}
.m20WizardSteps .m20StepActive {background:var(--surface); border-color:var(--primary)!important; color:var(--primary);}
.m20WizardArrow {color:var(--muted);}
.m20PrepareHint {color:var(--muted); margin:0 0 18px; font-size:14px;}
.m20ContinueRow {display:flex; justify-content:flex-end; margin:18px 0 8px;}
.m20ContinueButton {display:inline-flex; align-items:center; gap:10px;}
.m20EditRow {display:flex; flex-wrap:wrap; align-items:center; gap:12px; margin:16px 0;}
.m20EditRow .muted {font-size:12px;}
.m20LockedDraft {padding:10px 4px; font-size:12px;}
.m20CodeFileIdentity {display:flex; flex-wrap:wrap; align-items:center; gap:8px; min-width:0;}
.m20CodeFileName {display:inline-flex; border:1px solid var(--border); background:var(--surface); color:var(--text); border-radius:8px; padding:7px 10px; font:700 13px/1.3 ui-monospace,SFMono-Regular,Consolas,monospace; overflow-wrap:anywhere;}
.m20CodeLanguage {font:700 11px/1.2 ui-monospace,SFMono-Regular,Consolas,monospace; text-transform:uppercase; letter-spacing:.05em; color:var(--muted);}
.finishButton.m20Sending {position:relative; isolation:isolate; overflow:hidden;}
.m20UploadArrow {display:inline-flex; align-items:center; justify-content:center;}
.m20UploadArrow svg {width:19px; height:19px;}
.finishButton.m20Sending .m20UploadArrow {animation:m20FlyArrow .78s cubic-bezier(.23,1,.32,1) both;}
.m20SendBubbles {position:absolute; inset:0; pointer-events:none; overflow:hidden;}
.m20SendBubbles i {position:absolute; left:65%; bottom:20%; width:10px; height:10px; border-radius:50%; background:rgba(255,255,255,.65); opacity:0; animation:m20Bubble .9s ease-out infinite;}
.m20SendBubbles i:nth-child(2){left:78%; animation-delay:.18s; width:7px; height:7px;}
.m20SendBubbles i:nth-child(3){left:45%; animation-delay:.35s; width:5px; height:5px;}
@keyframes m20FlyArrow {0%{transform:translate(0,0) scale(1); opacity:1} 55%{transform:translate(8px,-10px) scale(1.2);opacity:1}100%{transform:translate(16px,-25px) scale(.7);opacity:.12}}
@keyframes m20Bubble {0%{transform:translateY(10px) scale(.5);opacity:0}25%{opacity:.65}100%{transform:translateY(-45px) scale(1.4);opacity:0}}
@media(max-width:560px){.m20WizardSteps{gap:5px; font-size:11px; flex-wrap:wrap}.m20WizardSteps span:not(.m20WizardArrow){padding:7px 8px}.m20ContinueRow .primary{width:100%}.m20CodeFileIdentity{flex:1}}
@media(prefers-reduced-motion:reduce){.finishButton.m20Sending .m20UploadArrow,.m20SendBubbles i{animation:none!important}.m20SendBubbles{display:none}}
'''


def main():
    paths = {name: ROOT/name for name in TARGETS}
    for name,p in paths.items():
        if not p.is_file():
            raise SystemExit(f'M20: required file missing: {name}; no changes made')
    originals = {name:p.read_text(encoding='utf-8') for name,p in paths.items()}
    if MARKER in originals['frontend/src/App.tsx']:
        print('M20 already installed. No source changes made.'); return
    if 'sendix-m19-ui-polish' not in originals['frontend/src/CodeSnippet.tsx']:
        raise SystemExit('M20: apply the M19 UI polish before installing M20.')
    updates={}
    try:
        updates['frontend/src/App.tsx'] = change_app(originals['frontend/src/App.tsx'])
        updates['frontend/src/i18n.ts'] = chinese_locale(originals['frontend/src/i18n.ts'])
        updates['frontend/src/App.css'] = originals['frontend/src/App.css'] + CSS
        updates['frontend/src/CodeSnippet.tsx'] = change_code_snippet(originals['frontend/src/CodeSnippet.tsx'])
        updates['frontend/src/CodeSnippet.css'] = originals['frontend/src/CodeSnippet.css']
    except ValueError as ex:
        raise SystemExit(f'M20: source mismatch, nothing written: {ex}')
    # A change is written only after every source check succeeded.
    for name in ('frontend/src/App.tsx','frontend/src/i18n.ts','frontend/src/App.css','frontend/src/CodeSnippet.tsx'):
        path=paths[name]
        fd,temp=tempfile.mkstemp(dir=path.parent, prefix='.m20-', suffix='.tmp')
        try:
            with os.fdopen(fd, 'w', encoding='utf-8') as out: out.write(updates[name])
            os.chmod(temp, path.stat().st_mode)
            os.replace(temp, path)
        finally:
            if os.path.exists(temp):os.unlink(temp)
        print('Updated:', name)
    print('M20 installed. Run frontend build, tests and two-device smoke test before pushing.')

if __name__=='__main__':main()
