import { readFileSync } from 'node:fs';
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Optional trusted LAN certificate for testing phone camera access.
const { SENDIX_TLS_CERT, SENDIX_TLS_KEY } = process.env;
if (Boolean(SENDIX_TLS_CERT) !== Boolean(SENDIX_TLS_KEY)) {
  throw new Error('Set both SENDIX_TLS_CERT and SENDIX_TLS_KEY, or neither.');
}

export default defineConfig({
  plugins: [react()],
  server: {
    https: SENDIX_TLS_CERT && SENDIX_TLS_KEY
      ? { cert: readFileSync(SENDIX_TLS_CERT), key: readFileSync(SENDIX_TLS_KEY) }
      : undefined,
    port: 5173,
    strictPort: true,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8080',
        changeOrigin: false,
      },
    },
  },
});
