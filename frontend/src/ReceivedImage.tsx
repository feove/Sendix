import { useEffect, useRef, useState, type CSSProperties } from 'react';
import { fetchPreview, type Attachment } from './api';
import type { Language } from './i18n';
import './ReceivedImage.css';

const labels = {
  en: ['Preview image', 'Loading preview…', 'Preview unavailable'],
  fr: ['Aperçu de l’image', 'Chargement de l’aperçu…', 'Aperçu indisponible'],
  'zh-CN': ['预览图片', '正在加载预览…', '无法预览图片'],
};

type Props = {
  transferId: string;
  file: Attachment;
  language: Language;
  size: string;
};

export default function ReceivedImage({ transferId, file, language, size }: Props) {
  const [label, loading, failed] = labels[language];
  const trigger = useRef<HTMLButtonElement>(null);
  const cached = useRef<Blob | null>(null);
  const [position, setPosition] = useState<CSSProperties | null>(null);
  const [src, setSrc] = useState('');
  const [error, setError] = useState(false);
  const open = position !== null;

  function show() {
    if (open || !trigger.current) return;
    const rect = trigger.current.getBoundingClientRect();
    const width = Math.min(304, window.innerWidth - 24);
    const above = rect.top > window.innerHeight - rect.bottom;
    const space = above ? rect.top : window.innerHeight - rect.bottom;
    setError(false);
    setSrc('');
    setPosition({
      width, height: Math.min(224, Math.max(48, space - 22)),
      left: Math.max(12, Math.min(rect.left, window.innerWidth - width - 12)),
      ...(above ? { bottom: window.innerHeight - rect.top + 10 } : { top: rect.bottom + 10 }),
    });
  }

  useEffect(() => {
    if (!open) return;
    const controller = new AbortController();
    const { signal } = controller;
    let url = '';
    const close = () => setPosition(null);
    window.addEventListener('resize', close, { signal });
    window.addEventListener('scroll', close, { capture: true, signal });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); }, { signal });
    document.addEventListener('pointerdown', e => {
      if (!trigger.current?.contains(e.target as Node)) close();
    }, { signal });

    // Avoid fetching full attachments when the pointer just crosses the list.
    const timer = window.setTimeout(async () => {
      try {
        const blob = cached.current ?? await fetchPreview(transferId, file, signal);
        if (signal.aborted) return;
        cached.current = blob;
        url = URL.createObjectURL(blob);
        setSrc(url);
      } catch {
        if (!signal.aborted) setError(true);
      }
    }, cached.current ? 0 : 180);
    return () => {
      window.clearTimeout(timer);
      controller.abort();
      if (url) URL.revokeObjectURL(url);
    };
  }, [open, transferId, file]);

  return <span className="fileName receivedImage">
    <button type="button" ref={trigger} className="imageTrigger"
      aria-label={label + ' · ' + file.filename} aria-expanded={open}
      onPointerEnter={e => { if (e.pointerType === 'mouse') show(); }}
      onPointerLeave={e => { if (e.pointerType === 'mouse') setPosition(null); }}
      onFocus={e => { if (e.currentTarget.matches(':focus-visible')) show(); }}
      onBlur={() => setPosition(null)}
      onClick={() => open ? setPosition(null) : show()}>
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
        strokeWidth="1.7" strokeLinejoin="round" aria-hidden="true">
        <rect x="3" y="3" width="18" height="18" rx="4"/>
        <circle cx="9" cy="9" r="1.6"/>
        <path d="m3 17 5-4 3 2 5-6 5 6"/>
      </svg>
      <span>{file.filename}</span>
    </button>
    <small className="muted">{size}</small>
    {position && <span className="imagePopover" role="status" style={position}>
      {error ? failed : !src ? loading :
        <img src={src} alt={file.filename} onError={() => { cached.current = null; setError(true); }}/>}
    </span>}
  </span>;
}
