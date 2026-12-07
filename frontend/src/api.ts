export type TransferStatus = 'WAITING_FOR_RECEIVER' | 'WAITING_FOR_CONFIRMATION' | 'TRANSFERRING' | 'AVAILABLE' | 'CANCELLED' | 'EXPIRED';
export type Transfer = { id: string; code: string | null; status: TransferStatus; expiresAt: string; senderConfirmed: boolean; receiverConfirmed: boolean };
export type PairResult = { transferId: string; status: TransferStatus };

async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(`/api${path}`, { ...options, credentials: 'same-origin' });
  if (!response.ok) {
    let reason = `HTTP ${response.status}`;
    try {
      const data: { detail?: string; message?: string; error?: string } = await response.json();
      reason += `: ${data.detail || data.message || data.error || 'Request failed'}`;
    } catch { /* Plain HTTP error response. */ }
    throw new Error(reason);
  }
  return response.json() as Promise<T>;
}

let sessionInitialization: Promise<void> | null = null;
export function ensureSession(): Promise<void> {
  if (!sessionInitialization) {
    sessionInitialization = (async () => {
      const check = await fetch('/api/sessions/me', { credentials: 'same-origin' });
      if (check.ok) return;
      if (check.status !== 401) throw new Error(`Session check failed: HTTP ${check.status}`);
      await api('/sessions', { method: 'POST' });
    })().catch((error: unknown) => {
      sessionInitialization = null;
      throw error;
    });
  }
  return sessionInitialization;
}
export const createTransfer = () => api<Transfer>('/transfers', { method: 'POST' });
export const getTransfer = (id: string) => api<Transfer>(`/transfers/${id}`);
export const pairTransfer = (code: string) => api<PairResult>('/transfers/pair', {
  method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }),
});
export const confirmTransfer = (id: string) => api(`/transfers/${id}/confirm`, { method: 'POST' });
