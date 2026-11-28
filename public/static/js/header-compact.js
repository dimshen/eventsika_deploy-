(() => {
    function initializeHeader() {
        const header = document.getElementById('esHeader');
        if (!header || header.dataset.initialized) return;
        header.dataset.initialized = 'true';
        const toggle = document.getElementById('esMobileToggle');
        const panel = document.getElementById('esNavPanel');
        const disclosures = [...header.querySelectorAll('.es-disclosure')];
        const breakpoint = window.matchMedia('(max-width: 1060px)');
        header.classList.add('es-ready');
        header.querySelectorAll('.es-nav a').forEach(link => {
            const target = new URL(link.href, window.location.href);
            if (target.origin === window.location.origin && target.pathname === window.location.pathname) {
                link.setAttribute('aria-current', 'page');
                const group = link.closest('.es-disclosure');
                if (group) group.querySelector('summary').classList.add('es-current-group');
            }
        });
        function closeDisclosures(except = null) {
            disclosures.forEach(item => { if (item !== except) item.open = false; });
        }
        function setMobile(open) {
            header.classList.toggle('es-mobile-open', open);
            toggle.setAttribute('aria-expanded', String(open));
            toggle.setAttribute('aria-label', open ? 'Fermer le menu' : 'Ouvrir le menu');
            const icon = toggle.querySelector('i');
            icon.classList.toggle('fa-bars', !open);
            icon.classList.toggle('fa-xmark', open);
            if (!open) closeDisclosures();
        }
        toggle.addEventListener('click', () => setMobile(!header.classList.contains('es-mobile-open')));
        disclosures.forEach(item => {
            item.addEventListener('toggle', () => {
                if (item.open) closeDisclosures(item);
            });
        });
        document.addEventListener('click', event => {
            if (!header.contains(event.target)) {
                closeDisclosures();
                if (breakpoint.matches) setMobile(false);
            }
        });
        document.addEventListener('keydown', event => {
            if (event.key !== 'Escape') return;
            const opened = disclosures.find(item => item.open);
            if (opened) {
                const inside = opened.contains(document.activeElement);
                opened.open = false;
                if (inside) opened.querySelector('summary').focus();
            } else if (header.classList.contains('es-mobile-open')) {
                setMobile(false);
                toggle.focus();
            }
        });
        header.addEventListener('focusout', () => {
            setTimeout(() => {
                disclosures.forEach(item => {
                    if (item.open && !item.contains(document.activeElement)) item.open = false;
                });
            }, 0);
        });
        panel.addEventListener('click', event => {
            if (event.target.closest('a') && breakpoint.matches) setMobile(false);
        });
        breakpoint.addEventListener('change', () => setMobile(false));
        // theme.js et notifications.js restent responsables de leurs commandes.
    }
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', initializeHeader, {once:true});
    } else initializeHeader();
})();
