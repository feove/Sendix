import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { onRequest } from '../../frontend/functions/api/[[path]].js';
import ts from '../../frontend/node_modules/typescript/lib/typescript.js';
import { createRequire } from 'node:module';

const origin = 'https://sendix.pages.dev';
const proxy = (headers, body) => onRequest({ request: new Request(origin + '/api/test?a=1',
  { method: 'POST', headers, body }) });
globalThis.fetch = async (url, init) => {
  assert.equal(url, 'https://sendix-svif.onrender.com/api/test?a=1');
  assert.equal(init.headers.get('Origin'), 'https://sendix-svif.onrender.com');
  assert.equal(init.headers.get('Cookie'), 'sendix_session=abc');
  assert.equal((await new Response(init.body, { headers: init.headers }).formData()).get('file'), 'hello');
  return new Response(new Uint8Array([255, 0]), { headers: { 'Set-Cookie': 'sendix_session=new; HttpOnly' } });
};
assert.equal((await proxy({ Origin: 'https://other.example' })).status, 403);
assert.equal((await proxy({})).status, 403);
const form = new FormData();
form.set('file', 'hello');
const result = await proxy({ Origin: origin, Cookie: 'other=x; sendix_session=abc' }, form);
assert.match(result.headers.get('Cache-Control'), /no-store/);
assert.match(result.headers.get('Set-Cookie'), /HttpOnly/);
assert.deepEqual([...new Uint8Array(await result.arrayBuffer())], [255, 0]);
console.log('PASS proxy origin checks, cookies, multipart and binary response');

const api = new URL('../../frontend/src/api.ts', import.meta.url);
const js = ts.transpileModule(readFileSync(api, 'utf8'), { compilerOptions: {
  module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022,
} }).outputText;
function load(responses) {
  const mod = {};
  const calls = [];
  const fetch = async (url, options) => {
    calls.push([url, options.method || 'GET']);
    return responses.shift();
  };
  new Function('exports', 'require', 'fetch', 'setTimeout', js)(mod, createRequire(api), fetch, fn => fn());
  return { calls, connect: mod.ensureSession };
}
const success = () => Response.json({id:'test'});
const cold = load([new Response('<html>'), new Response(null,{status:503}),
  new Response(null,{status:401}), success()]);
await Promise.all([cold.connect(), cold.connect()]);
assert.deepEqual(cold.calls, [...Array(3).fill(['/api/sessions/me','GET']), ['/api/sessions','POST']]);
const failure = load([...Array.from({length:7}, () => new Response(null,{status:502})), success()]);
await assert.rejects(failure.connect());
assert.equal(failure.calls.length, 7);
await failure.connect();
console.log('PASS cold start, shared initialization, bounded retries and manual reconnect');
