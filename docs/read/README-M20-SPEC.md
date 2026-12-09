# M20 — Internationalization, Branding & Transfer Experience

**Status:** implementation supplied for local verification  
**Baseline:** M19 Pattern + Hex + Code Snippets and M19 UI polish  
**Scope:** React, CSS, translations, README screenshots, regression checks — no backend or database changes.

## M20-A — Branding and language

- [x] README logo uses existing Sendix circular badge.
- [x] README showcases the latest supplied home, compose and pattern screenshots.
- [x] README documents Render + Neon + Cloudflare R2 and invites forks/PRs.
- [x] "By Feove" receives italic styling; hero line spacing increased.
- [x] EN / FR / 简体中文 selectable and persistent, with English fallback for unknown translation keys.
- [x] Code editor/preview controls localized; received code has a filename box, language chip and copy icon.

## M20-B — Two-step send flow

- [x] Sending starts on **Prepare your package**.
- [x] **Continue to verification** stays disabled for an empty/invalid package and runs image/file preflight without uploading.
- [x] **Edit package** returns to the draft before a transfer exists, retaining text, snippets and selected files.
- [x] Sender only sees pattern creation in the **Verify** step.
- [x] M19 pattern, sender-only hex verification, existing device review and auto-confirm remain unchanged.
- [x] After pairing the package is locked for transmission; pressing **Finish & Send** shows the animated homepage export icon, with bubbles/reduced-motion support and actual server upload status.

## Validation before release

- [x] M20 installer dry-runs against a reconstructed M19 app.
- [x] M20 static source checks pass.
- [x] TSX/TypeScript syntax checks pass.
- [ ] **Run npm production build in your checkout.**
- [ ] **Run backend Maven tests in your checkout.**
- [ ] **Run the local pairing, attachment and rejection integration scripts.**
- [ ] **Perform laptop-to-phone manual verification in all three languages.**
- [ ] **Commit and deploy only after all preceding checks pass.**

See `README-M20-IMPLEMENTATION.md` for installation and test commands.
