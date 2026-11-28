(() => {
    'use strict';
    function init() {
        const root = document.getElementById('esHomePanorama');
        if (!root || root.dataset.ready) return;
        root.dataset.ready = 'true';
        const priority = {premium: 0, vip: 1, standard: 2};
        const original = [...root.querySelectorAll('.es-panorama-slide')];
        const slides = [...original].sort((a, b) => priority[a.dataset.tier] - priority[b.dataset.tier]);
        const dots = [...root.querySelectorAll('[data-slide]')];
        const motion = window.matchMedia('(prefers-reduced-motion: reduce)');
        let current = null;
        let timer = null;
        let visible = true;
        let touching = false;
        let touch = null;
        const eligible = slide => Object.hasOwn(priority, slide.dataset.tier)
            && Date.parse(slide.dataset.subscriptionEnd) > Date.now();
        const available = () => slides.filter(eligible);
        function show(slide) {
            current = slide || null;
            root.hidden = !current;
            slides.forEach(item => {
                const active = item === current;
                item.classList.toggle('is-active', active);
                item.setAttribute('aria-hidden', String(!active));
                item.inert = !active;
            });
            dots.forEach(dot => {
                const item = original[Number(dot.dataset.slide)];
                dot.hidden = !eligible(item);
                dot.setAttribute('aria-pressed', String(item === current));
            });
            root.querySelectorAll('.es-panorama-prev,.es-panorama-next').forEach(button => {
                button.hidden = available().length < 2;
            });
        }
        function move(step) {
            const pool = available();
            const index = pool.indexOf(current);
            show(pool.length ? pool[(index + step + pool.length) % pool.length] : null);
        }
        function play() {
            clearInterval(timer);
            timer = null;
            if (motion.matches || document.hidden || !visible || touching || root.contains(document.activeElement)) return;
            if (available().length > 1) timer = setInterval(() => move(1), 5000);
        }
        root.querySelector('.es-panorama-prev')?.addEventListener('click', () => {move(-1); play();});
        root.querySelector('.es-panorama-next')?.addEventListener('click', () => {move(1); play();});
        dots.forEach(dot => dot.addEventListener('click', () => {
            const slide = original[Number(dot.dataset.slide)];
            if (eligible(slide)) show(slide);
            play();
        }));
        root.addEventListener('focusin', () => {clearInterval(timer); timer = null;});
        root.addEventListener('focusout', () => setTimeout(play, 0));
        document.addEventListener('visibilitychange', () => {
            if (!current || !eligible(current)) show(available()[0]);
            play();
        });
        motion.addEventListener('change', play);
        if ('IntersectionObserver' in window) {
            new IntersectionObserver(entries => {
                visible = entries[0].isIntersecting;
                play();
            }).observe(root);
        }
        root.addEventListener('touchstart', event => {
            touch = {x: event.touches[0].clientX, y: event.touches[0].clientY};
            touching = true;
            play();
        }, {passive: true});
        root.addEventListener('touchend', event => {
            if (touch) {
                const dx = event.changedTouches[0].clientX - touch.x;
                const dy = event.changedTouches[0].clientY - touch.y;
                if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) move(dx < 0 ? 1 : -1);
            }
            touch = null;
            touching = false;
            play();
        }, {passive: true});
        root.addEventListener('touchcancel', () => {touch = null; touching = false; play();}, {passive: true});
        // Vérifier les expirations même si l'animation automatique est arrêtée.
        setInterval(() => {
            if (!current || !eligible(current)) {show(available()[0]); play();}
        }, 1000);
        show(available()[0]);
        play();
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once: true});
    else init();
})();
