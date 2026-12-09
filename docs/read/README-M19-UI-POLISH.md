# M19 UI polish

This frontend-only update makes `CodePreview` collapsible in sender and receiver views. A compact **Hide preview / Show preview** toggle affects only the syntax-highlighted preview; it never deletes or edits the source code. The preview background changes from near-black to muted slate. No backend schema or API change is needed.

In the two-character verification screen, the code or input stays centered across the whole panel, and the circular countdown is centered in the right-hand gutter. The countdown ring is a subdued blue-gray with a gray track, including a dark-theme adjustment.

## Install and test

From the Sendix repository root:

```bash
unzip -o ~/Downloads/sendix-m19-ui-polish.zip -d .
python3 scripts/setup/install_m19_ui_polish.py
bash scripts/tests/test_m19_ui_polish.sh
cd frontend && npm run build
```

Review your changes with `git diff --check` and `git diff --stat` before committing. No environment variables or migration needed.
