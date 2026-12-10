// Remember only the scanner deadline. Never persist the photo or QR ticket.
const key = 'sendix.scanEnd.v1';

export function rememberScan(deadline: number | null) {
  try {
    if (deadline === null) sessionStorage.removeItem(key);
    else sessionStorage.setItem(key, String(deadline));
  } catch { /* Private browsing can restrict storage. */ }
}

export function scanEnd(): number {
  try {
    const end = Number(sessionStorage.getItem(key));
    return Number.isFinite(end) && end > 0 && end <= Date.now() + 60000 ? end : 0;
  } catch { return 0; }
}

export function previousScan() {
  const end = scanEnd();
  if (!end) return null;
  return end > Date.now() ? 'active' : 'expired';
}
