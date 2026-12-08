#!/usr/bin/env python3
"""Small, atomic UI refinements for Sendix M17 with the Information toggle installed.

Modifies only the five expected frontend files and the earlier UI static regression test.
No secrets or database configuration are accessed.
"""
from pathlib import Path
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[2]
files = {}

def read(relative):
    path = ROOT / relative
    if not path.is_file():
        raise SystemExit(f'UI polish: required source missing: {relative}. No changes applied.')
    return path.read_text(encoding='utf-8')

def replace_one(text, old, new, relative):
    if text.count(old) != 1:
        raise SystemExit(f'UI polish: expected one match, got {text.count(old)} in {relative}: {old[:85]!r}. No changes applied.')
    return text.replace(old, new, 1)

app_path = 'frontend/src/App.tsx'
app = read(app_path)
if 'm17-pattern-ui-polish-v3' in app:
    print('UI polish already installed — nothing to do.')
    raise SystemExit(0)
app = replace_one(app, '''          }, 1400);''', '''          }, 2000);''', app_path)
app = replace_one(app, '''          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && <button className="primary"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>{t('confirm')}</button>}''', '''          {transfer.status === 'WAITING_FOR_CONFIRMATION' && !mineConfirmed && <button className="primary confirmConnectionButton"
            disabled={busy || !devices.sender || !devices.receiver} onClick={confirm}>{t('confirm')}</button>}''', app_path)
app = app.replace('export default function App() {', '/* m17-pattern-ui-polish-v3 */\nexport default function App() {', 1)
files[app_path] = app

grid_path = 'frontend/src/PatternGrid.tsx'
grid = read(grid_path)
grid = replace_one(grid, '''/** Drag a single uninterrupted line across nodes; mouse, touch, stylus and keyboard. */''',
                   '''/** Build a persistent path with taps, clicks or drags. Reset is handled by the parent. */''', grid_path)
grid = replace_one(grid, '''    drawing.current = true;
    svg.current?.setPointerCapture(event.pointerId);
    pathRef.current = [];
    onChange([index]);
    pathRef.current = [index];
    setCursor(point);''', '''    // Keep the previous path when starting another drag or clicking a new dot.
    // Reset and successful pairing are the only actions that clear the pattern.
    drawing.current = true;
    svg.current?.setPointerCapture(event.pointerId);
    append(index);
    setCursor(point);''', grid_path)
files[grid_path] = grid

i18n_path = 'frontend/src/i18n.ts'
i18n = read(i18n_path)
i18n = replace_one(i18n, "patternOrderHint: 'Colored dots are numbered in order (1 = start).'", "patternOrderHint: 'Numbers show the drawing order.'", i18n_path)
i18n = replace_one(i18n, "patternOrderHint: 'Les points colorés sont numérotés dans l’ordre (1 = départ).'", "patternOrderHint: 'Les chiffres indiquent l’ordre du tracé.'", i18n_path)
i18n = replace_one(i18n, "patternHelp: 'Connect 6–9 different dots in one gesture, with at least two turns. You can redraw it.'", "patternHelp: 'Connect 6–9 dots. Turn at least twice. You can lift your finger.'", i18n_path)
i18n = replace_one(i18n, "patternHelp: 'Relie 6 à 9 points différents d’un geste, avec au moins deux changements de direction.'", "patternHelp: 'Relie 6 à 9 points. Tourne au moins deux fois. Tu peux relâcher.'", i18n_path)
files[i18n_path] = i18n

app_css_path = 'frontend/src/App.css'
app_css = read(app_css_path)
if '/* M17 pattern UI polish v3 */' in app_css:
    raise SystemExit('UI polish: CSS already applied; source state inconsistent. No changes applied.')
app_css += '''

/* M17 pattern UI polish v3 — typography/spacing only. */
.statusTitle h2 {
  font-size: clamp(15px, 1.45vw, 17px);
  line-height: 1.35;
  letter-spacing: 0.005em;
  font-weight: 750;
}
/* Give the confirmation button comfortable breathing room from the status/device rows. */
.confirmConnectionButton {
  margin-top: 24px;
}
'''
files[app_css_path] = app_css

grid_css_path = 'frontend/src/PatternGrid.css'
grid_css = read(grid_css_path)
if '/* M17 crisp gesture dots v3 */' in grid_css:
    raise SystemExit('UI polish: dot styles already applied; source state inconsistent. No changes applied.')
grid_css += '''

/* M17 crisp gesture dots v3 — solid SVG shapes, no glow or opacity blur. */
.patternTrace {
  stroke-width: 4;
  stroke-linecap: round;
  opacity: 1;
  filter: none;
}
.patternTail {
  stroke-width: 3;
  stroke-dasharray: 4 6;
  opacity: .55;
  filter: none;
}
.patternDot {
  fill: var(--surface);
  stroke: var(--muted);
  stroke-width: 2.1;
  opacity: 1;
  filter: none;
}
.patternSelected {
  stroke-width: 2.2;
  opacity: 1;
  filter: none;
}
.patternStepNumber {
  font-weight: 800;
  opacity: 1;
  filter: none;
}
.patternStartRing {
  stroke-width: 2.2;
  opacity: 1;
  filter: none;
}
'''
files[grid_css_path] = grid_css

# The earlier static regression check expects the old 1400ms constant. Keep it current.
test_path = 'scripts/tests/test_ui_refinements.sh'
existing_test = ROOT / test_path
if existing_test.is_file():
    test = read(test_path)
    test = replace_one(test, "and '1400' in app", "and '2000' in app", test_path)
    files[test_path] = test

# Preflight checks succeeded: write updates via sibling temp files and atomic replace.
for relative, contents in files.items():
    destination = ROOT / relative
    fd, temporary = tempfile.mkstemp(prefix='.sendix-ui-', dir=destination.parent)
    try:
        os.chmod(temporary, destination.stat().st_mode & 0o777)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(contents)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    print(f'Updated: {relative}')
print('Success: 2s wrong-pattern message, extra confirmation spacing, smaller status, persistent path, crisp dots, simpler instructions.')
