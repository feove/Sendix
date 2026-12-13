import { onRequest } from './functions/api/[[path]].js';

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (url.pathname.startsWith('/api/')) {
      return onRequest({ request });
    }

    return env.ASSETS.fetch(request);
  }
};
