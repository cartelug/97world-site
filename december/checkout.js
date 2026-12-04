'use strict';
(() => {
    const root = '/december/';
    const service = 'https://the97-uganda-checkout-test.workspace-694361.chatgpt.site/receipts/';
    const packages = window.K97Pricing.DECEMBER_FACEBOOK_UG;
    const stages = [
        ['created', 'Order created'], ['reported', 'Deposit reported'],
        ['verified', 'Deposit verified'], ['running', 'Delivery in progress'],
        ['complete', 'Delivery complete']
    ];
    const refPattern = /^T97-[0-9A-F]{24}$/;
    const $ = id => document.getElementById(id);
    const params = new URLSearchParams(location.search);
    const num = value => value.toLocaleString('en-UG');
    const money = value => 'UGX ' + num(value);
    const pageFor = (page, ref) => root + page + '/?ref=' + encodeURIComponent(ref);
    const findPlan = quantity => packages.find(plan => plan.quantity === Number(quantity));

    function session(action, key, value) {
        try {
            if (action === 'set') sessionStorage.setItem(key, value);
            else if (action === 'delete') sessionStorage.removeItem(key);
            else return sessionStorage.getItem(key);
        } catch { /* The reference still works with browser storage disabled. */ }
    }
    function newRef() {
        const bytes = crypto.getRandomValues(new Uint8Array(12));
        return 'T97-' + Array.from(bytes, x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
    }
    function showError(message) {
        $('error').textContent = message;
        $('error').hidden = !message;
    }
    function summary(plan) {
        $('summaryQty').textContent = num(plan.quantity) + ' followers';
        $('total').textContent = money(plan.ugx);
        $('deposit').textContent = money(plan.ugx / 2);
        $('balance').textContent = money(plan.ugx / 2);
    }
    async function receipt(ref, method = 'GET', data) {
        if (!refPattern.test(ref)) throw new Error('Enter the full test reference starting with T97-.');
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 18000);
        try {
            const response = await fetch(service + encodeURIComponent(ref), {
                method, cache:'no-store', credentials:'omit', referrerPolicy:'no-referrer',
                signal: controller.signal,
                ...(data && {headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)})
            });
            if (response.status === 404) throw new Error('Test order not found. Check the reference and try again.');
            if (response.status === 409) throw new Error('This test order changed. Check its status again.');
            if (!response.ok) throw new Error('The test order service is unavailable. Try again in a moment.');
            const order = await response.json();
            if (order.ref !== ref || !findPlan(order.quantity) || !stages.some(([key]) => key === order.stage)) {
                throw new Error('The test receipt could not be verified. Try again.');
            }
            return order;
        } catch (error) {
            if (error.name === 'AbortError' || error instanceof TypeError) {
                throw new Error('Couldn’t reach the test order service. Check your connection and try again.');
            }
            throw error;
        } finally { clearTimeout(timer); }
    }
    function create(tag, className, text) {
        const el = document.createElement(tag);
        el.className = className;
        el.textContent = text;
        return el;
    }
    function landing() {
        $('fromPrice').textContent = money(packages[0].ugx);
        for (const plan of packages) {
            const featured = plan.quantity === 10000;
            const card = create('article', 'plan' + (featured ? ' feature' : ''), '');
            const choose = create('a', 'button m-press ' + (featured ? 'primary' : 'secondary'), 'Choose package');
            choose.href = root + 'order/?qty=' + plan.quantity;
            choose.setAttribute('aria-label', 'Choose ' + num(plan.quantity) + ' Facebook followers');
            card.append(create('h3','',num(plan.quantity)),create('p','unit','Page followers'),
                create('p','price',money(plan.ugx)), create('p','down',money(plan.ugx / 2) + ' deposit'), choose);
            $('plans').append(card);
        }
    }
    function pageLink(raw) {
        let url;
        try { url = new URL(/^https?:\/\//i.test(raw) ? raw : 'https://' + raw); } catch { return ''; }
        const hosts = ['facebook.com','www.facebook.com','m.facebook.com','web.facebook.com','fb.com','www.fb.com'];
        if (!['http:', 'https:'].includes(url.protocol) || !hosts.includes(url.hostname) || url.username || url.password || url.port) return '';
        if (!url.pathname.split('/').filter(Boolean).length) return '';
        url.protocol = 'https:';
        url.hash = '';
        return url.href;
    }
    function orderPage() {
        const select = $('tier'), field = $('pageLink');
        let draftRef, draftQty;
        for (const plan of packages) select.add(new Option(num(plan.quantity) + ' followers · ' + money(plan.ugx), String(plan.quantity)));
        select.value = (findPlan(params.get('qty')) || packages[0]).quantity;
        function update() {
            const plan = findPlan(select.value);
            summary(plan);
            const link = pageLink(field.value.trim());
            const message = 'Hi THE 97, I’m interested in the ' + num(plan.quantity) + '-follower Facebook package. Please confirm the December price and delivery terms.' + (link ? ' My Page: ' + link : '');
            $('realOrder').href = 'https://wa.me/256762193386?text=' + encodeURIComponent(message);
        }
        select.addEventListener('change', update);
        field.addEventListener('input', () => { field.setCustomValidity(''); update(); });
        $('samplePage').onclick = () => { field.value = 'https://www.facebook.com/SamplePage'; field.setCustomValidity(''); update(); };
        $('orderForm').onsubmit = async event => {
            event.preventDefault();
            if ($('orderSubmit').disabled) return;
            if (!pageLink(field.value.trim())) {
                field.setCustomValidity('Enter a Facebook Page URL, such as facebook.com/yourpage.');
                field.reportValidity();
                return;
            }
            const plan = findPlan(select.value);
            const key = 'december-test-draft-' + plan.quantity;
            if (!draftRef || draftQty !== plan.quantity) {
                const previous = session('get', key);
                draftRef = refPattern.test(previous) ? previous : newRef();
                draftQty = plan.quantity;
                session('set', key, draftRef);
            }
            $('orderSubmit').disabled = select.disabled = true;
            $('orderSubmit').textContent = 'Saving test order…';
            showError('');
            try {
                const saved = await receipt(draftRef, 'PUT', {quantity:plan.quantity});
                session('delete', key);
                session('set', 'december-test-last', saved.ref);
                location.assign(pageFor(saved.stage === 'created' ? 'pay' : 'track', saved.ref));
            } catch (error) {
                showError(error.message);
                $('orderSubmit').disabled = select.disabled = false;
                $('orderSubmit').textContent = 'Retry test order';
            }
        };
        window.addEventListener('pageshow', event => {
            if (event.persisted) { $('orderSubmit').disabled = select.disabled = false; $('orderSubmit').textContent = 'Create test order'; draftRef = null; }
        });
        update();
    }
    async function paymentPage() {
        const ref = (params.get('ref') || '').trim().toUpperCase();
        if (!refPattern.test(ref)) {
            $('loading').textContent = 'Choose a package and create a test order to open its payment page.';
            $('retry').href = root + '#packages'; $('retry').textContent = 'Choose a package'; $('retry').hidden = false;
            return;
        }
        function network() { return document.querySelector('input[name=network]:checked').value; }
        function instructions() {
            $('payHint').textContent = network() === 'MTN'
                ? 'On a real MTN MoMoPay checkout you would choose Pay Merchant, enter a merchant code and confirm the amount on your phone.'
                : 'On a real Airtel Money checkout you would choose Airtel Money Pay, enter the merchant number and confirm the amount on your phone.';
        }
        try {
            const order = await receipt(ref);
            if (order.stage !== 'created') { location.replace(pageFor('track', ref)); return; }
            summary(findPlan(order.quantity));
            $('payRef').textContent = ref;
            $('trackNow').href = pageFor('track', ref);
            $('loading').hidden = true;
            $('payLayout').hidden = false;
            document.querySelectorAll('[name=network]').forEach(input => input.onchange = instructions);
            instructions();
            $('report').onclick = async () => {
                $('report').disabled = true;
                const radios = document.querySelectorAll('[name=network]');
                radios.forEach(input => input.disabled = true);
                showError('');
                try { await receipt(ref, 'POST', {stage:'reported',network:network()}); location.replace(pageFor('track',ref)); }
                catch (error) { showError(error.message); $('report').disabled = false; radios.forEach(input => input.disabled = false); }
            };
        } catch (error) {
            $('loading').hidden = true;
            showError(error.message);
            $('retry').href = location.href;
            $('retry').hidden = false;
        }
    }
    function trackingPage() {
        const field = $('ref');
        let active, version = 0;
        function render(order) {
            active = order;
            const index = stages.findIndex(([key]) => key === order.stage);
            $('statusPanel').hidden = false;
            $('statusHeading').textContent = stages[index][1];
            $('trackInfo').textContent = num(order.quantity) + ' Facebook followers · ' + money(findPlan(order.quantity).ugx) + (order.network ? ' · ' + order.network : '');
            $('steps').replaceChildren(...stages.map(([,label],i) => {
                const row = create('li', i<index ? 'passed' : '',label);
                if (i===index) row.setAttribute('aria-current','step');
                return row;
            }));
            $('toPayment').hidden = index !== 0;
            $('toPayment').href = pageFor('pay',order.ref);
            $('advance').hidden = index === 0 || index === stages.length-1;
            $('advance').textContent = ['', 'Simulate merchant verification', 'Simulate delivery start', 'Simulate completion'][index] || '';
        }
        async function load(value) {
            const request = ++version;
            active = null; $('statusPanel').hidden = true; showError('');
            const ref = value.trim().toUpperCase(); field.value = ref;
            if (/^K97-[A-Z0-9-]{1,40}$/.test(ref)) { location.assign('/track/?ref='+encodeURIComponent(ref)); return; }
            $('lookupBtn').textContent = 'Checking…';
            try {
                const order = await receipt(ref);
                if (request !== version) return;
                history.replaceState(null,'',pageFor('track',ref)); render(order);
            } catch (error) { if (request === version) showError(error.message); }
            finally { if (request === version) $('lookupBtn').textContent = 'Check status'; }
        }
        $('lookup').onsubmit = event => { event.preventDefault(); load(field.value); };
        $('advance').onclick = async () => {
            if (!active || $('advance').disabled) return;
            const index = stages.findIndex(([key]) => key === active.stage);
            if (index < 1 || index >= stages.length-1) return;
            const ref = active.ref;
            const request = version;
            $('advance').disabled = true; showError('');
            try { const result = await receipt(ref,'POST',{stage:stages[index+1][0]}); if (request === version) render(result); }
            catch (error) { if (request === version) showError(error.message); }
            finally { $('advance').disabled = false; }
        };
        $('copy').onclick = async () => {
            if (!active) return;
            const link = new URL(pageFor('track',active.ref), location.origin).href;
            try { await navigator.clipboard.writeText(link); $('copyInfo').textContent = 'Tracking link copied.'; }
            catch { $('copyInfo').textContent = link; }
        };
        const pre = params.get('ref') || session('get','december-test-last');
        if (pre) load(pre);
    }
    const views = {landing,order:orderPage,pay:paymentPage,track:trackingPage};
    views[document.body.dataset.view]();
})();
