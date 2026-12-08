# Sendix — small UI refinements / receive all attachments

Based on the exact files from the previously installed `sendix-ui-followup.zip` package, which passed your Vite build.

### Changes
- Removes the redundant SENDER DEVICE / RECEIVER DEVICE eyebrow above page titles. Both labels instead appear in the top bar (also on narrow/mobile screens).
- Adds **Download all files (.zip)** alongside **Receive another**, but only when the receiver has at least two attachments. Uses the **existing authorized file download endpoint** for each attachment and builds a ZIP in the browser. No backend migration is needed. Duplicate names are made unique, and names cannot create ZIP directories.
- Updates the red minus controls with a visible border and a light translucent red fill in light and dark themes.
- Adds English/French labels for the bulk-download action.

### Install

From the Sendix repository root:

```bash
unzip -o ~/Downloads/sendix-small-refinements.zip -d .
cd frontend
npm install jszip
npm run build
npm run dev -- --host 0.0.0.0
```

`npm install jszip` writes the dependency to `frontend/package.json` and `frontend/package-lock.json`.

### Test

1. Start Spring Boot and Vite, then open Sendix in your laptop and phone browser as before.
2. Send **two different attachments** (e.g. `sample.pdf` and `sample.png`) from the laptop.
3. On the receiver, once the package is AVAILABLE, verify the `Received package` card contains the normal individual download buttons plus `Receive another` and `Download all files (.zip)` on the bottom row.
4. Click `Download all files (.zip)` once. Your phone should save one ZIP named `sendix-XXXXXXXX.zip` containing both attachments. Unzip it and open the files.
5. A new transfer with only **one attachment** should have no bulk-download button.
6. Try both EN/FR and light/dark themes and inspect the new red minus buttons in the sender's editor.

No change to pairing deadlines, uploaded files, database, or backend. Download all is a convenience feature for packages up to the current 20 MiB limit; it does not extend package retention or remove authentication checks.

### Commit only after tests

```bash
git add frontend/src/App.tsx frontend/src/App.css frontend/src/api.ts frontend/src/i18n.ts frontend/package.json frontend/package-lock.json
git diff --cached --check
git commit -m "feat(frontend): add bulk file downloads and refine transfer controls"
git push origin main
```
