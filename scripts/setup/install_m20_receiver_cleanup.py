#!/usr/bin/env python3
"""Hide redundant AVAILABLE status on receiver when package content has loaded.

Safe/idempotent: verifies known M20 anchors before modifying App.tsx.
"""
from pathlib import Path
import sys

source = Path('frontend/src/App.tsx')
if not source.is_file():
    raise SystemExit('Run from the Sendix repository root (frontend/src/App.tsx not found).')
text = source.read_text(encoding='utf-8')
old_status = '{transfer && <section className="surface statusBox">'
new_status = "{transfer && !(mode === 'receive' && transfer.status === 'AVAILABLE' && loadedId === transfer.id) && <section className=\"surface statusBox\">"
old_inbox = '''        {mode === 'receive' && transfer?.status === 'AVAILABLE' && <section className="surface inbox">
          <h3>{t('received')}</h3>'''
new_inbox = '''        {mode === 'receive' && transfer?.status === 'AVAILABLE' && <section className="surface inbox">
          <h3>{t('received')}</h3>
          {deviceInfoOpen && loadedId === transfer.id && <>
            <div id="sendix-device-details" className="deviceGrid">
              <DeviceCard title={t('sender')} info={devices.sender} language={language}/>
              <DeviceCard title={t('youReceiver')} info={devices.receiver} language={language}/>
            </div>
            <p className="muted caption">{t('peerHint')}</p>
          </>}'''

if new_status in text and new_inbox in text:
    print('M20 receiver status cleanup already installed. No changes made.')
    sys.exit(0)
if text.count(old_status) != 1 or text.count(old_inbox) != 1:
    raise SystemExit('M20 receiver cleanup: source differs from the expected M20 UI. No changes made. Check App.tsx around statusBox/inbox.')
if new_status in text or new_inbox in text:
    raise SystemExit('M20 receiver cleanup: partial changes detected. No changes made.')
if text.count('id="sendix-device-details" className="deviceGrid"') != 1:
    raise SystemExit('M20 receiver cleanup: unexpected device-info structure. No changes made.')
text = text.replace(old_status, new_status, 1).replace(old_inbox, new_inbox, 1)
source.write_text(text, encoding='utf-8')
print('Updated frontend/src/App.tsx: hide receiver AVAILABLE status once content is loaded; preserve Information toggle.')
