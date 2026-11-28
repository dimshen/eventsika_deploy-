/* EventSika — Carrousel des abonnés payants.
   Ordre : Premium → VIP → Standard, puis reprise au début.
*/

document.addEventListener("DOMContentLoaded", () => {
    const root = document.getElementById("heroCarousel");

    if (!root || root.dataset.subscriptionCarouselReady) return;

    root.dataset.subscriptionCarouselReady = "true";

    const priority = {
        premium: 0,
        vip: 1,
        standard: 2,
    };

    const slides = [...root.querySelectorAll(".hero-slide")]
        .filter(slide => Object.hasOwn(priority, slide.dataset.tier))
        .sort(
            (a, b) =>
                priority[a.dataset.tier] - priority[b.dataset.tier]
        );

    const previousButton = root.querySelector(".hero-prev");
    const nextButton = root.querySelector(".hero-next");
    const pauseButton = root.querySelector(".hero-autoplay");

    const reducedMotion = window.matchMedia(
        "(prefers-reduced-motion: reduce)"
    );

    let current = null;
    let timer = null;
    let visible = true;
    let touchStart = null;

    function eligibleSlides() {
        const now = Date.now();

        return slides.filter(slide => {
            const expiresAt = Date.parse(
                slide.dataset.subscriptionEnd
            );

            return Number.isFinite(expiresAt) && expiresAt > now;
        });
    }

    function stop() {
        window.clearInterval(timer);
        timer = null;
    }

    function show(slide, available = eligibleSlides()) {
        current = slide || null;
        root.hidden = !current;

        if (!current) stop();

        const center = available.indexOf(current);

        slides.forEach(item => {
            const index = available.indexOf(item);
            const active = item === current;

            let offset = 999;

            if (current && index !== -1) {
                offset =
                    (index - center + available.length) %
                    available.length;

                if (offset > available.length / 2) {
                    offset -= available.length;
                }
            }

            item.dataset.position = String(offset);
            item.classList.toggle("is-active", active);
            item.setAttribute("aria-hidden", String(!active));
            item.inert = !active;
        });

        const singleSlide = available.length <= 1;

        if (previousButton) previousButton.disabled = singleSlide;
        if (nextButton) nextButton.disabled = singleSlide;
    }

    function move(step) {
        const available = eligibleSlides();

        if (!available.length) {
            show(null, available);
            return;
        }

        const index = available.indexOf(current);

        const targetIndex = index === -1
            ? (step < 0 ? available.length - 1 : 0)
            : (
                index + step + available.length
            ) % available.length;

        show(available[targetIndex], available);
    }

    function play() {
        stop();

        if (
            !current ||
            !visible ||
            document.hidden ||
            reducedMotion.matches
        ) {
            return;
        }

        timer = window.setInterval(() => move(1), 5000);
    }

    function manualMove(step) {
        move(step);
        play();
    }

    previousButton?.addEventListener(
        "click",
        () => manualMove(-1)
    );

    nextButton?.addEventListener(
        "click",
        () => manualMove(1)
    );

    pauseButton?.addEventListener("click", () => {
        paused = !paused;

        pauseButton.textContent = paused ? "Reprendre" : "Pause";
        pauseButton.setAttribute("aria-pressed", String(paused));

        play();
    });

    document.addEventListener("visibilitychange", () => {
        if (!document.hidden) {
            const available = eligibleSlides();

            show(
                available.includes(current)
                    ? current
                    : available[0],
                available
            );
        }

        play();
    });

    reducedMotion.addEventListener("change", play);

    if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver(entries => {
            visible =
                entries[0].isIntersecting &&
                entries[0].intersectionRatio >= 0.5;

            play();
        }, { threshold: 0.5 });

        observer.observe(root);
    }

    root.addEventListener("touchstart", event => {
        touchStart = {
            x: event.touches[0].clientX,
            y: event.touches[0].clientY,
        };

        stop();
    }, { passive: true });

    root.addEventListener("touchend", event => {
        if (!touchStart) return;

        const dx =
            event.changedTouches[0].clientX - touchStart.x;

        const dy =
            event.changedTouches[0].clientY - touchStart.y;

        touchStart = null;

        if (Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) {
            manualMove(dx < 0 ? 1 : -1);
        } else {
            play();
        }
    }, { passive: true });

    root.addEventListener("touchcancel", () => {
        touchStart = null;
        play();
    }, { passive: true });

    const available = eligibleSlides();

    show(available[0], available);
    play();
});