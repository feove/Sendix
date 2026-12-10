#!/usr/bin/env python3
"""Install M21 on Sendix M20. Run from the repository root."""
from pathlib import Path

src = Path('frontend/src')
app, api = src / 'App.tsx', src / 'api.ts'
if not all((src / name).is_file() for name in ['App.tsx','api.ts','ReceivedImage.tsx','ReceivedImage.css']):
    raise SystemExit('Extract the complete M21 ZIP in the Sendix root first.')
row = '            <span className="fileName">{attachment.filename} <small className="muted">· {formatSize(attachment.sizeBytes)}</small></span>'
updated = '''            {isPreviewImage(attachment) ?
              <ReceivedImage key={transfer.id + attachment.id} transferId={transfer.id} file={attachment}
                language={language} size={formatSize(attachment.sizeBytes)}/> :
              <span className="fileName">{attachment.filename} <small className="muted">· {formatSize(attachment.sizeBytes)}</small></span>}'''
imports = """import ReceivedImage from './ReceivedImage';
import { isPreviewImage } from './api';
import './App.css';"""
anchor = 'export async function downloadFile(id: string, attachment: Attachment) {'
helper = """export function isPreviewImage(file: Attachment): boolean {
  return ['image/jpeg', 'image/png', 'image/webp'].includes(file.mediaType);
}

export async function fetchPreview(id: string, file: Attachment, signal: AbortSignal): Promise<Blob> {
  if (!isPreviewImage(file)) throw new Error('Unsupported preview type');
  const response = await checked(`/transfers/${id}/files/${file.id}`, { signal });
  // Spring serves downloads as octet-stream. Use the validated attachment type.
  const data = await response.blob();
  return data.slice(0, data.size, file.mediaType);
}

""" + anchor
changes = {}
for path, old, new in [(app,"import './App.css';",imports),(app,row,updated),(api,anchor,helper)]:
    source = changes.get(path, path.read_text(encoding='utf-8'))
    if new in source:
        continue
    if source.count(old) != 1 or new.splitlines()[0] in source:
        raise SystemExit(f'Unexpected M20 source in {path}. No files patched.')
    changes[path] = source.replace(old, new, 1)
for path, text in changes.items():
    path.write_text(text, encoding='utf-8')
print('M21 installed.' if changes else 'M21 already installed. No changes made.')
