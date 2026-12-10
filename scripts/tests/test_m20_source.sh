#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
python3 - <<'PY'
from pathlib import Path
import re

root=Path('.')
a=(root/'frontend/src/App.tsx').read_text()
i=(root/'frontend/src/i18n.ts').read_text()
c=(root/'frontend/src/CodeSnippet.tsx').read_text()
css=(root/'frontend/src/App.css').read_text()
md=(root/'README.md').read_text()

checks = [
    ('M20 installed', 'sendix-m20-prepare-verify' in a),
    ('sender wizard begins in Prepare', "useState<'prepare' | 'verify'>('prepare')" in a),
    ('package editor belongs to Prepare only', "!transfer && isSender && sendStep === 'prepare'" in a),
    ('pattern creation belongs to Verify only', "sendStep === 'verify' && (!transfer" in a),
    ('continue step validates selected files', 'await validateSelectedFiles(files);' in a and 'await preflightImages(files);' in a),
    ('Continue does not immediately create a transfer', 'function continueToVerification()' in a and "setSendStep('verify')" in a),
    ('Edit returns without clearing draft', "onClick={() => {setSendStep('prepare'); setSenderPattern([]);" in a),
    ('M19 hex verification retained', 'verifyShortCode' in a and 'sendixHexPanel' in a),
    ('M19 review and pause retained', 'autoConfirmPaused' in a and 'autoConfirmPause' in a),
    ('send animation state follows actual upload', 'm20Sending' in a and 'setSendAnimation(false)' in a),
    ('reduced motion supported', 'prefers-reduced-motion' in css),
    ('language selector includes Chinese', '<option value="zh-CN">中文</option>' in a),
    ('Chinese translations are present', "'zh-CN': {" in i and "'en' | 'fr' | 'zh-CN'" in i),
    ('localized preview labels', "translate(uiLanguage, expanded ? 'hidePreview' : 'showPreview')" in c),
    ('code preview uses selected language', 'CodePreview source={item.code} language={item.language} uiLanguage={language}' in a),
    ('code editor uses selected language', 'CodeSnippetEditor key={draft.number} index={index} draft={draft} uiLanguage={language}' in a),
    ('received code filename and clipboard icon', 'm20CodeFileName' in a and 'aria-label={t(\'copyCodeSnippet\')}' in a),
    ('Information toggle preserved', 'panelInfoButton' in a),
    ('attachments remain separate from editor', 'sendixAttachmentsCard' in a),
    ('source formatting remains non-executable React text', 'coloredLine(line, language)' in c and 'dangerouslySetInnerHTML' not in c),
]
for filename in ('sendix-home.png','sendix-editor.png','sendix-pattern.png'):
    checks.append((f'README asset {filename}', (root/'docs/assets'/filename).is_file() and f'docs/assets/{filename}' in md))
logo = '.github/sendix_logo_readme.png'
checks.append(('README logo', (root/logo).is_file() and logo in md))
checks.append(('README contributions', 'pull request' in md.lower() and 'fork' in md.lower()))
for desc,passed in checks:
    print(('PASS' if passed else 'FAIL')+': '+desc)
if not all(passed for _,passed in checks):
    raise SystemExit(1)
print('M20 static regression checks passed. Browser behavior and API integration still require testing.')
PY
