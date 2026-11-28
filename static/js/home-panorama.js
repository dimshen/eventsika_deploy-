(() => {
    "use strict";

    function init() {
        const root = document.getElementById("esHomePanorama");

        if (!root || root.dataset.ready === "true") return;

        const stage = root.querySelector(".es-panorama-stage");
        const slides = [...root.querySelectorAll(".es-panorama-slide")];

        if (!stage || !slides.length) return;

        root.dataset.ready = "true";

        const dots = [...root.querySelectorAll("[data-slide]")];
        const previous = root.querySelector(".es-panorama-prev");
        const next = root.querySelector(".es-panorama-next");
        const motion = matchMedia("(prefers-reduced-motion: reduce)");
        const hover = matchMedia("(hover: hover) and (pointer: fine)");

        const priority = {
            premium: 0,
            vip: 1,
            standard: 2,
            free: 3
        };

        const durations = {
            premium: 15000,
            vip: 7500,
            standard: 5000,
            free: 2000
        };

        let current = null;
        let timer = null;
        let visible = true;
        let hovered = false;

        function effectiveTier(slide) {
            const tier = slide.dataset.tier;
            const expiry = Date.parse(slide.dataset.subscriptionEnd);

            return Object.hasOwn(priority, tier) &&
                tier !== "free" &&
                Number.isFinite(expiry) &&
                expiry > Date.now()
                ? tier
                : "free";
        }

        function orderedSlides() {
            return [...slides].sort((a, b) => {
                return (
                    priority[effectiveTier(a)] -
                    priority[effectiveTier(b)]
                ) || (
                    (Number(a.dataset.organizerId) || 0) -
                    (Number(b.dataset.organizerId) || 0)
                );
            });
        }

        function stop() {
            clearTimeout(timer);
            timer = null;
        }

        function reveal(slide) {
            // Défile uniquement dans le carrousel, sans déplacer la page.
            const left =
                slide.offsetLeft -
                stage.clientWidth / 2 +
                slide.offsetWidth / 2;

            stage.scrollTo({
                left: Math.max(0, left),
                behavior: motion.matches ? "instant" : "smooth"
            });
        }

        function show(slide, scroll = true) {
            if (!slide) return;

            current = slide;

            orderedSlides().forEach((item, index) => {
                item.style.order = index;
            });

            slides.forEach(item => {
                const active = item === current;
                const link = item.querySelector(".es-panorama-link");

                item.classList.toggle("is-active", active);

                // Les cartes repliées restent accessibles et sélectionnables.
                item.removeAttribute("aria-hidden");
                item.removeAttribute("inert");
                item.inert = false;

                if (link) {
                    link.setAttribute(
                        "aria-label",
                        active
                            ? `Voir les détails de ${item.dataset.eventName}`
                            : `Afficher ${item.dataset.eventName}`
                    );
                }
            });

            dots.forEach(dot => {
                dot.setAttribute(
                    "aria-pressed",
                    String(slides[Number(dot.dataset.slide)] === current)
                );
            });

            if (scroll) {
                requestAnimationFrame(() => reveal(slide));
            }
        }

        function move(step) {
            const ordered = orderedSlides();
            const index = ordered.indexOf(current);

            show(
                ordered[
                    (index + step + ordered.length) % ordered.length
                ]
            );
        }

        function play() {
            stop();

            if (
                motion.matches ||
                document.hidden ||
                !visible ||
                hovered ||
                root.contains(document.activeElement) ||
                slides.length < 2
            ) {
                return;
            }

            timer = setTimeout(() => {
                move(1);
                play();
            }, durations[effectiveTier(current)]);
        }

        slides.forEach(slide => {
            const title = slide.querySelector("h1, h2, h3");
            const link = slide.querySelector(".es-panorama-link");

            slide.dataset.eventName =
                title?.textContent.trim() || "cet événement";

            slide.addEventListener("pointerenter", () => {
                if (!hover.matches) return;

                stop();
                show(slide, false);
            });

            // Premier clic : agrandir. Second clic : ouvrir les détails.
            link?.addEventListener("click", event => {
                if (slide !== current) {
                    event.preventDefault();
                    show(slide);
                    play();
                }
            });

            link?.addEventListener("keydown", event => {
                if (event.key === "ArrowRight") {
                    event.preventDefault();
                    move(1);
                    current.querySelector(".es-panorama-link")?.focus();
                }

                if (event.key === "ArrowLeft") {
                    event.preventDefault();
                    move(-1);
                    current.querySelector(".es-panorama-link")?.focus();
                }
            });

            // Recentrer après la transition de largeur.
            slide.addEventListener("transitionend", event => {
                if (
                    slide === current &&
                    event.propertyName === "flex-grow" &&
                    !hovered
                ) {
                    reveal(slide);
                }
            });
        });

        previous?.addEventListener("click", () => {
            move(-1);
            play();
        });

        next?.addEventListener("click", () => {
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

        [previous, next].forEach(button => {
            if (button) button.hidden = slides.length < 2;
        });

        root.addEventListener("pointerenter", () => {
            if (!hover.matches) return;

            hovered = true;
            stop();
        });

        root.addEventListener("pointerleave", () => {
            hovered = false;
            play();
        });

        root.addEventListener("focusin", stop);
        root.addEventListener("focusout", () => setTimeout(play, 0));

        document.addEventListener("visibilitychange", play);
        motion.addEventListener("change", play);

        if ("IntersectionObserver" in window) {
            new IntersectionObserver(entries => {
                visible = entries[0].isIntersecting;
                play();
            }).observe(root);
        }

        show(orderedSlides()[0], false);
        play();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init, { once: true });
    } else {
        init();
    }
})();