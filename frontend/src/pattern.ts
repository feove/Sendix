/** 3x3 row-major points: 0=A1, 1=B1, 2=C1 ... 8=C3. */
export const MIN_PATTERN_DOTS = 6;
export const MAX_PATTERN_DOTS = 9;
export type Pattern = number[];

export function extendPattern(path: Pattern, next: number): Pattern {
  if (!Number.isInteger(next) || next < 0 || next > 8 || path.includes(next)) return path;
  if (path.length === 0) return [next];
  const prev = path[path.length - 1];
  const dr = Math.floor(next / 3) - Math.floor(prev / 3);
  const dc = next % 3 - prev % 3;
  const halfway = (Math.abs(dr) === 2 && (Math.abs(dc) === 2 || dc === 0))
    || (Math.abs(dc) === 2 && dr === 0);
  const result = [...path];
  if (halfway) {
    const middle = (Math.floor(prev / 3) + Math.floor(next / 3)) / 2 * 3
      + (prev % 3 + next % 3) / 2;
    if (!result.includes(middle)) result.push(middle);
  }
  result.push(next);
  return result;
}

export function isValidPattern(path: Pattern): boolean {
  if (path.length < MIN_PATTERN_DOTS || path.length > MAX_PATTERN_DOTS) return false;
  let verified: Pattern = [];
  for (const dot of path) {
    const next = extendPattern(verified, dot);
    if (next.length !== verified.length + 1) return false;
    verified = next;
  }
  let turns = 0;
  let before: string | null = null;
  for (let i = 1; i < path.length; i++) {
    const dr = Math.sign(Math.floor(path[i] / 3) - Math.floor(path[i-1] / 3));
    const dc = Math.sign(path[i] % 3 - path[i-1] % 3);
    const direction = `${dr},${dc}`;
    if (before !== null && direction !== before) turns++;
    before = direction;
  }
  return turns >= 2;
}
export function encodePattern(path: Pattern): string { return path.join('-'); }
