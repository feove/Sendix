#!/usr/bin/env python3
"""Apply an idempotent, CSS-only typography refresh to Sendix.

Requires: npm install @fontsource-variable/dm-sans (in frontend).
"""
from pathlib import Path

root = Path(__file__).resolve().parents[2]
css = root / "frontend" / "src" / "App.css"
if not css.is_file():
    raise SystemExit(f"Missing {css}. Run this script from a Sendix checkout.")

original = css.read_text(encoding="utf-8")
font_import = "@import '@fontsource-variable/dm-sans/wght.css';"
start = "/* SENDIX_FONT_REFRESH_START */"
end = "/* SENDIX_FONT_REFRESH_END */"

if font_import not in original:
    original = font_import + "\n" + original

# Replace only this managed style block when the script is rerun.
if start in original and end in original:
    before, remainder = original.split(start, 1)
    _, after = remainder.split(end, 1)
    original = before.rstrip() + after

managed = '''
/* SENDIX_FONT_REFRESH_START */
/* DM Sans is bundled by Vite. Keep transfer codes in monospace. */
:root {
  font-family: 'DM Sans Variable', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  font-optical-sizing: auto;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}
.brand {
  font-weight: 750;
  letter-spacing: -0.055em;
}
h1 {
  font-weight: 740;
  letter-spacing: -0.052em;
  line-height: 1.11;
}
.panelTitle { letter-spacing: -0.04em; }
.choice strong { font-weight: 700; letter-spacing: -0.035em; }
.statusTitle h2, .inbox h3 { letter-spacing: -0.025em; }
.primary, .outlineButton { font-weight: 650; }
.fieldLabel { font-weight: 650; }
/* SENDIX_FONT_REFRESH_END */
'''
css.write_text(original.rstrip() + "\n\n" + managed.lstrip(), encoding="utf-8")
print("Updated frontend/src/App.css — DM Sans + cleaner heading/button typography.")
print("Only font styling changed; layout, colors and pairing-code monospace were preserved.")
