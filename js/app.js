/* Progressive enhancement: ordinary links and forms still work without JS. */
(function ($) {
    'use strict';
    if (!$ || typeof $.ajax !== 'function' || !document.getElementById('browse-dashboard')) return;
    let pending = null;
    function update(target, push) {
        if (pending) pending.abort();
        const status = $('#dashboard-status');
        $('#browse-dashboard').attr('aria-busy', 'true');
        status.text('Updating variant results…');
        const request = $.ajax({url: target, dataType: 'html', timeout: 30000});
        pending = request;
        request.done(function (html) {
            const doc = new DOMParser().parseFromString(html, 'text/html');
            const dashboard = doc.getElementById('browse-dashboard');
            if (!dashboard) { window.location.assign(target); return; }
            $('#browse-dashboard').replaceWith(document.importNode(dashboard, true));
            if (push) window.history.pushState(null, '', target);
            status.text('Variant results updated.');
        }).fail(function (_, reason) {
            if (reason !== 'abort') window.location.assign(target);
        }).always(function () {
            if (pending === request) {
                pending = null;
                $('#browse-dashboard').removeAttr('aria-busy');
            }
        });
    }
    $(document).on('submit', '#browse-dashboard .browse-filters', function (event) {
        event.preventDefault();
        update(this.action + '?' + $(this).serialize(), true);
    });
    $(document).on('click', '#browse-dashboard .chart-row, #browse-dashboard .pagination a, #browse-dashboard .browse-filters > a', function (event) {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey || (event.button != null && event.button !== 0)) return;
        event.preventDefault();
        update(this.href, true);
    });
    $(window).on('popstate', function () { update(window.location.href, false); });
    $(document).on('click focusin keydown', '.position-bin', function (event) {
        if (event.type === 'keydown' && event.key !== 'Enter' && event.key !== ' ') return;
        if (event.type === 'keydown') event.preventDefault();
        $('.position-description').text($(this).attr('data-description'));
    });
})(window.jQuery);
