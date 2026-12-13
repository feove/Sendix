import JSZip from 'jszip';

export type TransferStatus = 'WAITING_FOR_RECEIVER' | 'WAITING_FOR_CONFIRMATION' | 'TRANSFERRING' | 'AVAILABLE' | 'CANCELLED' | 'EXPIRED';
export type Transfer = { id: string; code: string | null; status: TransferStatus; expiresAt: string; senderConfirmed: boolean; receiverConfirmed: boolean; verificationRequired: boolean };
export type PairResult = { transferId: string; status: TransferStatus };
export type DeviceInfo = { deviceType: string; browser: string; operatingSystem: string; timezone: string; locationLabel: string | null };
export type DevicePair = { sender: DeviceInfo | null; receiver: DeviceInfo | null };
export type TextItem = { id: string; text: string; createdAt: string };
export type Attachment = { id: string; filename: string; mediaType: string; sizeBytes: number };
export type CodeSnippetDraft = { title: string; language: string; code: string };
export type CodeItem = CodeSnippetDraft & { id: string; createdAt: string };

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = 'ApiError';
  }
}

async function checked(path: string, options: RequestInit = {}): Promise<Response> {
  const response = await fetch(`/api${path}`, { ...options, credentials: 'same-origin' });
  if (!response.ok) {
    let reason = `HTTP ${response.status}`;
    try {
      const data: { detail?: string; message?: string; error?: string } = await response.json();
      reason += `: ${data.detail || data.message || data.error || 'Request failed'}`;
    } catch { /* Non-JSON error */ }
    throw new ApiError(response.status, reason);
  }
  return response;
}
async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  return (await checked(path, options)).json() as Promise<T>;
}
async function connect(): Promise<void> {
  for (let attempt = 0; ; attempt++) {
    try {
      const signal = AbortSignal.timeout(15000);
      const response = await checked('/sessions/me', { signal, cache: 'no-store' })
        .catch(error => {
          if (error instanceof ApiError && error.status === 401) {
            return checked('/sessions', { method: 'POST', signal });
          }
          throw error;
        });
      // A sleeping host can return an HTML interstitial with status 200.
      if (!(await response.json())?.id) throw new Error('Missing session');
      return;
    } catch (error) {
      if (attempt >= 6 || (error instanceof ApiError && error.status < 500)) throw error;
      await new Promise(resolve => setTimeout(resolve, Math.min(10000, 2000 * 2 ** attempt)));
    }
  }
}

let sessionInitialization: Promise<void> | null = null;
export function ensureSession(): Promise<void> {
  if (!sessionInitialization) {
    sessionInitialization = connect().catch((error: unknown) => { sessionInitialization = null; throw error; });
  }
  return sessionInitialization;
}
export const createQr = () => api<{ transfer: Transfer; ticket: string }>('/transfers/qr', { method: 'POST' });
export const claimQr = (ticket: string) => api<Transfer>('/transfers/qr/claim', {
  method: 'POST', headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ ticket }), signal: AbortSignal.timeout(10000),
});
export const createTransfer = (pattern: string) => api<Transfer>('/transfers', {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pattern }),
});
export const getTransfer = (id: string) => api<Transfer>(`/transfers/${id}`);
export const pairTransfer = (pattern: string) => api<PairResult>('/transfers/pair', {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ pattern }),
});
export const verifyShortCode = (id: string, code: string) => api<Transfer>(`/transfers/${id}/verify-code`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }),
});
export const uploadCodes = (id: string, codes: CodeSnippetDraft[]) => api(`/transfers/${id}/codes`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ codes }),
});
export const getCodes = (id: string) => api<{ transferId: string; items: CodeItem[] }>(`/transfers/${id}/codes`);
export const confirmTransfer = (id: string) => api(`/transfers/${id}/confirm`, { method: 'POST' });
export const publishDevice = (id: string, info: DeviceInfo) => api<DevicePair>(`/transfers/${id}/devices/me`, {
  method: 'PUT', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(info),
});
export const getDevices = (id: string) => api<DevicePair>(`/transfers/${id}/devices`);
export const uploadTexts = (id: string, texts: string[]) => api(`/transfers/${id}/texts`, {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ texts }),
});
// Catch renamed or corrupted PNG files before sending any part of a package.
// The backend still checks file signatures on every upload.
export async function validateSelectedFiles(files: File[]): Promise<void> {
  const pngSignature = [137, 80, 78, 71, 13, 10, 26, 10];
  for (const file of files) {
    if (!/\.png$/i.test(file.name)) continue;
    const bytes = new Uint8Array(await file.slice(0, 8).arrayBuffer());
    if (bytes.length !== pngSignature.length || pngSignature.some((byte, index) => bytes[index] !== byte)) {
      throw new Error(`The file "${file.name}" is not a real PNG image. Export it as PNG or select the original JPEG/WebP file.`);
    }
  }
}

export function uploadFile(id: string, file: File) {
  const form = new FormData(); form.append('file', file);
  return api<Attachment>(`/transfers/${id}/files`, { method: 'POST', body: form });
}
export const completePackage = (id: string) => api(`/transfers/${id}/complete`, { method: 'POST' });
export const getTexts = (id: string) => api<{ transferId: string; items: TextItem[] }>(`/transfers/${id}/texts`);
export const getFiles = (id: string) => api<Attachment[]>(`/transfers/${id}/files`);
export function isPreviewImage(file: Attachment): boolean {
  return ['image/jpeg', 'image/png', 'image/webp'].includes(file.mediaType);
}

export async function fetchPreview(id: string, file: Attachment, signal: AbortSignal): Promise<Blob> {
  if (!isPreviewImage(file)) throw new Error('Unsupported preview type');
  const response = await checked(`/transfers/${id}/files/${file.id}`, { signal });
  // Spring serves downloads as octet-stream. Use the validated attachment type.
  const data = await response.blob();
  return data.slice(0, data.size, file.mediaType);
}

export async function downloadFile(id: string, attachment: Attachment) {
  const response = await checked(`/transfers/${id}/files/${attachment.id}`);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url; anchor.download = attachment.filename;
  document.body.appendChild(anchor); anchor.click(); anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

// Collects the received files into one ZIP so mobile browsers need only allow one download.
// File contents remain on this device; no new backend endpoint or ZIP upload is involved.
export async function downloadAllFiles(id: string, attachments: Attachment[]): Promise<void> {
  if (attachments.length < 2) return;
  const archive = new JSZip();
  const usedNames = new Set<string>();

  for (const attachment of attachments) {
    // Prevent ZIP folder paths or overwritten duplicate filenames.
    const cleanName = attachment.filename
      .replace(/[\\/]/g, '_')
      .replace(/[\x00-\x1f\x7f]/g, '')
      .replace(/^\.+/, '')
      .trim() || `attachment-${attachment.id}`;
    const lastDot = cleanName.lastIndexOf('.');
    const base = lastDot > 0 ? cleanName.slice(0, lastDot) : cleanName;
    const extension = lastDot > 0 ? cleanName.slice(lastDot) : '';
    let name = cleanName;
    let number = 2;
    while (usedNames.has(name.toLocaleLowerCase())) {
      name = `${base} (${number})${extension}`;
      number += 1;
    }
    usedNames.add(name.toLocaleLowerCase());

    const response = await checked(`/transfers/${id}/files/${attachment.id}`);
    archive.file(name, await response.blob());
  }

  const archiveBlob = await archive.generateAsync({
    type: 'blob', compression: 'DEFLATE', compressionOptions: { level: 3 },
  });
  const url = URL.createObjectURL(archiveBlob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = `sendix-${id.slice(0, 8)}.zip`;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  // Give mobile browsers time to start consuming the generated file.
  setTimeout(() => URL.revokeObjectURL(url), 60_000);
}

// Browser information is indicative, not reliable identity verification.
export function detectDevice(locationLabel: string): DeviceInfo {
  const ua = navigator.userAgent;
  const isPhone = /iPhone|iPod|Android.*Mobile/i.test(ua);
  const isTablet = !isPhone && /iPad|Android/i.test(ua);
  const deviceType = isPhone ? 'Phone' : isTablet ? 'Tablet' : 'Computer';
  let operatingSystem = 'Unknown OS';
  if (/iPhone|iPad|iPod/i.test(ua)) operatingSystem = 'iOS / iPadOS';
  else if (/Android/i.test(ua)) operatingSystem = 'Android';
  else if (/Windows/i.test(ua)) operatingSystem = 'Windows';
  else if (/Mac OS X|Macintosh/i.test(ua)) operatingSystem = 'macOS';
  else if (/Linux/i.test(ua)) operatingSystem = 'Linux';
  let browser = 'Other browser';
  if (/Firefox|FxiOS/i.test(ua)) browser = 'Firefox';
  else if (/Edg|EdgiOS/i.test(ua)) browser = 'Edge';
  else if (/OPR|Opera/i.test(ua)) browser = 'Opera';
  else if (/SamsungBrowser/i.test(ua)) browser = 'Samsung Internet';
  else if (/CriOS|Chrome|Chromium/i.test(ua)) browser = 'Chromium-based browser';
  else if (/Safari/i.test(ua)) browser = 'Safari';
  // Brave intentionally resembles Chromium in its user agent.
  return { deviceType, operatingSystem, browser,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || 'Unknown timezone',
    locationLabel: locationLabel.trim().slice(0, 80) || null };
}
