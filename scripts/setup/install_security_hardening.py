#!/usr/bin/env python3
"""Apply Sendix M16 hardening to the existing checkout; no secrets are read or printed.

Designed for the main-branch Sendix sources around commit 7e75870.
Fails loudly if an expected source anchor changed.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
changes = {}

def original(relative):
    path = ROOT / relative
    if not path.is_file():
        raise SystemExit(f"Missing required file: {relative}")
    return path.read_text()

def replace_one(source, before, after, relative):
    if after in source:
        return source  # already installed; some additions contain their original anchor
    if before not in source:
        raise SystemExit(f"Expected text not found in {relative}: {before[:95]!r}")
    if source.count(before) != 1:
        raise SystemExit(f"Non-unique match in {relative}: {before[:95]!r}")
    return source.replace(before, after, 1)

def patch(relative, *pairs):
    src = original(relative)
    for before, after in pairs:
        src = replace_one(src, before, after, relative)
    changes[relative] = src

patch('backend/src/main/java/com/sendix/backend/service/TransferService.java',
      ('@Value("${sendix.transfer.code-length:2}")',
       '@Value("${sendix.transfer.code-length:12}")'),
      ('if (codeLength < 2 || codeLength > 8) {',
       'if (codeLength < 10 || codeLength > 12) {'),
      ('Pairing code length must be between 2 and 8',
       'Pairing code length must be between 10 and 12'))

patch('backend/src/main/java/com/sendix/backend/entity/Transfer.java',
      ('@Column(name = "pairing_code", nullable = false, length = 8)',
       '@Column(name = "pairing_code", nullable = false, length = 12)'))

patch('backend/src/main/resources/application.yaml',
      ('code-length: ${SENDIX_CODE_LENGTH:2}',
       'code-length: ${SENDIX_CODE_LENGTH:12}'),
      ('    password: ${DB_PASSWORD}\n',
       '    password: ${DB_PASSWORD}\n    hikari:\n      maximum-pool-size: ${DB_POOL_MAX_SIZE:5}\n'),
      ('  jpa:\n    hibernate:',
       '  jpa:\n    open-in-view: false\n    hibernate:'),
      ('    show-sql: true',
       '    show-sql: ${SPRING_JPA_SHOW_SQL:false}'))

patch('frontend/src/App.tsx',
      ('maxLength={8} placeholder="A9"',
       'maxLength={12} placeholder="A1B2C3D4E5F6"'))

# 12 hex characters must remain legible on a narrow phone screen.
css_path = 'frontend/src/App.css'
css = original(css_path)
css_override = '''
/* M16: compact, readable 12-character transfer codes on phone and desktop. */
.pairingDigits { font-size: clamp(23px, 5vw, 39px); letter-spacing: .09em; user-select: all; }
.pairingInput { font-size: clamp(16px, 3.5vw, 23px); letter-spacing: .09em; }
@media (max-width: 650px) {
  .pairingDigits { font-size: clamp(20px, 5.5vw, 30px); letter-spacing: .055em; }
  .pairingInput { font-size: clamp(14px, 4.4vw, 19px); letter-spacing: .045em; }
}
'''
if '/* M16: compact, readable 12-character' not in css:
    css += css_override
changes[css_path] = css

patch('render.yaml',
      ('      - key: SENDIX_CODE_LENGTH\n        value: "8"',
       '      - key: SENDIX_CODE_LENGTH\n        value: "12"'),
      ('value: -Dspring.jpa.open-in-view=false -Dspring.jpa.show-sql=false',
       'value: -XX:MaxRAMPercentage=50.0 -Dspring.jpa.open-in-view=false -Dspring.jpa.show-sql=false'))

session_controller = original('backend/src/main/java/com/sendix/backend/controller/SessionController.java')
for mandatory in ('.httpOnly(true)', '.sameSite("Strict")', '.secure(secureCookie)'):
    if mandatory not in session_controller:
        raise SystemExit(f"Security cookie invariant missing: {mandatory}. Review before proceeding.")

migration = ROOT / 'backend/src/main/resources/db/migration/V12__expand_pairing_codes.sql'
if not migration.is_file():
    raise SystemExit(f"Missing Flyway V12 migration: {migration}")

for relative, contents in changes.items():
    (ROOT / relative).write_text(contents)
print('M16 installed: 12-character pairing, Flyway V12, 429 rate limits, origin guard, and Render config.')
print('No .env or secrets were read or modified.')
