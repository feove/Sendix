#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
app=Path('frontend/src/App.tsx').read_text()
css=Path('frontend/src/App.css').read_text()
grid=Path('frontend/src/PatternGrid.tsx').read_text()
locale=Path('frontend/src/i18n.ts').read_text()
checks={
 'device information toggle outside navbar': 'panelInfoButton' in app and 'aria-expanded={deviceInfoOpen}' in app and 'setDeviceInfoOpen(open => !open)' in app,
 'device cards hidden initially': 'useState(false)' in app and 'if (!deviceInfoOpen) return null' in app and 'connected && deviceInfoOpen' in app,
 'empty text editor by default': "useState<string[]>([])" in app and "setTexts([]);" in app,
 'centered smaller remove control': 'removeMinusGlyph' in app and 'width: 29px;' in css,
 'expired sender offers new pattern without OK': 'onClick={clearTransfer}' in app and 'makeNewPattern' in app and 'className="primary" disabled>' not in app and "if (codeExpired) return;" in app,
 'wrong pattern warning and auto clear': 'setWrongPatternFlash(true)' in app and 'setReceiverPattern([]);' in app and '2000' in app and 'role="alert"' in app,
 'colored ordered nodes': 'const stepColors' in grid and 'className="patternStepNumber"' in grid and 'step === 0' in grid,
 'translated labels': "deviceInformation: 'Information'" in locale and "deviceInformation: 'Informations'" in locale,
}
for name, valid in checks.items():
 print(('PASS' if valid else 'FAIL') + ': ' + name)
if not all(checks.values()):
 raise SystemExit(1)
PY
