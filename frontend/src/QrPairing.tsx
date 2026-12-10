import { useEffect, useEffectEvent, useRef, useState, type ReactNode } from 'react';
import { QRCodeSVG } from 'qrcode.react';
import type { Language } from './i18n';
import './QrPairing.css';

import { scanEnd } from './scanResume';
import { qrText } from './qrText';

export function QrIcon() {
  return <svg width="20" height="20" aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
    <path d="M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h3v3h4m-7 0v4h3m4-8v2m0 4v3"/>
  </svg>;
}

export function Ticket({ ticket, language }: {ticket: string; language: Language}) {
  return <>
    <p className="patternHelp">{qrText[language].offer}</p>
    <QRCodeSVG className="qrPaper" value={'sendix:v1:' + ticket} size={296} level="M"
      marginSize={4} bgColor="#ffffff" fgColor="#101927" title={qrText[language].show}/>
  </>;
}

type Props = {
  language: Language;
  watch: (seconds: number) => ReactNode;
  onTicket: (ticket: string) => void;
  onTimeout: () => void;
  onCancel: () => void;
};

export function Scanner({ language, watch, onTicket, onTimeout, onCancel }: Props) {
  const label = qrText[language];
  const video = useRef<HTMLVideoElement>(null);
  const photo = useRef<HTMLInputElement>(null);
  const [seconds, setSeconds] = useState(60);
  const canStream = window.isSecureContext && typeof navigator.mediaDevices?.getUserMedia === 'function';
  const [fallback, setFallback] = useState(!canStream);
  const [invalid, setInvalid] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [reading, setReading] = useState(false);
  const library = useRef<HTMLInputElement>(null);
  const accept = useEffectEvent(onTicket);
  const expire = useEffectEvent(onTimeout);

  useEffect(() => {
    const end = scanEnd() || Date.now() + 60000;
    const player = video.current!;
    const inputs = [photo.current!, library.current!];
    const canvas = document.createElement('canvas');
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    let stream: MediaStream | undefined;
    let stopped = false;
    let frame = 0;
    let timer = 0;
    function release() {
      window.clearTimeout(frame);
      stream?.getTracks().forEach(track => track.stop());
      stream = undefined;
      player.srcObject = null;
    }
    function stop() {
      stopped = true;
      window.clearInterval(timer);
      release();
    }
    function active() {
      if (stopped) return false;
      if (Date.now() < end) return true;
      stop();
      expire();
      return false;
    }
    timer = window.setInterval(() => {
      if (active()) setSeconds(Math.ceil((end - Date.now()) / 1000));
    }, 200);

    const decoder = import('jsqr').then(m => m.default).catch(() => null);
    async function decode(source: CanvasImageSource, width: number, height: number, still: boolean) {
      const read = await decoder;
      if (!active()) return;
      if (!ctx || !read) throw new Error('Decoder unavailable');
      // Try the complete photo, then the center at higher effective resolution.
      // Bound the canvas allocation even for multi-megapixel phone images.
      for (const crop of still ? [1, 0.68, 0.38] : [1]) {
        const w = width * crop, h = height * crop;
        const ratio = Math.min(1, (still ? 1280 : 800) / Math.max(w, h));
        canvas.width = Math.max(1, Math.round(w * ratio));
        canvas.height = Math.max(1, Math.round(h * ratio));
        ctx.drawImage(source, (width - w) / 2, (height - h) / 2, w, h, 0, 0, canvas.width, canvas.height);
        const pixels = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const text = read(pixels.data, pixels.width, pixels.height, { inversionAttempts: 'dontInvert' })?.data;
        const match = /^sendix:v1:([A-Za-z0-9_-]{43})$/.exec(text ?? '');
        if (match && active()) {
          stop();
          accept(match[1]);
          return;
        }
        if (text && !still) setInvalid(true);
      }
      if (still && active()) setInvalid(true);
    }
    function unavailable() {
      if (!active()) return;
      release();
      setFallback(true);
    }
    async function scan() {
      if (!active()) return;
      try {
        if (player.readyState >= 2 && player.videoWidth && !document.hidden) {
          await decode(player, player.videoWidth, player.videoHeight, false);
        }
        if (active()) frame = window.setTimeout(scan, 160);
      } catch { unavailable(); }
    }
    async function start() {
      if (!active()) return;
      try {
        const camera = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 } }, audio: false,
        });
        if (!active()) {
          camera.getTracks().forEach(track => track.stop());
          return;
        }
        stream = camera;
        player.srcObject = camera;
        await player.play();
        if (active()) { setPlaying(true); void scan(); }
      } catch { unavailable(); }
    }
    async function readPhoto(event: Event) {
      const input = event.currentTarget as HTMLInputElement;
      const file = input.files?.[0];
      input.value = '';
      if (!file || !active()) return;
      setReading(true);
      setInvalid(false);
      try {
        if (typeof createImageBitmap === 'function') {
          const bitmap = await createImageBitmap(file, { resizeWidth: 1600, resizeQuality: 'high' })
            .catch(() => null);
          if (bitmap) {
            try { if (active()) await decode(bitmap, bitmap.width, bitmap.height, true); }
            finally { bitmap.close(); }
            return;
          }
        }
        const url = URL.createObjectURL(file);
        try {
          const image = new Image();
          image.src = url;
          await image.decode();
          if (active()) await decode(image, image.naturalWidth, image.naturalHeight, true);
        } finally { URL.revokeObjectURL(url); }
      } catch { if (active()) setInvalid(true); }
      finally { if (active()) setReading(false); }
    }
    inputs.forEach(input => input.addEventListener('change', readPhoto));
    // A native camera picker can temporarily hide a tab. Keep its deadline
    // and its input listeners alive so the returning photo can be processed.
    function leave() {
      if (!stopped && stream) {
        release();
        setPlaying(false);
        setFallback(true);
      }
    }
    function resume() { if (active()) setSeconds(Math.ceil((end - Date.now()) / 1000)); }
    window.addEventListener('pagehide', leave);
    window.addEventListener('pageshow', resume);
    const startTimer = canStream ? window.setTimeout(start, 0) : 0;
    return () => {
      window.clearTimeout(startTimer);
      inputs.forEach(input => input.removeEventListener('change', readPhoto));
      window.removeEventListener('pagehide', leave);
      window.removeEventListener('pageshow', resume);
      stop();
    };
  }, [canStream]);

  return <section className="surface qrPanel">
    <p className="patternHelp">{fallback ? label.blocked : playing ? label.point : label.opening}</p>
    <div className={playing ? "scanWindow" : "scanWindow scanPending"} hidden={fallback}>
      <video ref={video} muted playsInline autoPlay aria-label={label.scan}/>
      <div className="scanGuide" aria-hidden="true"><i/></div>
    </div>
    <input hidden ref={photo} type="file" accept="image/*" capture="environment"/>
    <input hidden ref={library} type="file" accept="image/*"/>
    {fallback && <div className="qrPhotoActions">
      <button type="button" className="primary qrButton" disabled={reading} onClick={() => photo.current?.click()}>
        <QrIcon/>{label.photo}
      </button>
      <button type="button" className="outlineButton" disabled={reading} onClick={() => library.current?.click()}>{label.gallery}</button>
    </div>}
    {reading && <p role="status">{label.reading}</p>}
    {invalid && <p role="status" className="muted">{label.invalid}</p>}
    {watch(seconds)}
    <button className="outlineButton" onClick={onCancel}>{label.back}</button>
  </section>;
}
