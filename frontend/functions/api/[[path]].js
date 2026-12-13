const backend = 'https://sendix-svif.onrender.com';

export async function onRequest({ request }) {
  const url = new URL(request.url);
  const origin = request.headers.get('Origin');
  const site = request.headers.get('Sec-Fetch-Site');
  const write = request.method !== 'GET';
  if (!['GET', 'POST', 'PUT', 'DELETE'].includes(request.method)) return new Response(null, { status: 405 });
  if (!url.pathname.startsWith('/api/') || ((write || origin) && origin !== url.origin)
      || (site && site !== 'same-origin' && site !== 'none')) {
    return new Response(null, { status: 403 });
  }

  const headers = new Headers();
  for (const name of ['Content-Type', 'Accept', 'User-Agent', 'Accept-Language']) {
    if (request.headers.has(name)) headers.set(name, request.headers.get(name));
  }
  const session = request.headers.get('Cookie')?.split(/;\s*/).find(c => c.startsWith('sendix_session='));
  if (session) headers.set('Cookie', session);
  if (write) headers.set('Origin', backend);

  const upstream = await fetch(backend + url.pathname + url.search, {
    method: request.method, headers, body: request.body, redirect: 'manual', cache: 'no-store',
  });
  if (upstream.status >= 300 && upstream.status < 400) return new Response(null, { status: 502 });
  const response = new Response(upstream.body, upstream);
  response.headers.set('Cache-Control', 'private, no-store');
  response.headers.delete('Access-Control-Allow-Origin');
  return response;
}
