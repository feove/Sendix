# Sendix M18: Pairing Review UI

M18 is a **frontend-only** update to the tested M17 Pattern Lock application. It does not change Spring Boot, the database schema, credentials, Neon, or R2.

## Changes

1. Receiver text cards use a compact clipboard icon in the upper right; a tick shows after copying. The button has an accessible label and tooltip.
2. A successful receiver gesture flashes green for one second, shows **Correct pattern!**, and then moves to pairing review. The existing red wrong-gesture retry stays at two seconds.
3. Both devices enter an **8-second review period** when both device information records are available. A notice above the panel asks users to check sender and receiver information. Each side calls the existing `confirmTransfer` API automatically after eight seconds; if the other side has not confirmed yet, the usual waiting state remains. Clicking **Information** in the review notice pauses auto-confirmation, exposes device details, and restores manual **Confirm this connection**. **Pause and review** in the loading section does the same.
4. An expired sender pattern shows **Make a new pattern** only; pressing it resets the pairing, preserving locally selected text and files.
5. While waiting for the receiver, the sender sees a circular 60-second watch beside the pattern instead of the long sentence.

## Install

From the `sendix` repository root:

```bash
unzip -o ~/Downloads/sendix-m18-review-ui.zip -d .
python3 scripts/setup/install_m18_ui.py
bash scripts/tests/test_m18_ui.sh
bash scripts/tests/test_ui_refinements.sh
bash scripts/tests/test_pattern_ui_polish.sh
git diff --check
```

The installer checks the M17 v3 source anchors **before editing anything** and stops with a clear message if your code does not match. Re-running a completed installation is safe.

## Production validation

```bash
cd frontend && npm run build && cd ..
cd backend && ./mvnw test && cd ..
docker build -t sendix:m18-review .
```

Manual checks, both English and French, laptop and phone:

- Receiver wrong path turns red, resets after two seconds; correct path turns green for one second.
- Confirm that the review alert, device Information toggle, progress bar, and **Pause and review** work on **both** screens. Pausing should restore the explicit confirmation button.
- Confirm that both devices progress automatically when neither side pauses. Send a PDF and a text entry; copy the text using the icon in the top-right corner.
- After 60 seconds without a receiver, only **Make a new pattern** remains; the package draft should survive.
- Reload while auto-confirming to ensure timers do not persist improperly.

## Important security consideration

**Auto-confirmation weakens the earlier deliberate device-approval step.** A receiver who successfully matches a pattern can now connect without the sender explicitly approving it. The review notice and pause action improve usability but are not equivalent to explicit approval. Do not treat browser-reported device details as proof of identity. Retain the existing server-side pattern length limits, guess throttling, short expiry, and transfer authorization. For stronger security, keep explicit manual confirmation in production.

This patch has been checked for installer compatibility and TypeScript syntax against a reconstruction of the latest supplied M17 React sources. Run the actual project build and browser tests before pushing or deploying.
