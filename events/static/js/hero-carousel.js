/* Priorités : 3 Premium, 1 VIP, 1 Standard encore inédit dans la journée.
   Aucun événement dupliqué dans le DOM. Les flèches parcourent les cartes éligibles. */
function createTierScheduler() {
    const pattern = ['premium', 'premium', 'premium', 'vip', 'standard'];
    let cursor = 0;
    const positions = {premium: 0, vip: 0, standard: 0};
    return {
        next(pools) {
            for (let attempts = 0; attempts < pattern.length; attempts++) {
                const tier = pattern[cursor++ % pattern.length];
                const pool = pools[tier] || [];
                if (pool.length) return pool[positions[tier]++ % pool.length];
            }
            return null;
        }
    };
}
function isCarouselEligible(tier, eventId, endsAt, seen, now = Date.now()) {
    const end = Date.parse(endsAt);
    return ['premium', 'vip', 'standard'].includes(tier) && Number.isFinite(end) && end > now
        && (tier !== 'standard' || !seen.has(String(eventId)));
}
if (typeof module !== 'undefined' && module.exports) module.exports = {createTierScheduler, isCarouselEligible};
if (typeof document !== 'undefined') document.addEventListener('DOMContentLoaded', () => {
    const root = document.getElementById('heroCarousel');
    if (!root || root.dataset.subscriptionCarouselReady) return;
    root.dataset.subscriptionCarouselReady = 'true';
    const slides = [...root.querySelectorAll('.hero-slide')];
    if (!slides.length) return;
    const prev = root.querySelector('.hero-prev');
    const next = root.querySelector('.hero-next');
    const pause = root.querySelector('.hero-autoplay');
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
    const key = 'eventsika_carousel_standard_daily';
    let day = root.dataset.carouselDay;
    let seen = new Set();
    let current = null;
    let timer = null;
    let impression = null;
    let hover = false;
    let paused = false;
    let visible = true;
    const scheduler = createTierScheduler();
    // Caler le changement de journée sur Madagascar, comme le serveur Django.
    function today() {
        const parts = new Intl.DateTimeFormat('en', {timeZone: 'Indian/Antananarivo', year: 'numeric', month: '2-digit', day: '2-digit'}).formatToParts(new Date());
        const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
        return `${values.year}-${values.month}-${values.day}`;
    }
    function readSeen() {
        const date = today();
        if (day !== date) { day = date; seen.clear(); }
        try {
            const record = JSON.parse(localStorage.getItem(key) || 'null');
            if (record?.day === day && Array.isArray(record.ids)) {
                record.ids.forEach(id => seen.add(String(id)));
            }
        } catch (_) { /* Repli en mémoire pour cet onglet. */ }
    }
    function valid(slide) {
        const expires = Date.parse(slide.dataset.subscriptionEnd);
        return Number.isFinite(expires) && expires > Date.now();
    }
    function candidates() {
        readSeen();
        return slides.filter(slide => isCarouselEligible(slide.dataset.tier, slide.dataset.eventId, slide.dataset.subscriptionEnd, seen));
    }
    function pools() {
        const groups = {premium: [], vip: [], standard: []};
        candidates().forEach(slide => groups[slide.dataset.tier]?.push(slide));
        return groups;
    }
    function recordImpression() {
        clearTimeout(impression);
        if (!current || current.dataset.tier !== 'standard' || !visible || document.hidden) return;
        const target = current;
        impression = setTimeout(() => {
            if (current !== target || !visible || document.hidden || !valid(target)) return;
            readSeen();
            seen.add(target.dataset.eventId);
            try { localStorage.setItem(key, JSON.stringify({day, ids: [...seen]})); } catch (_) {}
        }, 1000);
    }
    function show(slide) {
        clearTimeout(impression);
        if (!slide) { stop(); root.hidden = true; return; }
        current = slide;
        root.hidden = false;
        const displayed = slides.filter(item => valid(item) && (item === current || item.dataset.tier !== 'standard' || !seen.has(item.dataset.eventId)));
        const center = displayed.indexOf(current);
        slides.forEach(item => {
            const index = displayed.indexOf(item);
            let offset = index < 0 ? 999 : (index - center + displayed.length) % displayed.length;
            if (offset !== 999 && offset > displayed.length / 2) offset -= displayed.length;
            item.dataset.position = String(offset);
            item.classList.toggle('is-active', item === current);
            item.setAttribute('aria-hidden', String(item !== current));
            item.inert = item !== current;
        });
        recordImpression();
    }
    function advance() { show(scheduler.next(pools())); }
    function stop() { clearInterval(timer); timer = null; }
    function play() {
        stop();
        if (paused || hover || !visible || document.hidden || root.contains(document.activeElement) || reduced.matches) return;
        if (!candidates().length && current && !valid(current)) { show(null); return; }
        if (slides.length > 1) timer = setInterval(advance, 5000);
        else if (current) timer = setInterval(() => { if (!valid(current)) show(null); }, 5000);
    }
    function manual(step) {
        const available = candidates();
        const pool = current && valid(current) && !available.includes(current) ? [current, ...available] : available;
        const index = pool.indexOf(current);
        const target = pool[(index + step + pool.length) % pool.length];
        show(target || null); play();
    }
    prev?.addEventListener('click', () => manual(-1));
    next?.addEventListener('click', () => manual(1));
    pause?.addEventListener('click', () => {
        paused = !paused;
        pause.textContent = paused ? 'Reprendre' : 'Pause';
        pause.setAttribute('aria-pressed', String(paused));
        play();
    });
    root.addEventListener('mouseenter', () => { hover = true; stop(); });
    root.addEventListener('mouseleave', () => { hover = false; play(); });
    root.addEventListener('focusin', stop);
    root.addEventListener('focusout', () => setTimeout(play, 0));
    document.addEventListener('visibilitychange', () => { recordImpression(); play(); });
    reduced.addEventListener('change', play);
    window.addEventListener('storage', event => { if (event.key === key) readSeen(); });
    if ('IntersectionObserver' in window) new IntersectionObserver(entries => {
        visible = entries[0].isIntersecting && entries[0].intersectionRatio >= 0.5;
        recordImpression(); play();
    }, {threshold: 0.5}).observe(root);
    let start;
    root.addEventListener('touchstart', event => { start = {x: event.touches[0].clientX, y: event.touches[0].clientY}; stop(); }, {passive: true});
    root.addEventListener('touchend', event => {
        if (!start) return;
        const dx = event.changedTouches[0].clientX - start.x;
        const dy = event.changedTouches[0].clientY - start.y;
        start = null;
        if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) manual(dx < 0 ? 1 : -1);
        else play();
    }, {passive: true});
    root.addEventListener('touchcancel', () => { start = null; play(); }, {passive: true});
    readSeen(); advance(); play();
});
