# Sendix — targeted UI update

This update is based on the previously working Milestone 12 photo-transfer frontend and the simple UI-refinement layout. It **does not** change backend code, migrations, transfer endpoints, storage, or pairing behavior.

## Contents

- `frontend/src/api.ts`: fixes TS1294 (`erasableSyntaxOnly`) without changing the API contract.
- `frontend/src/App.tsx`: moves Generate Code beside the Send title, moves Finish & Send directly below transfer status, simplifies YOUR DEVICE, maps invalid pairing codes to a friendly message, animates waiting indicators, and shows a sender-side list of sent filenames when AVAILABLE.
- `frontend/src/App.css`: JetBrains Mono layout, larger labels, simple back button, red minus controls, waiting dots and clock animation.
- `frontend/src/i18n.ts`: English and French wording changes.
- `frontend/index.html`: points the favicon to the new symbol and imports JetBrains Mono (with local monospace fallbacks).
- `frontend/public/sendix-symbol.png`: generated geometric S logo, with no left/right outer arrows.

Your `frontend/src/clipboard.ts`, other frontend files and backend need to remain as they were after Milestone 12. The location field is removed from the UI, so the shared location simply shows "not shared" for now.

## Apply

From your Sendix repo root:

```bash
mkdir -p /tmp/sendix-ui-before-update
cp frontend/src/{App.tsx,App.css,api.ts,i18n.ts} /tmp/sendix-ui-before-update/
cp frontend/index.html /tmp/sendix-ui-before-update/
unzip -o ~/Downloads/sendix-targeted-ui.zip -d .
git diff --check
cd frontend
npm run build
```

If the Vite dev server is already running, refresh the browser after the build. Otherwise:

```bash
npm run dev -- --host 0.0.0.0
```

No Spring Boot restart is needed.

## Tests

1. On SEND: the **Generate Code** button is to the right of **Send a package** on wide screens and right-aligned below it on narrow phone screens. It preserves your draft when you regenerate.
2. The existing file/text editor works; the red **−** buttons remove items; YOUR DEVICE has only detected information and Location: not shared.
3. Generate a code and wait **65 seconds**: the code card animates a small clock and lets you generate a fresh code without losing your texts/files.
4. Enter a deliberately wrong code from another browser: the page should show **Wrong code. Check it and try again.** (or French equivalent), not raw HTTP 400.
5. Pair a valid new code **within 60 seconds**, confirm on both browsers. The sender/receiver Waiting labels show animated dots.
6. **Finish & Send** sits immediately below the status box. Download/copy still work from the receiving device. The receiver's top Waiting for sender notification also has animated dots.
7. After AVAILABLE on sender, a **FILES SENT** summary lists the names of uploaded files below the sender's action controls. It is omitted for text-only packages.
8. Test mobile width and both light/dark + EN/FR switches.

If you changed the frontend independently after Milestone 12, review your diff before overwriting the files. This archive contains complete replacement files for the above paths.

The code uses Google Fonts to load JetBrains Mono, with system monospace fallbacks when offline. It does not distribute a font file.
