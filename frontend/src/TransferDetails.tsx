import type { DeviceInfo } from './api';
import { translate, type Language } from './i18n';

export function WaitingDots() {
  return <span className="waitingDots" aria-hidden="true">
    <i/><i/><i/>
  </span>;
}

/** Visual 60-second countdown; the transfer expiry remains enforced by Spring Boot. */
export function PatternWatch({ seconds, label }: { seconds: number; label: string }) {
  const circumference = 2 * Math.PI * 36;
  const bounded = Math.min(60, Math.max(0, seconds));
  return <div className="patternWatch" role="timer" aria-label={label}>
    <svg className="patternWatchSvg" viewBox="0 0 100 100" aria-hidden="true">
      <circle className="patternWatchTrack" cx="50" cy="50" r="36"/>
      <circle className="patternWatchFill" cx="50" cy="50" r="36"
        strokeDasharray={circumference} strokeDashoffset={circumference * (1 - bounded / 60)}
        transform="rotate(-90 50 50)"/>
    </svg>
    <div className="patternWatchFace"><strong>{bounded}</strong><span>s</span></div>
  </div>;
}

export function DeviceCard({ title, info, language }: { title: string; info: DeviceInfo | null; language: Language }) {
  const t = (key: string, ...args: (number | string)[]) => translate(language, key, ...args);
  return <div className="deviceCard">
    <strong>{title}</strong>
    {info ? <>
      <span>{info.deviceType} · {info.operatingSystem}</span>
      <span>{info.browser} · {info.timezone}</span>
      <span>{info.locationLabel ? t('sharedLocation', info.locationLabel) : t('notShared')}</span>
    </> : <span className="muted">{t('unknownDevice')}</span>}
  </div>;
}
