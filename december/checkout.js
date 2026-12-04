'use strict';
(() => {
    const root = '/december/';
    const service = 'https://the97-uganda-checkout-test.workspace-694361.chatgpt.site';
    const packages = window.K97Pricing.DECEMBER_FACEBOOK_UG;
    const stages = [
        ['created', 'Order created'], ['reported', 'Deposit reported'],
        ['verified', 'Deposit verified'], ['running', 'Delivery in progress'],
        ['complete', 'Delivery complete']
    ];
    const liveStages = [
        ['created','Deposit due'], ['reported','Awaiting deposit verification'],
        ['verified','Deposit verified'], ['running','Delivery in progress'],
        ['complete','Delivery complete · Balance due'], ['balance_reported','Awaiting balance verification'],
        ['settled','Paid in full']
    ];
    const testPattern = /^T97-[0-9A-F]{24}$/;
    const livePattern = /^D97-[0-9A-F]{36}$/;
    const validRef = ref => testPattern.test(ref) || livePattern.test(ref);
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
        const suffix = Array.from(bytes, x => x.toString(16).padStart(2, '0')).join('').toUpperCase();
        const time = (0xFFFFFFFFFFFF - Date.now()).toString(16).padStart(12, '0').toUpperCase();
        return params.get('test') === '1' ? 'T97-' + suffix : 'D97-' + time + suffix;
    }
    function showError(message) {
        $('error').textContent = message;
        $('error').hidden = !message;
    }
    function summary(plan) {
        $('summaryQty').textContent = num(plan.quantity) + ' followers';
        $('total').textContent = money(plan.ugx);
        $('deposit').textContent = money(plan.deposit ?? plan.ugx / 2);
        $('balance').textContent = money(plan.balance ?? plan.ugx / 2);
    }
    async function receipt(ref, method = 'GET', data) {
        if (!validRef(ref)) throw new Error('Enter the full reference starting with D97- or T97-.');
        const visit = testPattern.test(ref) ? '/receipts/' : '/orders/';
        const controller = new AbortController();
        const timer = setTimeout(() => controller.abort(), 18000);
        try {
            const response = await fetch(service + visit + encodeURIComponent(ref), {
                method, cache:'no-store', credentials:'omit', referrerPolicy:'no-referrer',
                signal: controller.signal,
                ...(data && {headers:{'Content-Type':'application/json'}, body:JSON.stringify(data)})
            });
            const order = await response.json().catch(() => null);
            if (response.status === 404) throw new Error('Order not found. Check the reference and try again.');
            if (!response.ok) throw new Error(order?.error || 'The order service is unavailable. Try again in a moment.');
            const steps = testPattern.test(ref) ? stages : liveStages;
            if (order?.ref !== ref || !findPlan(order.quantity) || !steps.some(([key]) => key === order.stage)) {
                throw new Error('The order receipt could not be loaded. Try again.');
            }
            return order;
        } catch (error) {
            if (error.name === 'AbortError' || error instanceof TypeError) {
                throw new Error('Couldn’t reach the order service. Check your connection and try again.');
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
            choose.href = root + 'order/?qty=' + plan.quantity + (params.get('test') === '1' ? '&test=1' : '');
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
        const demo = params.get('test') === '1';
        const contact = $('contact');
        const submit = $('orderSubmit');
        const buttonLabel = demo ? 'Create test order' : 'Continue to payment';
        let draftRef, draftDetails;
        if (demo) {
            $('viewLabel').textContent = 'TEST CHECKOUT';
            $('orderNote').textContent = 'Use the sample Page to try checkout. This test takes no payment.';
            $('samplePage').hidden = false;
            contact.hidden = $('contactLabel').hidden = true;
            submit.textContent = buttonLabel;
        }
        contact.required = !demo;
        contact.oninput = () => contact.setCustomValidity('');
        for (const plan of packages) select.add(new Option(num(plan.quantity) + ' followers · ' + money(plan.ugx), String(plan.quantity)));
        select.value = (findPlan(params.get('qty')) || packages[0]).quantity;
        function update() {
            const plan = findPlan(select.value);
            summary(plan);
            const message = 'Hi THE 97, I need help with the ' + num(plan.quantity) + '-follower Facebook package.';
            $('realOrder').href = 'https://wa.me/256762193386?text=' + encodeURIComponent(message);
        }
        select.addEventListener('change', update);
        field.addEventListener('input', () => field.setCustomValidity(''));
        $('samplePage').onclick = () => { field.value = 'https://www.facebook.com/SamplePage'; field.setCustomValidity(''); };
        $('orderForm').onsubmit = async event => {
            event.preventDefault();
            if (submit.disabled) return;
            const page = pageLink(field.value.trim());
            if (!page) {
                field.setCustomValidity('Enter a Facebook Page URL, such as facebook.com/yourpage.');
                field.reportValidity();
                return;
            }
            const digits = contact.value.replace(/[() +.-]/g, '');
            const phone = digits.startsWith('0') ? '+256' + digits.slice(1) : '+' + digits;
            if (!demo && !/^\+2567\d{8}$/.test(phone)) {
                contact.setCustomValidity('Enter a Ugandan WhatsApp number with 07 or +2567.');
                contact.reportValidity();
                return;
            }
            const quantity = Number(select.value);
            const body = demo ? {quantity} : {quantity,page,phone};
            const details = JSON.stringify(body);
            if (!draftRef || draftDetails !== details) {
                draftRef = newRef();
                draftDetails = details;
            }
            submit.disabled = select.disabled = field.disabled = contact.disabled = true;
            submit.textContent = 'Saving order…';
            showError('');
            try {
                const saved = await receipt(draftRef, 'PUT', body);
                session('set', 'december-last-order', saved.ref);
                location.assign(pageFor(saved.stage === 'created' ? 'pay' : 'track', saved.ref));
            } catch (error) {
                showError(error.message);
                submit.disabled = select.disabled = field.disabled = contact.disabled = false;
                submit.textContent = 'Retry order';
            }
        };
        window.addEventListener('pageshow', event => {
            if (!event.persisted) return;
            submit.disabled = select.disabled = field.disabled = contact.disabled = false;
            submit.textContent = buttonLabel;
            draftRef = null;
        });
        update();
    }
    async function paymentPage() {
        const ref = (params.get('ref') || '').trim().toUpperCase();
        const demo = testPattern.test(ref);
        const payButton = $('report');
        const transfer = $('transfer');
        if (!validRef(ref)) {
            $('loading').textContent = 'Choose a package and create an order to open its payment page.';
            $('retry').href = root + '#packages';
            $('retry').textContent = 'Choose a package';
            $('retry').hidden = false;
            return;
        }
        const network = () => document.querySelector('input[name=network]:checked').value;
        try {
            const order = await receipt(ref);
            if (order.stage !== 'created' && (demo || order.stage !== 'complete')) {
                location.replace(pageFor('track', ref));
                return;
            }
            summary(demo ? findPlan(order.quantity) : {...order,ugx:order.total});
            const isBalance = order.stage === 'complete';
            if (demo) {
                $('viewLabel').textContent = 'TEST PAYMENT';
                $('payIntro').textContent = 'Try either payment network. This demonstration takes no money.';
                $('payNote').textContent = 'Keep your money and PIN private during this test.';
                payButton.textContent = 'Simulate deposit';
            } else {
                $('payDetails').hidden = $('transferField').hidden = false;
                transfer.required = true;
                $('amountLabel').textContent = isBalance ? 'Balance to send' : 'Deposit to send';
                $('dueNow').textContent = money(isBalance ? order.balance : order.deposit);
            }
            function instructions() {
                if (demo) {
                    $('payHint').textContent = network() + ' · This is a test. Continue to simulate the payment.';
                    return;
                }
                const recipient = order.recipients?.[network()];
                if (!recipient) throw new Error('The payment recipient is unavailable. Contact THE 97 before paying.');
                $('recipientName').textContent = recipient.name;
                $('recipientNumber').textContent = recipient.number;
                $('copyNumber').textContent = 'Copy number';
                $('payHint').textContent = 'In ' + network() + ' Mobile Money, select Send Money. Check that the recipient is Alfred Opio before you confirm. Then enter the transaction ID from your SMS here.';
            }
            $('copyNumber').onclick = async () => {
                try { await navigator.clipboard.writeText($('recipientNumber').textContent); $('copyNumber').textContent = 'Copied'; }
                catch { $('copyNumber').textContent = 'Select the number to copy'; }
            };
            $('payRef').textContent = ref;
            $('trackNow').href = pageFor('track', ref);
            document.querySelectorAll('[name=network]').forEach(input => input.onchange = instructions);
            instructions();
            $('loading').hidden = true;
            $('payLayout').hidden = false;
            $('paymentForm').onsubmit = async event => {
                event.preventDefault();
                const radios = document.querySelectorAll('[name=network]');
                const selected = network();
                const body = demo ? {stage:'reported',network:selected} : {network:selected,transaction:transfer.value};
                payButton.disabled = true;
                radios.forEach(input => input.disabled = true);
                showError('');
                try { await receipt(ref,'POST',body); location.replace(pageFor('track',ref)); }
                catch (error) { showError(error.message); payButton.disabled = false; radios.forEach(input => input.disabled = false); }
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
            const demo = testPattern.test(order.ref);
            const steps = demo ? stages : liveStages;
            const index = steps.findIndex(([key]) => key === order.stage);
            $('trackLabel').textContent = demo ? 'TEST RECEIPT' : 'ORDER STATUS';
            $('statusPanel').hidden = false;
            $('statusHeading').textContent = steps[index][1];
            $('trackInfo').textContent = num(order.quantity) + ' Facebook followers · ' + money(order.total ?? findPlan(order.quantity).ugx) + (order.network ? ' · ' + order.network : '');
            $('steps').replaceChildren(...steps.map(([,label],i) => {
                const row = create('li', i<index ? 'passed' : '',label);
                if (i===index) row.setAttribute('aria-current','step');
                return row;
            }));
            $('toPayment').hidden = index !== 0 && (demo || order.stage !== 'complete');
            $('toPayment').textContent = demo ? 'Open test payment' : order.stage === 'complete' ? 'Pay balance' : 'Pay deposit';
            $('toPayment').href = pageFor('pay',order.ref);
            const review = ['reported','balance_reported'].includes(order.stage);
            $('trackNote').textContent = demo ? 'You can simulate each stage of this test order.'
                : review ? 'THE 97 is checking the transfer. Keep your transaction ID and check this page again for confirmation.' : '';
            $('orderHelp').hidden = demo;
            $('orderHelp').href = 'https://wa.me/256762193386?text=' + encodeURIComponent('Hi THE 97, please help me with order ' + order.ref + '.');
            $('advance').hidden = !demo || index === 0 || index === stages.length-1;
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
            if (!active || !testPattern.test(active.ref) || $('advance').disabled) return;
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
        const pre = params.get('ref') || session('get','december-last-order') || session('get','december-test-last');
        if (pre) load(pre);
    }
    const views = {landing,order:orderPage,pay:paymentPage,track:trackingPage};
    views[document.body.dataset.view]();
})();
