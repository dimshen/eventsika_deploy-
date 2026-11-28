(() => {
    "use strict";

    function init() {
        const root = document.getElementById("esHomePanorama");

        if (!root || root.dataset.ready === "true") return;

        root.dataset.ready = "true";

        const priority = {
            premium: 0,
            vip: 1,
            standard: 2,
            free: 3
        };

        const slides = [
            ...root.querySelectorAll(".es-panorama-slide")
        ];

        if (!slides.length) return;

        const dots = [
            ...root.querySelectorAll("[data-slide]")
        ];

        const previousButton = root.querySelector(
            ".es-panorama-prev"
        );

        const nextButton = root.querySelector(
            ".es-panorama-next"
        );

        const motion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        );

        let current = null;
        let timer = null;
        let visible = true;
        let touching = false;
        let touch = null;

        function effectiveTier(slide) {
            const tier = slide.dataset.tier;

            if (
                !Object.prototype.hasOwnProperty.call(priority, tier) ||
                tier === "free"
            ) {
                return "free";
            }

            const expiresAt = Date.parse(
                slide.dataset.subscriptionEnd
            );

            return Number.isFinite(expiresAt) &&
                expiresAt > Date.now()
                ? tier
                : "free";
        }

        function organizerId(slide) {
            return Number(slide.dataset.organizerId) || 0;
        }

        function orderedSlides() {
            return [...slides].sort((a, b) => {
                const tierDifference =
                    priority[effectiveTier(a)] -
                    priority[effectiveTier(b)];

                if (tierDifference !== 0) {
                    return tierDifference;
                }

                // Même organisateur : conserve l'ordre du serveur.
                return organizerId(a) - organizerId(b);
            });
        }

        function show(slide) {
            current = slide || null;
            root.hidden = !current;

            slides.forEach(item => {
                const active = item === current;

                item.classList.toggle("is-active", active);
                item.setAttribute("aria-hidden", String(!active));
                item.inert = !active;
            });

            dots.forEach(dot => {
                const item = slides[Number(dot.dataset.slide)];

                dot.setAttribute(
                    "aria-pressed",
                    String(item === current)
                );
            });

            [previousButton, nextButton].forEach(button => {
                if (button) {
                    button.hidden = slides.length < 2;
                }
            });
        }

        function move(step) {
            const ordered = orderedSlides();

            if (!ordered.length) {
                show(null);
                return;
            }

            const index = ordered.indexOf(current);

            const targetIndex = index < 0
                ? (step < 0 ? ordered.length - 1 : 0)
                : (index + step + ordered.length) % ordered.length;

            show(ordered[targetIndex]);
        }

        /* Durée d’affichage selon l’abonnement */
        const slideDurations = {
            premium: 15000,
            vip: 7500,
            standard: 5000,
            free: 2000
        };

        function stop() {
            window.clearTimeout(timer);
            timer = null;
        }

        function play() {
            stop();

            if (
                !current ||
                motion.matches ||
                document.hidden ||
                !visible ||
                touching ||
                root.contains(document.activeElement) ||
                slides.length <= 1
            ) {
                return;
            }

            const tier = effectiveTier(current);
            const duration = slideDurations[tier] ?? slideDurations.free;

            timer = window.setTimeout(() => {
                timer = null;

                move(1);

                // Recalculer la durée pour le nouvel événement.
                play();
            }, duration);
        }

        previousButton?.addEventListener("click", () => {
            move(-1);
            play();
        });

        nextButton?.addEventListener("click", () => {
            move(1);
            play();
        });

        dots.forEach(dot => {
            dot.addEventListener("click", () => {
                const slide = slides[Number(dot.dataset.slide)];

                if (slide) show(slide);

                play();
            });
        });

        root.addEventListener("focusin", stop);

        root.addEventListener("focusout", () => {
            window.setTimeout(play, 0);
        });

        document.addEventListener("visibilitychange", play);

        motion.addEventListener("change", play);

        if ("IntersectionObserver" in window) {
            const observer = new IntersectionObserver(entries => {
                visible = entries[0].isIntersecting;
                play();
            });

            observer.observe(root);
        }

        root.addEventListener("touchstart", event => {
            const point = event.touches[0];

            if (!point) return;

            touch = {
                x: point.clientX,
                y: point.clientY
            };

            touching = true;
            stop();
        }, { passive: true });

        root.addEventListener("touchend", event => {
            const point = event.changedTouches[0];

            if (touch && point) {
                const dx = point.clientX - touch.x;
                const dy = point.clientY - touch.y;

                if (
                    Math.abs(dx) > 50 &&
                    Math.abs(dx) > Math.abs(dy)
                ) {
                    move(dx < 0 ? 1 : -1);
                }
            }

            touch = null;
            touching = false;
            play();
        }, { passive: true });

        root.addEventListener("touchcancel", () => {
            touch = null;
            touching = false;
            play();
        }, { passive: true });

        show(orderedSlides()[0]);
        play();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            init,
            { once: true }
        );
    } else {
        init();
    }
})();