#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
app=Path('frontend/src/App.tsx').read_text()
app_css=Path('frontend/src/App.css').read_text()
svg=Path('frontend/src/PatternGrid.tsx').read_text()
svg_css=Path('frontend/src/PatternGrid.css').read_text()
i18n=Path('frontend/src/i18n.ts').read_text()
checks = {
    'wrong pattern shown for 2 seconds before reset': '}, 2000);' in app and 'setReceiverPattern([]);' in app,
    'confirmation button lower': 'primary confirmConnectionButton' in app and 'margin-top: 24px;' in app_css,
    'smaller transfer status heading': 'font-size: clamp(15px, 1.45vw, 17px)' in app_css,
    'new pointer gesture extends existing path': 'append(index);' in svg and 'pathRef.current = [];' not in svg and 'onChange([index]);' not in svg,
    'release keeps the pattern': 'drawing.current = false;' in svg and 'setCursor(null)' in svg,
    'simplified English and French instructions': 'Connect 6–9 dots. Click or drag between them.' in i18n and 'Relie 6 à 9 points. Clique ou glisse entre eux.' in i18n,
    'crisp solid nodes': 'M17 crisp gesture dots v3' in svg_css and 'opacity: 1;' in svg_css,
    'Information button unchanged': 'aria-expanded={deviceInfoOpen}' in app,
}
for name, ok in checks.items():
    print(('PASS' if ok else 'FAIL')+': '+name)
if not all(checks.values()):
    raise SystemExit(1)
PY
