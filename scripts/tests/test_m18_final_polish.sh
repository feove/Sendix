#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
import re
app=Path('frontend/src/App.tsx').read_text(encoding='utf-8')
css=Path('frontend/src/App.css').read_text(encoding='utf-8')
lang=Path('frontend/src/i18n.ts').read_text(encoding='utf-8')
readme=Path('README.md').read_text(encoding='utf-8')
checks={
  'M18 polish installed': 'autoConfirmPanel' in app,
  'Information only appears after a transfer exists': '{transfer && <button type="button" className={`panelInfoButton' in app,
  'no duplicated Information action in review notice': 'className="reviewInfoLink"' not in app,
  'review safety notice remains': 'pairingReviewNotice' in app and 'reviewDevicesWarning' in app,
  'Immediate confirmation alongside countdown': 'onClick={() => confirmNow(transfer.id)}' in app and 'setTimeout(() => confirmOnTimeout(id)' in app and 'pauseConfirmation' not in app,
  'expired pattern has no extra draft sentence': "{t('newCodeHint')}" not in app,
  'instructions simplified': 'patternOrderHint' not in app and 'Connect 6–9 dots. Click or drag between them.' in lang,
  'French instructions updated': 'Relie 6 à 9 points. Clique ou glisse entre eux.' in lang,
  'sender title slightly enlarged': 'patternCreateTitle' in app and 'font-size:14px' in css,
  'PACKAGE EDITOR heading removed': "{t('editor')}" not in app,
  'grid centered, clock on the right': 'grid-template-columns:minmax(0,1fr) minmax(0,230px) minmax(0,1fr)' in css and '.patternPreviewRow .patternWatch { grid-column:3' in css,
  'responsive mobile watch layout': '@media (max-width:560px)' in css,
  'By Feove displayed in all three locales': len(re.findall(r"devOnly\s*:\s*['\"]By Feove['\"]", lang))==3,
  'README uses existing Sendix logo': '.github/sendix_logo_readme.png' in readme,
  'README links working demo': 'https://sendix-svif.onrender.com/' in readme,
  'README mentions Render Neon R2': all(w in readme for w in ['Render','Neon','Cloudflare R2']),
  'README welcomes pull requests': 'pull request' in readme.lower() and 'fork' in readme.lower(),
}
for label, success in checks.items():
    print(f"{'PASS' if success else 'FAIL'}: {label}")
if not all(checks.values()): raise SystemExit(1)
PY
