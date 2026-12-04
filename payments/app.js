(function () {
    'use strict';

    var status = document.getElementById('copy-status');
    document.querySelectorAll('[data-copy]').forEach(function (button) {
        var number = document.getElementById(button.dataset.copy);
        button.hidden = false;
        button.addEventListener('click', async function () {
            try {
                await navigator.clipboard.writeText(number.textContent);
                button.textContent = 'Copied';
                status.textContent = 'Wallet number copied.';
                if (window.Motion) window.Motion.flash(number);
            } catch (error) {
                var range = document.createRange();
                range.selectNodeContents(number);
                var selection = window.getSelection();
                selection.removeAllRanges();
                selection.addRange(range);
                status.textContent = 'Wallet number selected. Copy it from your browser.';
            }
        });
    });
})();
