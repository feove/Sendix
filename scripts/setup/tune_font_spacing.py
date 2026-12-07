#!/usr/bin/env python3
"""Make Sendix DM Sans typography more open without changing layout or colors.

Edits only the managed block installed by install_font_refresh.py.
Safe to rerun; does not read secrets or .env.
"""
from pathlib import Path

root = Path(__file__).resolve().parents[2]
css = root / 'frontend' / 'src' / 'App.css'
if not css.is_file():
    raise SystemExit(f'Missing {css}; run from the Sendix repository.')

start_marker = '/* SENDIX_FONT_REFRESH_START */'
end_marker = '/* SENDIX_FONT_REFRESH_END */'
content = css.read_text(encoding='utf-8')
if content.count(start_marker) != 1 or content.count(end_marker) != 1:
    raise SystemExit('Expected one managed DM Sans block. Run install_font_refresh.py first.')
start = content.index(start_marker)
end = content.index(end_marker, start) + len(end_marker)

updated = '''/* SENDIX_FONT_REFRESH_START */
/* DM Sans — open, readable tracking inspired by modern creative tools. */
:root {
  font-family: 'DM Sans Variable', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-optical-sizing: auto;
  letter-spacing: 0.012em;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
.brand {
  font-weight: 750;
  letter-spacing: 0.015em;
}
h1 {
  font-weight: 740;
  letter-spacing: 0.012em;
  line-height: 1.13;
}
.panelTitle { letter-spacing: 0.012em; }
.choice strong { font-weight: 700; letter-spacing: 0.012em; }
.statusTitle h2, .inbox h3 { letter-spacing: 0.012em; }
.primary, .outlineButton { font-weight: 650; letter-spacing: 0.02em; }
.fieldLabel { font-weight: 650; letter-spacing: 0.025em; }
/* Keep transfer codes, text inputs, and filename identifiers at their existing tracking. */
.pairingDigits, .pairingInput { font-family: ui-monospace, 'SFMono-Regular', monospace; }
/* SENDIX_FONT_REFRESH_END */'''

new_content = content[:start] + updated + content[end:]
css.write_text(new_content, encoding='utf-8')
print('Updated DM Sans tracking: headings, brand, buttons, labels, and body.')
print('Pairing-code spacing and all layout/color settings preserved.')
