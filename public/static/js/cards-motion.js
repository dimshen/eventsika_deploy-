/* EventSika — Apparition progressive des cartes */
(() => {
    "use strict";

    function initializeCardsMotion() {
        const cards = document.querySelectorAll(".event-card");

        if (
            !cards.length ||
            typeof Element.prototype.animate !== "function" ||
            window.matchMedia("(prefers-reduced-motion: reduce)").matches
        ) {
            return;
        }

        cards.forEach((card, index) => {
            card.animate(
                [
                    {
                        opacity: 0,
                        transform: "translateY(28px) scale(0.98)"
                    },
                    {
                        opacity: 1,
                        transform: "translateY(0) scale(1)"
                    }
                ],
                {
                    duration: 650,
                    delay: Math.min(index * 100, 600),
                    easing: "cubic-bezier(0.22, 1, 0.36, 1)",
                    fill: "backwards"
                }
            );
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeCardsMotion,
            { once: true }
        );
    } else {
        initializeCardsMotion();
    }
})();