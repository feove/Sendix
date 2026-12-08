# Sendix local-dev hotfix v2

Corrected installer for M16 code. Retains production code length 10–12; permits 2 only with Spring `dev` profile and `SESSION_COOKIE_SECURE=false`. Changes Vite proxy `changeOrigin` to `false` so browser same-origin writes work, adjusts UI placeholder and makes security tests accept `EXPECTED_CODE_LENGTH`.

```
cd ~/Documents/projects/java/sendix
unzip -o ~/Downloads/sendix-dev-fix-v2.zip -d .
python scripts/setup/fix_local_dev.py
git diff --check
```

The installer does not inspect or modify `.env`, Render, or secrets. Tested against the M16 source fixture and rerun twice (idempotent). Complete Java build and tests need to run in the user's checkout.
