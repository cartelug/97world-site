'use strict';
(() => {
    const hosted = 'https://the97-uganda-checkout-test.workspace-694361.chatgpt.site';
    const $ = id => document.getElementById(id);
    if (location.origin !== hosted) {
        location.replace(hosted + '/december/manage/');
        return;
    }
    const amount = value => 'UGX ' + value.toLocaleString('en-UG');
    const status = {
        created:'Awaiting deposit', reported:'Deposit to verify', verified:'Deposit verified',
        running:'Delivery in progress', complete:'Delivered · Balance due',
        balance_reported:'Balance to verify', settled:'Paid in full'
    };
    const actions = {
        reported:['verified','Confirm received deposit','deposit'],
        verified:['running','Start delivery'],
        running:['complete','Mark delivery complete'],
        balance_reported:['settled','Confirm received balance','balance']
    };
    const message = text => { $('notice').textContent = text; $('notice').hidden = !text; };
    let cursor;

    async function request(path, data) {
        const response = await fetch('/manage/orders' + path, {
            method: data ? 'POST' : 'GET', cache:'no-store',
            ...(data && {headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})
        });
        if (response.status === 403) {
            $('signIn').hidden = false;
            throw new Error('Sign in with the ChatGPT account that owns this site.');
        }
        const result = await response.json();
        if (!response.ok) throw new Error(result.error);
        return result;
    }
    function node(tag, text, className = '') {
        const element = document.createElement(tag);
        element.className = className;
        element.textContent = text;
        return element;
    }
    function link(text, href) {
        const anchor = node('a', text, 'inline');
        anchor.href = href;
        anchor.target = '_blank';
        anchor.rel = 'noopener noreferrer';
        return anchor;
    }
    function render(order) {
        const card = node('article','','panel admin-order');
        const contact = 'https://wa.me/' + order.phone.replace(/^\+/, '') + '?text=' +
            encodeURIComponent('Hi, this is THE 97 Growth following up about order ' + order.ref + '.');
        card.append(node('h2',order.ref),node('p',status[order.stage] || order.stage),
            node('p',order.quantity.toLocaleString('en-UG') + ' followers · ' + amount(order.total)),
            node('p',new Date(order.created).toLocaleString('en-UG',{timeZone:'Africa/Kampala'})),
            link('Open Facebook Page',order.page),document.createTextNode(' · '),
            link('Contact ' + order.phone,contact),document.createTextNode(' · '),
            link('Customer tracking link','/december/track/?ref=' + encodeURIComponent(order.ref)));
        for (const [kind, payment] of Object.entries(order.payments)) {
            card.append(node('p',(kind === 'deposit' ? 'Deposit' : 'Balance') + ' · ' + amount(order[kind]) +
                ' · ' + payment.network + ' · Transaction ID ' + payment.transaction));
        }
        const action = actions[order.stage];
        if (!action) return card;
        const [stage,label,kind] = action;
        const form = document.createElement('form');
        const button = node('button',label,'button primary m-press');
        const feedback = node('p','','field-note');
        feedback.setAttribute('role','status');
        let received;
        if (kind) {
            const fieldLabel = node('label','Amount actually received in UGX');
            received = document.createElement('input');
            received.required = true;
            received.type = 'number';
            received.min = '1';
            received.step = '1';
            received.inputMode = 'numeric';
            fieldLabel.append(received);
            form.append(fieldLabel);
        }
        form.append(button,feedback);
        form.onsubmit = async event => {
            event.preventDefault();
            if (button.disabled) return;
            button.disabled = true;
            feedback.textContent = 'Updating order…';
            try {
                const updated = await request('/' + encodeURIComponent(order.ref),{stage,...(kind && {amount:Number(received.value)})});
                card.replaceWith(render(updated));
            } catch (error) { feedback.textContent = error.message; button.disabled = false; }
        };
        card.append(form);
        return card;
    }
    async function load(append) {
        $('more').disabled = $('refresh').disabled = true;
        message('Loading orders…');
        try {
            const result = await request(append && cursor ? '?cursor=' + encodeURIComponent(cursor) : '');
            if (!append) $('orders').replaceChildren();
            $('orders').append(...result.orders.map(render));
            cursor = result.cursor;
            $('more').hidden = !cursor;
            $('refresh').hidden = false;
            $('signIn').hidden = true;
            message(result.orders.length ? '' : 'There are no December orders yet.');
        } catch (error) { message(error.message); }
        finally { $('refresh').disabled = $('more').disabled = false; }
    }
    $('refresh').onclick = () => load(false);
    $('more').onclick = () => load(true);
    load(false);
})();
