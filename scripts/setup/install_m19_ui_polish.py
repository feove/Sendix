#!/usr/bin/env python3
"""M19 UI polish: collapsible syntax preview and balanced hex+watch layout.

Safely apply only to the Sendix M19 sources, without modifying secrets/backend.
"""
from pathlib import Path
import os
import re
import tempfile

ROOT = Path(__file__).resolve().parents[2]
updates: dict[Path, str] = {}

src = ROOT / 'frontend/src/CodeSnippet.tsx'
css = ROOT / 'frontend/src/CodeSnippet.css'
appcss = ROOT / 'frontend/src/App.css'
for file in (src, css, appcss):
    if not file.is_file():
        raise SystemExit(f'M19 UI polish: missing {file.relative_to(ROOT)}')

s = src.read_text(encoding='utf-8')
c = css.read_text(encoding='utf-8')
a = appcss.read_text(encoding='utf-8')
if 'sendix-m19-ui-polish' in s or 'sendix-m19-ui-polish' in c or 'sendix-m19-ui-polish' in a:
    raise SystemExit('M19 UI polish already installed. Nothing changed.')
if "import { useMemo } from 'react';" not in s:
    raise SystemExit('M19 UI polish: CodeSnippet React import changed; no changes made.')
if not all(k in s for k in ('export function CodePreview(', 'export default function CodeSnippetEditor(', 'sendixCodePre')):
    raise SystemExit('M19 UI polish: CodeSnippet component layout changed; no changes made.')
if '.sendixCodePreview' not in c:
    raise SystemExit('M19 UI polish: code preview styles missing; no changes made.')
if '.sendixHexLayout' not in a or '.sendixHexPanel' not in a:
    raise SystemExit('M19 UI polish: M19 hex screen styles missing; no changes made.')

s = s.replace("import { useMemo } from 'react';", "import { useId, useMemo, useState } from 'react';", 1)
replacement = '''// sendix-m19-ui-polish: Both sender and receiver may collapse the code preview.
export function CodePreview({source, language}: {source: string; language: string}) {
  const [expanded, setExpanded] = useState(true);
  const previewId = useId();
  const lines = useMemo(() => source.replace(/\\r\\n?/g, '\\n').split('\\n'), [source]);
  return <div className="sendixCodePreviewWrapper">
    <div className="sendixCodePreviewToolbar">
      <span className="sendixCodePreviewLanguage">{language}</span>
      <button type="button" className="sendixCodePreviewToggle"
        aria-expanded={expanded} aria-controls={previewId}
        onClick={() => setExpanded(current => !current)}>
        <svg width="15" height="15" viewBox="0 0 24 24" aria-hidden="true"
          fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          {expanded ? <path d="m18 15-6-6-6 6"/> : <path d="m6 9 6 6 6-6"/>}
        </svg>
        {expanded ? 'Hide preview' : 'Show preview'}
      </button>
    </div>
    {expanded && <div className="sendixCodePreview" id={previewId}
      role="region" aria-label={`${language} code preview`}>
      <div className="sendixCodePre">{lines.map((line, i) => <div className="sendixCodeLine" key={i}>
        <span className="sendixCodeLineNumber" aria-hidden="true">{i + 1}</span>
        <code>{coloredLine(line, language)}</code>
      </div>)}</div>
    </div>}
  </div>;
}

'''
pat = r'export function CodePreview\(\{source, language\}: \{source: string; language: string\}\) \{.*?\n\}\n\n(?=export default function CodeSnippetEditor)'
s, n = re.subn(pat, lambda match: replacement, s, count=2, flags=re.S)
if n != 1:
    raise SystemExit(f'M19 UI polish: CodePreview replace expected once, got {n}; no changes made.')
updates[src] = s

c += '''
/* sendix-m19-ui-polish: softer preview with a compact, accessible hide/show control. */
.sendixCodePreviewWrapper { margin:12px 0 0; overflow:hidden; border:1px solid var(--border); border-radius:12px; }
.sendixCodePreviewToolbar { display:flex; align-items:center; justify-content:space-between; gap:12px; padding:7px 10px 7px 14px; background:var(--surface); }
.sendixCodePreviewLanguage { font:750 11px/1.4 ui-monospace,SFMono-Regular,Consolas,monospace; text-transform:uppercase; color:var(--muted); }
.sendixCodePreviewToggle { display:inline-flex; align-items:center; justify-content:center; gap:5px; padding:6px 9px; border:1px solid var(--border); border-radius:8px; font:650 12px/1.3 system-ui,sans-serif; color:var(--text); background:var(--surface); cursor:pointer; white-space:nowrap; }
.sendixCodePreviewToggle:hover { border-color:var(--primary); }
.sendixCodePreviewToggle:focus-visible { outline:2px solid var(--primary); outline-offset:2px; }
.sendixCodePreview { margin:0; border-radius:0; background:#35465e; color:#edf3fc; }
.sendixCodePreview .sendixCodePre { max-height:360px; }
.sendixCodeLineNumber { color:#bac7d9; border-color:#61738b; }
.sendixCodeLine code { color:#edf3fc; }
.codeToken-keyword { color:#dfc6ff; }
.codeToken-string { color:#baf1c7; }
.codeToken-comment { color:#c2cfdf; }
.codeToken-number { color:#ffe0a0; }
'''
updates[css] = c

a += '''
/* sendix-m19-ui-polish: center the 2-digit code, with watch centered in right gutter. */
.sendixHexPanel .sendixHexLayout {
  display:grid;
  grid-template-columns:minmax(0,1fr) minmax(0,max-content) minmax(0,1fr);
  align-items:center;
  width:100%;
  gap:0;
  margin:18px auto;
}
.sendixHexLayout::before { content:""; grid-column:1; }
.sendixHexLayout > .sendixHexValue,
.sendixHexLayout > .sendixHexInput { grid-column:2; justify-self:center; min-width:0; }
.sendixHexLayout > .sendixHexValue {
  display:inline-flex;
  align-items:center;
  justify-content:center;
  box-sizing:border-box;
  min-width:2.8ch;
  padding:12px 18px;
  border:1px solid var(--border);
  border-radius:14px;
  background:var(--surface);
  letter-spacing:.09em;
  padding-left:calc(18px + .09em);
}
.sendixHexLayout > .sendixHexInput { letter-spacing:.09em; padding-left:calc(14px + .09em); }
.sendixHexLayout > .patternWatch {
  grid-column:3;
  justify-self:center;
  width:min(94px,86%);
  height:auto;
  aspect-ratio:1;
  flex:none;
}
/* A muted blue-gray ring keeps countdown visible without a harsh primary outline. */
.patternWatchTrack { stroke:#d4dce6; stroke-width:5; }
.patternWatchFill { stroke:#8ea3c2; stroke-width:5; }
.app[data-theme="dark"] .patternWatchTrack { stroke:#4c5b6d; }
.app[data-theme="dark"] .patternWatchFill { stroke:#a6bad6; }
@media (max-width:440px) {
  .sendixHexPanel .sendixHexLayout { margin:14px auto; }
  .sendixHexLayout > .sendixHexValue { padding:10px 12px; padding-left:calc(12px + .09em); font-size:clamp(28px,9vw,42px); }
  .sendixHexLayout > .sendixHexInput { padding-left:calc(10px + .09em); font-size:clamp(25px,8vw,38px); }
  .sendixHexLayout > .patternWatch { width:min(70px,94%); height:auto; }
}
'''
updates[appcss] = a

# Only write after all anchors have passed. Atomic per-file replacement.
for path, content in updates.items():
    fd, temp = tempfile.mkstemp(dir=path.parent, prefix='.sendix-m19-ui-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as handle:
            handle.write(content)
        os.chmod(temp, path.stat().st_mode)
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)
    print('Updated:', path.relative_to(ROOT))
print('M19 UI polish applied. Run frontend build and UI smoke test before committing.')
