# M21 — Received image previews

From the Sendix root, extract sendix-m21.zip, then run

```bash
python3 scripts/setup/install_m21.py
python3 scripts/tests/test_m21_preview.py
(cd frontend && npm run build)
```

Use the existing frontend dependencies. The installer checks the M20 source before patching App.tsx and api.ts. The ZIP supplies two new frontend files. There are no migrations or server changes.

## Manual check

Send JPEG, PNG, WebP, PDF and text attachments together. On the received package hover an image icon or name for 180 ms. Check that the full frame fits. Move away or press Escape. Tab to a filename, then try tapping the name on a phone and tapping outside. Check both themes and the individual and ZIP downloads. PDF and TXT stay unchanged.

Each first preview fetches the full original through the authenticated file endpoint. Successful responses stay in memory while the corresponding row is mounted. Closing cancels pending requests and releases the display URL. Leaving the package discards the row cache.

## Optional browser regression

With Vite running on port 5173, run the following from the root in a separate terminal. The browser test simulates API responses and requires no database.

```bash
python3 -m venv /tmp/sendix-m21-venv
/tmp/sendix-m21-venv/bin/python -m pip install playwright
/tmp/sendix-m21-venv/bin/python -m playwright install chromium
/tmp/sendix-m21-venv/bin/python scripts/tests/test_m21_preview.py --browser
```
