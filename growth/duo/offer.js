(function () {
    'use strict';

    const pricing = window.K97Pricing;
    if (!pricing) return;

    const bundles = pricing.BUNDLES.filter(bundle => bundle.platforms && bundle.platforms.length === 2);
    if (!bundles.length) return;

    const pairs = document.getElementById('pairs');
    const region = document.getElementById('region');
    for (const [code, details] of Object.entries(pricing.REGIONS)) {
        region.add(new Option(details.name + ' · ' + details.currency, code));
    }
    region.value = pricing.Region.get() || 'UG';

    bundles.forEach((bundle, index) => {
        const label = document.createElement('label');
        label.className = 'pair m-press';
        const radio = document.createElement('input');
        radio.type = 'radio';
        radio.name = 'bundle';
        radio.value = bundle.id;
        radio.checked = index === 0;

        const choice = document.createElement('span');
        const marks = document.createElement('span');
        marks.className = 'marks';
        for (const key of bundle.platforms) {
            const image = document.createElement('img');
            image.src = pricing.PLAT_META[key].logo;
            image.alt = '';
            marks.appendChild(image);
        }
        choice.append(marks, bundle.name);
        label.append(radio, choice);
        pairs.appendChild(label);
    });

    function update() {
        const selected = pairs.querySelector('input:checked').value;
        const bundle = bundles.find(item => item.id === selected);
        const currency = pricing.Region.data(region.value).currency;
        const amount = pricing.localPrice(bundle.usd, currency);
        const deposit = pricing.roundMoney(amount / 2, currency);
        document.getElementById('total').textContent = pricing.money(amount, currency);
        document.getElementById('deposit').textContent = pricing.money(deposit, currency);
        document.getElementById('balance').textContent = pricing.money(amount - deposit, currency);

        const query = new URLSearchParams({ bundle: bundle.id, region: region.value });
        document.getElementById('review').href = '/growth/?' + query + '#combosSec';
    }

    pairs.addEventListener('change', update);
    region.addEventListener('change', function () {
        pricing.Region.set(region.value);
        update();
        if (window.Motion) window.Motion.flash(document.getElementById('total'));
    });
    // Restored radio and select values on browser Back should update the quote too.
    window.addEventListener('pageshow', update);
    update();
    document.getElementById('regionLabel').hidden = false;
    document.getElementById('orderOptions').hidden = false;
    document.getElementById('fallback').hidden = true;
})();
