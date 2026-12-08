# M18 — Final UI polish and README

This patch follows `sendix-m18-review-ui.zip`. It changes **frontend only** and replaces the root `README.md`. It does not change the database, API, R2 configuration, or the authentication/pairing protocol.

## Changes

- The **Information** button is hidden until a sender creates a transfer or a receiver successfully pairs. It continues to toggle details normally during the transfer.
- Removed the duplicate Information button from the review notice. **Pause and review** still works and makes manual confirmation possible.
- The sender's grid stays centered; the watch sits to its right, with responsive sizing on mobile.
- Removed the expired-pattern draft hint, the extra colored-dots sentence, and the `PACKAGE EDITOR` heading.
- Shortened EN/FR instructions to clicking or dragging between 6–9 dots.
- Increased the "Draw a connection pattern" title to 14 px.
- Changed footer copy to **By Feove**.
- Rewrote the root README with the real hosted app, capabilities, local steps, badges, logo, and PR/fork guidance.

## Install

From the Sendix repo root:

```bash
unzip -o ~/Downloads/sendix-m18-final-polish.zip -d .
python3 scripts/setup/install_m18_final_polish.py
bash scripts/tests/test_m18_final_polish.sh
bash scripts/tests/test_m18_ui.sh
bash scripts/tests/test_ui_refinements.sh
bash scripts/tests/test_pattern_ui_polish.sh
git diff --check
```

**Next:** `cd frontend && npm run build`, `cd ../backend && ./mvnw test`, then run your local E2E tests, and `docker build -t sendix:m18 .`.

## Deploy

Check that no secrets were staged (`git diff --cached --name-only`). Stage `README.md`, only the changed frontend files, this guide, the installer, and regression test. Push after all tests are green. Render can auto-deploy a push to `main`; otherwise choose *Manual Deploy → Deploy latest commit*. No new Render environment variables are required for these cosmetic changes.
