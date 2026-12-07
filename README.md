# Sendix GitHub header link

Adds a GitHub icon button immediately to the right of the language control. The link opens https://github.com/feove/Sendix in a new tab. No backend changes.

Apply from repo root:

```bash
unzip -o ~/Downloads/sendix-github-link.zip -d .
cd frontend
npm run build
```

Please review `git diff` before commit; this archive replaces full App.tsx and App.css from the most recent Sendix small-refinements update.
