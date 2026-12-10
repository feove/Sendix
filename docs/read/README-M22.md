# M22 — QR pairing and shared previews

Start from the working M21 tree. Keep the frontend manifests and the M21 files in the same commit if M21 is still uncommitted.

```bash
unzip -o ~/Downloads/sendix-m22.zip -d .
python3 scripts/setup/install_m22.py
(cd frontend && npm install --save-exact qrcode.react@4.2.0 jsqr@1.4.0 && npm run build)
python3 scripts/tests/test_m22.py
bash scripts/tests/test_m20_receiver_cleanup.sh
git diff --check
```

Restart Spring Boot even if Vite has reloaded. No migration or new production configuration is needed. Commit both frontend manifests so Docker can use npm ci.

## How to check it

1. Send a JPEG, PNG and WebP. Hover each filename and icon during preparation. Move off quickly, hover again, try Tab and Escape, then check the same files in the sent summary and received inbox. A tap toggles the image. Sender previews use the local file.
2. On the sender choose Continue to verification, then Display QR code. On the receiving phone open the same Sendix deployment and select Receive and Scan QR code. The camera should stop after a match. Check the devices, pause and confirm, then select Finish & Send.
3. Let the scanner run for a minute. It should return to the method picker. An expired sender QR can be renewed without clearing the package. Check the existing pattern and hex flow separately.
4. With the backend running, run `python3 scripts/tests/test_m22.py --api --expiry`. This creates local anonymous sessions and temporary transfers. It includes a concurrent claim race and a 61-second wait. The normal cleanup job removes abandoned test transfers. The default test uses simulated camera and decoder responses.

## Local camera access

Live camera access needs a secure browser context and camera permission. On plain LAN HTTP the app offers a photo capture button when the camera API is unavailable. Take the photo and accept it before both timers expire. A phone may open a system picker instead. The browser decodes the image locally. Camera frames and photos are never sent to the API. Use test data on a trusted local network.

For live scanning on a LAN, use a certificate trusted by the phone that covers the laptop's LAN hostname or IP. Keep certificates and keys outside the repository. If you already have a trusted certificate, start Vite with these optional paths adjusted for your system.

```bash
cd ~/Documents/projects/java/sendix/frontend
SENDIX_TLS_CERT="$HOME/.config/sendix/lan.pem" SENDIX_TLS_KEY="$HOME/.config/sendix/lan-key.pem" npm run dev -- --host 0.0.0.0
```

Open the matching HTTPS address on both devices. The usual HTTP command is unchanged when both variables are absent. Production HTTPS works without these development variables.

## Pairing protocol

POST /api/transfers/qr creates a 32-byte random ticket with a 60-second lifetime and returns it only in the creation response. The QR payload uses the prefix sendix:v1: followed by the unpadded base64url ticket. Treat it as a temporary secret. Do not share screenshots. The server stores a domain-separated HMAC in the existing pairing column.

POST /api/transfers/qr/claim sends the ticket in a JSON body. A locked lookup rejects expired, claimed and same-session attempts. A successful claim satisfies the code check and starts device review. The existing confirmation and final upload steps stay in place. The ticket is usable by whoever scans first. Device details are self-reported. The scanner targets phone cameras and also supports other camera-equipped browsers.
