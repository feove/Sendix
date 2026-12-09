# M20 — Receiver status cleanup

The receiver's AVAILABLE status card is hidden **only after all package content has loaded** (`loadedId === transfer.id`). This reduces duplication once the text, code snippets and attachments are visible.

The sender's status card and the receiver's waiting/confirmation/error states remain untouched. The Information toggle continues to reveal sender/receiver device details inside the received-package panel.

Install from the repository root:

```bash
python3 scripts/setup/install_m20_receiver_cleanup.py
bash scripts/tests/test_m20_receiver_cleanup.sh
(cd frontend && npm run build)
git diff --check
```

No backend, migrations, secrets or hosting settings are changed.
