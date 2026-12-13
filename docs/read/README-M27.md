# Sendix M27

Keep the Render Docker service. Create a Cloudflare Pages Git project on main with root frontend, build command npm run build, output dist and NODE_VERSION=22.16.0. Use Pages Functions, not a static folder upload. Disable preview deployments for untrusted branches. No secrets belong in Pages. The fixed upstream is in frontend/functions/api/[[path]].js.

Use the production Pages URL on both devices. Sessions are per host. The first visit starts session initialization. The frontend retries temporary failures up to six times and offers a manual retry without clearing drafts. It never pings an idle server. The direct Render site still works.

For manually managed Render services keep the existing Java options and set SENDIX_CLEANUP_INTERVAL_MS=1800000 and SENDIX_ORPHAN_INTERVAL_MS=21600000 if delayed cleanup is acceptable. Expired data may remain in storage until a later cleanup run, especially during sleep. Keep the old intervals for faster deletion. Local defaults are unchanged.

Run node scripts/tests/test_m27.mjs after installing frontend dependencies. For a live check let Render sleep, then open Pages and prepare text and a picture before connecting. Verify /api/sessions/me returns JSON or 401 followed by successful session creation. Pair two browsers via pattern, confirm and compare downloads. Repeat via QR on a phone. Check that API responses have Cache-Control private, no-store. If routing fails use the Render URL on both devices.
