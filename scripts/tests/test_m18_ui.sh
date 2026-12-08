#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
app=Path('frontend/src/App.tsx').read_text(encoding='utf-8')
grid=Path('frontend/src/PatternGrid.tsx').read_text(encoding='utf-8')
css=Path('frontend/src/App.css').read_text(encoding='utf-8')
gridcss=Path('frontend/src/PatternGrid.css').read_text(encoding='utf-8')
i18n=Path('frontend/src/i18n.ts').read_text(encoding='utf-8')
checks={
  'M18 installed, Information toggle preserved': 'm18-pairing-review-20261208' in app and 'aria-expanded={deviceInfoOpen}' in app,
  'compact copy icon top right of received text': 'receivedTextHeader' in app and 'copyIconButton' in app and 'aria-label={feedback?.id' in app and 'receivedTextHeader' in css,
  'successful receiver path turns green for one second': 'setCorrectPatternFlash(true)' in app and 'window.setTimeout(resolve, 1000)' in app and 'success={correctPatternFlash}' in app and 'correctPatternFlash && <p' in app and 'patternGridSuccess' in gridcss,
  'red incorrect pattern still flashes 2 seconds': 'setWrongPatternFlash(true)' in app and '}, 2000);' in app and 'invalid={wrongPatternFlash}' in app,
  '8-second auto-confirm only after both device details exist': 'AUTO_CONFIRM_SECONDS = 8' in app and "transfer?.status === 'WAITING_FOR_CONFIRMATION'" in app and 'Boolean(devices.sender && devices.receiver)' in app and 'AUTO_CONFIRM_SECONDS * 1000' in app,
  'auto-confirm timer cancelled when pairing changes': 'window.clearTimeout(timer); window.clearInterval(ticker);' in app,
  'review banner and pause option before manual confirmation': 'pairingReviewNotice' in app and 'autoConfirmPaused' in app and 'setAutoConfirmPaused(true)' in app and 'pauseConfirmation' in i18n,
  'expired sender offers only a new-pattern button': 'makeNewPattern' in app and 'className="primary" disabled>{t(\'confirmPattern\')}' not in app,
  'circular watch replaces old countdown sentence': '<PatternWatch seconds={remaining}' in app and "{t('patternValid', remaining)}" not in app and 'patternWatchSvg' in css,
  'green SVG and numbered colored dots both present': 'success?: boolean' in grid and 'stepColors' in grid and 'patternGridSuccess' in grid,
  'English and French labels': "correctPattern: 'Correct pattern!'" in i18n and "correctPattern: 'Motif correct !'" in i18n and "makeNewPattern: 'Make a new pattern'" in i18n and "makeNewPattern: 'Créer un nouveau motif'" in i18n,
}
for label, ok in checks.items():
  print(('PASS' if ok else 'FAIL')+': '+label)
if not all(checks.values()): raise SystemExit(1)
PY
