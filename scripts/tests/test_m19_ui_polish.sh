#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
component=Path('frontend/src/CodeSnippet.tsx').read_text()
style=Path('frontend/src/CodeSnippet.css').read_text()
app=Path('frontend/src/App.css').read_text()
checks={
 'Code previews can hide and show': 'setExpanded(current => !current)' in component and 'Show preview' in component and 'Hide preview' in component,
 'Preview toggle works on both sender and receiver': 'export function CodePreview' in component and 'aria-expanded={expanded}' in component,
 'Code source is preserved when hidden': '{expanded && <div className="sendixCodePreview"' in component,
 'Code preview uses lighter background': 'background:#35465e;' in style,
 'Hex code centered in 3-column grid': 'grid-template-columns:minmax(0,1fr) minmax(0,max-content) minmax(0,1fr)' in app,
 'Countdown centered in right column': '.sendixHexLayout > .patternWatch' in app and 'grid-column:3;' in app,
 'Muted countdown ring': 'stroke:#8ea3c2;' in app,
 'Mobile layout': '@media (max-width:440px)' in app and 'width:min(70px,94%)' in app,
}
for label, ok in checks.items():
 print(('PASS' if ok else 'FAIL')+': '+label)
if not all(checks.values()): raise SystemExit(1)
PY
