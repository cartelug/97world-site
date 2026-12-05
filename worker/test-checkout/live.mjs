// GitHub Pages serves the browser application. This module runs only on the
// order service, with private R2 storage and Sites-verified owner identity.
const livePattern = /^D97-[0-9A-F]{36}$/;
const liveOrigins = new Set(['https://the97.world', 'https://www.the97.world']);
const totals = new Map([[5000,250000], [10000,425000], [15000,640000], [30000,850000]]);
const storePrefix = 'december-orders/';
const recipients = {
    MTN: {name:'Alfred Opio', number:'0762193386'},
    Airtel: {name:'Alfred Opio', number:'0744688623'}
};
const nextStage = {
    reported: 'verified', verified: 'running', running: 'complete', balance_reported: 'settled'
};

function cleanOrder(order) {
    const {ref, quantity, stage, total, deposit, balance, updated} = order;
    const network = order.payments?.[stage.startsWith('balance') || stage === 'settled' ? 'balance' : 'deposit']?.network || null;
    return {ref, quantity, stage, total, deposit, balance, network, updated};
}

function validFacebookPage(value) {
    if (typeof value !== 'string' || value.length > 300) return false;
    try {
        const url = new URL(value);
        return url.protocol === 'https:' && !url.port && !url.username && !url.password &&
            ['facebook.com','www.facebook.com','m.facebook.com','web.facebook.com','fb.com','www.fb.com'].includes(url.hostname) &&
            url.pathname.split('/').some(Boolean);
    } catch { return false; }
}

async function readInput(request) {
    if (!request.headers.get('Content-Type')?.startsWith('application/json')) return null;
    const reader = request.body?.getReader();
    if (!reader) return null;
    const chunks = [];
    let size = 0;
    while (true) {
        const {done, value} = await reader.read();
        if (done) break;
        size += value.byteLength;
        if (size > 1200) { await reader.cancel(); return null; }
        chunks.push(value);
    }
    try { return JSON.parse(await new Blob(chunks).text()); }
    catch { return null; }
}

async function createOrder(bucket, key, ref, body, json) {
    const {quantity, page, phone} = body;
    const total = totals.get(quantity);
    if (!total || !validFacebookPage(page) || typeof phone !== 'string' || !/^\+2567\d{8}$/.test(phone)) {
        return json({error:'Choose a package and enter a valid public Facebook Page and Ugandan WhatsApp number.'},400);
    }
    const now = new Date().toISOString();
    const order = {ref, quantity, total, deposit:total/2, balance:total/2, page, phone, stage:'created', payments:{}, created:now, updated:now};
    const saved = await bucket.put(key,JSON.stringify(order),{onlyIf:{etagDoesNotMatch:'*'}});
    if (saved) return json(cleanOrder(order),201);
    const previous = await bucket.get(key);
    const old = previous && await previous.json();
    if (old?.page === page && old?.phone === phone && old?.quantity === quantity) return json(cleanOrder(old));
    return json({error:'Start a new order reference.'},409);
}

async function updateOrder(bucket, object, order, body, admin, json) {
    if (admin) {
        if (order.stage === body.stage) return json(order);
        if (!nextStage[order.stage] || nextStage[order.stage] !== body.stage) return json({error:'Refresh the order before updating it.'},409);
        const paymentKind = {reported:'deposit',balance_reported:'balance'}[order.stage];
        if (paymentKind) {
            const payment = order.payments[paymentKind];
            if (body.amount !== order[paymentKind]) return json({error:'Enter the exact amount received from your Mobile Money statement.'},400);
            const identifier = 'december-transfers/' + payment.network + '/' + encodeURIComponent(payment.transaction);
            const orderPayment = order.ref + '/' + paymentKind;
            const claimed = await bucket.put(identifier, orderPayment, {onlyIf:{etagDoesNotMatch:'*'}});
            if (!claimed && await (await bucket.get(identifier))?.text() !== orderPayment) {
                return json({error:'This transaction has already been matched to a payment.'},409);
            }
        }
    } else {
        const kind = {created:'deposit',complete:'balance',reported:'deposit',balance_reported:'balance'}[order.stage];
        const transaction = typeof body.transaction === 'string' ? body.transaction.trim().toUpperCase() : '';
        if (!kind || !Object.hasOwn(recipients, body.network) || !/^[A-Z0-9][A-Z0-9./_-]{3,39}$/.test(transaction)) {
            return json({error:'Choose a network and enter the transaction ID shown in your Mobile Money message.'},400);
        }
        const existing = order.payments[kind];
        if (existing) {
            return existing.transaction === transaction && existing.network === body.network
                ? json(cleanOrder(order)) : json({error:'A payment is already reported. Contact support to correct it.'},409);
        }
        order.payments[kind] = {network:body.network, transaction};
        body.stage = kind === 'deposit' ? 'reported' : 'balance_reported';
    }
    order.stage = body.stage;
    order.updated = new Date().toISOString();
    const saved = await bucket.put(object.key,JSON.stringify(order),{onlyIf:{etagMatches:object.etag}});
    return saved ? json(admin ? order : cleanOrder(order)) : json({error:'This order changed. Refresh and try again.'},409);
}

export async function handleLive(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get('Origin');
    const local = origin === url.origin;
    const known = local || liveOrigins.has(origin);
    const headers = {
        'Content-Type':'application/json; charset=utf-8', 'Cache-Control':'no-store', Vary:'Origin',
        'Referrer-Policy':'no-referrer', 'X-Content-Type-Options':'nosniff',
        'Access-Control-Allow-Methods':'GET, PUT, POST, OPTIONS', 'Access-Control-Allow-Headers':'Content-Type'
    };
    if (known) headers['Access-Control-Allow-Origin'] = origin;
    const json = (body,status=200) => new Response(JSON.stringify(body),{status,headers});
    const admin = url.pathname.startsWith('/manage/');
    const ownerEmail = env.CHECKOUT_OWNER_EMAIL?.trim().toLowerCase();
    const owner = Boolean(ownerEmail && request.headers.get('oai-authenticated-user-id') &&
        request.headers.get('oai-authenticated-user-email')?.toLowerCase() === ownerEmail);
    if (admin && !owner) return json({error:'Sign in with your THE 97 Site owner account.'},403);
    if (admin && request.method !== 'GET' && !local) return json({error:'Open the order dashboard to update this order.'},403);
    if (origin && !known) return json({error:'Unknown origin'},403);
    if (request.method === 'OPTIONS') return new Response(null,{status:204,headers});
    const bucket = env.BUCKET;
    try {
        if (admin && url.pathname === '/manage/orders' && request.method === 'GET') {
            const cursor = url.searchParams.get('cursor');
            const result = await bucket.list({prefix:storePrefix, limit:35, ...(cursor && {cursor})});
            const orders = await Promise.all(result.objects.map(async object => (await bucket.get(object.key))?.json()));
            return json({orders:orders.filter(Boolean), cursor:result.truncated ? result.cursor : null});
        }
        const ref = url.pathname.split('/').at(-1);
        if (!livePattern.test(ref)) return json({error:'Order not found.'},404);
        const key = storePrefix + ref;
        if (!admin && request.method === 'PUT') {
            const body = await readInput(request);
            return body ? await createOrder(bucket,key,ref,body,json) : json({error:'Invalid order details.'},400);
        }
        const object = await bucket.get(key);
        if (!object) return json({error:'Order not found.'},404);
        const order = await object.json();
        if (request.method === 'GET') {
            const view = cleanOrder(order);
            if (order.stage === 'created' || order.stage === 'complete') view.recipients = recipients;
            return json(admin ? order : view);
        }
        if (request.method !== 'POST') return json({error:'Unsupported method.'},405);
        const body = await readInput(request);
        return body && typeof body === 'object'
            ? await updateOrder(bucket,object,order,body,admin,json)
            : json({error:'Invalid payment report.'},400);
    } catch {
        return json({error:'Order service unavailable. Keep your reference and try again shortly.'},503);
    }
}
