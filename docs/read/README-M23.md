# Sendix M23

Apply to M22 from the Sendix root. No additional packages or backend changes.

```bash
unzip -o ~/Downloads/sendix-m23.zip -d .
python3 scripts/setup/install_m23.py
node scripts/tests/test_m23.cjs
python3 scripts/tests/test_m22.py
bash scripts/tests/test_m20_source.sh
bash scripts/tests/test_m20_receiver_cleanup.sh
(cd frontend && npm run build)
git diff --check
```

## Camera checks

Live video requires a secure context and permission. A phone using the laptop's plain HTTP LAN address should immediately see photo and gallery controls. Scan with the code centered and well lit. Photos are decoded locally at several scales. Switching to a camera app does not reset the deadline. If the OS discards the browser tab, Sendix remembers only its deadline in session storage. You may need to select the photo again before either device times out. On timeout, choose the method again and renew the sender QR.

For live video use trusted HTTPS on the phone, or Android reverse port forwarding over USB with an authorized development computer. With Vite running on 5173, run `adb reverse tcp:5173 tcp:5173` on the computer and open http://localhost:5173 on the phone. After testing run `adb reverse --remove tcp:5173`. HTTPS setup for a trusted LAN certificate is in README-M22.md.

## Interface checks

- Test the countdown at phone width. Pause and review should occupy its own row below the progress bar.
- Add two code snippets. Paste Java into one and Python into the other. Verify separate timers and automatic labels after five seconds. Rename one manually, change its code and verify the custom name remains. Delete the first snippet and add another. Existing numbers remain stable. Unrecognized text keeps the script number.
- The language hints use local syntax matching. Manual language selection takes priority. The final upload contains only title, language and code.
- Confirm the heart link opens the supplied PayPal.Me profile in a separate tab. No email is embedded.
- Verify the controls in English, French and Simplified Chinese, with both themes.

The automated scanner tests simulate browser and decoder behavior. Use a real phone to check permissions, camera quality and operating system behavior.
