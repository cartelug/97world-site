// This sandbox records only a package and simulated stages. Names, Page links,
// mobile numbers, transaction references and merchant codes never enter storage.
const origins = new Set(['https://the97.world', 'https://www.the97.world']);
const tiers = new Set([5000, 10000, 15000, 30000]);
const stages = ['created', 'reported', 'verified', 'running', 'complete'];
const referencePattern = /^T97-[0-9A-F]{24}$/;

export default {
  async fetch(request, env) {
    const origin = request.headers.get('Origin') || '';
    const headers = {
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
      'Vary': 'Origin',
      'Referrer-Policy': 'no-referrer',
      'Access-Control-Allow-Methods': 'GET, PUT, POST, OPTIONS',
      'Access-Control-Allow-Headers': 'Content-Type'
    };
    if (origins.has(origin)) headers['Access-Control-Allow-Origin'] = origin;
    const json = (data, status = 200) => new Response(JSON.stringify(data), {status, headers});
    const { pathname } = new URL(request.url);
    if (request.method === 'OPTIONS') return new Response(null, {status: 204, headers});
    if (pathname === '/' || pathname === '/health') return json({mode:'test', storage: Boolean(env.BUCKET)});
    const match = pathname.match(/^\/receipts\/(T97-[A-F0-9]{24})$/);
    if (!match || !referencePattern.test(match[1])) return json({error:'Unknown receipt path'}, 404);
    if (origin && !origins.has(origin)) return json({error:'Unknown origin'}, 403);
    const key = 'test-receipts/' + match[1] + '.json';
    try {
      if (request.method === 'GET') {
        const saved = await env.BUCKET.get(key);
        return saved ? json(await saved.json()) : json({error:'Test order not found'}, 404);
      }
      if (!['PUT','POST'].includes(request.method)) return json({error:'Unsupported method'}, 405);
      if (Number(request.headers.get('Content-Length')) > 256 || !request.headers.get('Content-Type')?.startsWith('application/json')) return json({error:'Expected a small JSON request'}, 400);
      const reader = request.body?.getReader();
      if (!reader) return json({error:'Missing request'}, 400);
      const chunks = [];
      let size = 0;
      for (;;) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.length;
        if (size > 256) { await reader.cancel(); return json({error:'Request too large'}, 413); }
        chunks.push(value);
      }
      let body;
      try { body = JSON.parse(await new Blob(chunks).text()); } catch { return json({error:'Invalid JSON'},400); }
      if (!body || typeof body !== 'object') return json({error:'Invalid details'},400);
      if (request.method === 'PUT') {
        if (!tiers.has(body.quantity)) return json({error:'Unknown package'},400);
        const receipt = {ref:match[1], quantity:body.quantity, stage:'created', network:null, updated:new Date().toISOString()};
        const saved = await env.BUCKET.put(key, JSON.stringify(receipt), {onlyIf: {etagDoesNotMatch:'*'}});
        if (saved) return json(receipt,201);
        const previous = await env.BUCKET.get(key);
        const existing = previous && await previous.json();
        return existing?.quantity === body.quantity ? json(existing) : json({error:'Reference already used'},409);
      }
      const object = await env.BUCKET.get(key);
      if (!object) return json({error:'Test order not found'},404);
      const receipt = await object.json();
      if (body.stage === receipt.stage) return json(receipt);
      if (!stages.includes(body.stage) || stages.indexOf(body.stage) !== stages.indexOf(receipt.stage)+1) return json({error:'Refresh the test receipt before continuing'},409);
      if (body.stage === 'reported') {
        if (!['MTN','Airtel'].includes(body.network)) return json({error:'Choose a network'},400);
        receipt.network = body.network;
      }
      receipt.stage = body.stage;
      receipt.updated = new Date().toISOString();
      const changed = await env.BUCKET.put(key, JSON.stringify(receipt), {onlyIf:{etagMatches:object.etag}});
      return changed ? json(receipt) : json({error:'This receipt changed. Refresh and try again.'},409);
    } catch {
      return json({error:'Receipt storage is temporarily unavailable. Please retry.'},503);
    }
  }
};
