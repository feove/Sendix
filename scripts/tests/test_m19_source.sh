#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 - <<'PY'
from pathlib import Path
checks={
'backend/src/main/java/com/sendix/backend/service/TransferService.java':['verifyCode(', 'verificationCode(', 'MessageDigest.isEqual','uploadCodes(', 'getCodes(', 'verificationRequired'],
'backend/src/main/java/com/sendix/backend/entity/Transfer.java':['verificationCodeVerified','markVerificationCodeVerified','plusSeconds(60)'],
'backend/src/main/java/com/sendix/backend/security/ApiRequestGuardFilter.java':['hex-verify'],
'backend/src/main/resources/db/migration/V14__hex_verification_and_code_snippets.sql':['verification_code_verified',"'CODE'"],
'frontend/src/App.tsx':['sendix-m19-pattern-hex-code-snippets','verifyShortCode','CodeSnippetEditor','preflightImages','sendixHexPanel','uploadCodes'],
'frontend/src/CodeSnippet.tsx':['CodePreview','sendixCodeLineNumber'],
'frontend/src/App.css':['sendixHexLayout','autoConfirmPause'],
'README.md':['docs/assets/sendix-badge.png','docs/assets/sendix-home.png'],
}
failed=[]
for name,fragments in checks.items():
    path=Path(name)
    if not path.is_file(): failed.append(f'MISSING {name}'); continue
    contents=path.read_text()
    for fragment in fragments:
        if fragment not in contents: failed.append(f'{name}: missing {fragment}')
if failed: raise SystemExit('\n'.join('FAIL: '+s for s in failed))
print('PASS: M19 source and assets installed')
PY
