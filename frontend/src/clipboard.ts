/** Copy with a legacy fallback for HTTP LAN hosts (not secure contexts). */
export async function copyText(value: string): Promise<boolean> {
  if (navigator.clipboard?.writeText) {
    try { await navigator.clipboard.writeText(value); return true; }
    catch { /* Fall back below */ }
  }
  const input = document.createElement('textarea');
  input.value = value;
  input.setAttribute('readonly', '');
  input.style.position = 'fixed';
  input.style.opacity = '0';
  input.style.left = '-9999px';
  document.body.appendChild(input);
  input.focus();
  input.select();
  let success = false;
  try { success = document.execCommand('copy'); }
  catch { success = false; }
  finally { input.remove(); }
  return success;
}
