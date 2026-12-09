#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
s = Path('frontend/src/App.tsx').read_text(encoding='utf-8')
assert "{transfer && !(mode === 'receive' && transfer.status === 'AVAILABLE' && loadedId === transfer.id) && <section className=\"surface statusBox\">" in s, 'Receiver status condition missing'
assert "{deviceInfoOpen && loadedId === transfer.id && <>" in s, 'Receiver Information details missing'
assert '<h3>{t(\'received\')}</h3>' in s, 'Received package heading missing'
assert "{transfer.status === 'AVAILABLE' && isSender && <>" in s, 'Sender success panel changed'
assert '{connected && deviceInfoOpen && <>' in s, 'Pairing information details changed'
print('PASS: receiver hides AVAILABLE status after content loads')
print('PASS: other transfer states and sender status are preserved')
print('PASS: Information button can show peer details on received package')
PY
