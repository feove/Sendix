#!/usr/bin/env python3
"""Sendix: fix Vite proxy + permit 2-digit codes only in explicit local dev.

No .env, secrets or render.yaml accessed. Source edits are staged in memory
and written only after all required patterns are checked.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
files = {}

def read(rel):
    p = ROOT / rel
    if not p.is_file():
        raise SystemExit(f"Missing {rel}. Place this file in scripts/setup/ in your Sendix checkout.")
    return p.read_text()

def exactly_one_replace(src, pattern, replacement, rel, flags=0):
    src2, count = re.subn(pattern, replacement, src, flags=flags)
    if count != 1:
        raise SystemExit(f"Cannot safely modify {rel}: expected one match, found {count}, for {pattern[:90]}")
    return src2

# 1. Keep browser-facing Host header so browser Origin passes the CSRF guard.
rel = 'frontend/vite.config.ts'
source = read(rel)
if 'changeOrigin: false' not in source:
    source = exactly_one_replace(source, r'changeOrigin\s*:\s*true', 'changeOrigin: false', rel)
files[rel] = source

# 2. Allow 2 digits only if Spring has dev profile AND cookies aren't secure.
rel = 'backend/src/main/java/com/sendix/backend/service/TransferService.java'
source = read(rel)
if 'import org.springframework.core.env.Environment;' not in source:
    source = exactly_one_replace(source, r'import org\.springframework\.beans\.factory\.annotation\.Value;',
        'import org.springframework.beans.factory.annotation.Value;\nimport org.springframework.core.env.Environment;\nimport org.springframework.core.env.Profiles;', rel)
elif 'import org.springframework.core.env.Profiles;' not in source:
    source = source.replace('import org.springframework.core.env.Environment;',
        'import org.springframework.core.env.Environment;\nimport org.springframework.core.env.Profiles;')

# The previous installer expected the newline directly after codeLength.
# Actual TransferService may place a comma or closing parenthesis there.
if not re.search(r'\bEnvironment\s+environment\b', source):
    source = exactly_one_replace(source,
        r'(@Value\("\$\{sendix\.transfer\.code-length:(?:2|12)\}"\)\s*int\s+codeLength)(\s*)(?=\))',
        r'\1,\n            Environment environment\2', rel)

if 'boolean localDevCode = codeLength == 2' not in source:
    guard = re.compile(r'if\s*\(\s*codeLength\s*<\s*10\s*\|\|\s*codeLength\s*>\s*12\s*\)\s*\{\s*throw\s+new\s+IllegalArgumentException\(\s*"Pairing code length must be between 10 and 12"\s*\);\s*\}', re.MULTILINE)
    new_guard = '''// Short codes are intentionally available only in explicit local development.
        boolean localDevCode = codeLength == 2
                && environment.acceptsProfiles(Profiles.of("dev"))
                && !environment.getProperty("sendix.cookie.secure", Boolean.class, true);
        if (!localDevCode && (codeLength < 10 || codeLength > 12)) {
            throw new IllegalArgumentException(
                    "Pairing code length must be 10-12, or 2 with dev profile and insecure local cookies");
        }'''
    source = exactly_one_replace(source, guard, lambda match: new_guard, rel)
files[rel] = source

# 3. Show a two-digit placeholder in Vite dev, not a fixed 12-digit example.
rel = 'frontend/src/App.tsx'
source = read(rel)
new_placeholder = 'placeholder={import.meta.env.DEV ? "A9" : "A1B2C3D4E5F6"}'
if new_placeholder not in source:
    source = exactly_one_replace(source,
        r'placeholder="A1B2C3D4E5F6"',
        new_placeholder, rel)
files[rel] = source

# 4. Adapt M16 security smoke test to the expected pairing-code length.
rel = 'scripts/tests/test_security.sh'
source = read(rel)
if 'EXPECTED_CODE_LENGTH="${EXPECTED_CODE_LENGTH:-12}"' not in source:
    anchor = 'BASE="${BASE:-http://127.0.0.1:8080}"'
    if source.count(anchor) != 1:
        raise SystemExit(f'Unexpected {rel}: BASE header not found')
    source = source.replace(anchor, anchor + '\nEXPECTED_CODE_LENGTH="${EXPECTED_CODE_LENGTH:-12}"', 1)
if 'PASS: $EXPECTED_CODE_LENGTH-char' not in source:
    old = ('[[ "$code" =~ ^[A-F0-9]{12}$ ]] || { echo "FAIL: pairing code is not 12 hex digits" >&2; exit 1; }\n'
           'echo "PASS: 12-char cryptographically generated pairing code"')
    new = ('[[ "$code" =~ ^[A-F0-9]+$ && ${#code} -eq "$EXPECTED_CODE_LENGTH" ]] || { echo "FAIL: pairing code is not $EXPECTED_CODE_LENGTH hex digits" >&2; exit 1; }\n'
           'echo "PASS: $EXPECTED_CODE_LENGTH-char cryptographically generated pairing code"')
    if source.count(old) != 1:
        raise SystemExit(f'Unexpected {rel}: old 12-character assertion not found')
    source = source.replace(old, new, 1)
if 'printf -v wrong_code' not in source:
    header = '# M16 permits 6 pairing guesses per anonymous receiver session per 60 seconds.'
    extra = """# Keep guesses well-formed so the rate limiter is exercised.
printf -v wrong_code '%0*d' "$EXPECTED_CODE_LENGTH" 0
if [[ "$wrong_code" == "$code" ]]; then
  printf -v wrong_code '%0*d' "$EXPECTED_CODE_LENGTH" 1
fi"""
    if source.count(header) != 1:
        raise SystemExit(f'Unexpected {rel}: pairing throttle header not found')
    source = source.replace(header, header + '\n' + extra, 1)
    old_dummy = "-d '{\"code\":\"000000000000\"}' " + chr(92)
    new_dummy = """-d "$(jq -n --arg code "$wrong_code" '{code:$code}')" """ + chr(92)
    if source.count(old_dummy) != 1:
        raise SystemExit(f'Unexpected {rel}: dummy code not found')
    source = source.replace(old_dummy, new_dummy, 1)
files[rel] = source

# All expected source anchors matched: write changes now.
for rel, data in files.items():
    (ROOT / rel).write_text(data)
    print('Updated:', rel)
print('Success: explicit dev + insecure cookie permits 2-digit codes; production stays 10-12 digits.')
print('Restart both Spring Boot and Vite; use EXPECTED_CODE_LENGTH=2 for local smoke tests.')
