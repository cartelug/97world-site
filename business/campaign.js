(function () {
    'use strict';

    var campaign = new URLSearchParams(window.location.search);
    if (campaign.get('utm_source') !== 'meta' || campaign.get('utm_medium') !== 'paid_social' ||
        campaign.get('utm_campaign') !== 'website_package') return;

    document.querySelectorAll('[data-website-chat]').forEach(function (link) {
        var chat = new URL(link.href);
        var message = chat.searchParams.get('text');
        chat.searchParams.set('text', 'I came from the 97 World website ad.\n\n' + message);
        link.href = chat.href;
    });

    document.querySelectorAll('[data-website-form]').forEach(function (link) {
        var checkout = new URL(link.href);
        checkout.searchParams.set('utm_source', 'meta');
        checkout.searchParams.set('utm_medium', 'paid_social');
        checkout.searchParams.set('utm_campaign', 'website_package');
        link.href = checkout.href;
    });
})();
