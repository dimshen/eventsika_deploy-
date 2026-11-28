
document.addEventListener("DOMContentLoaded", function () {

    /* =========================================================
       EVENTSIKA - CARROUSEL HERO
    ========================================================= */

    const eventSlides = document.querySelectorAll(".event-slide");
    const photoSlides = document.querySelectorAll(".photo-slide");

    const previousButton = document.getElementById("prevEvent");
    const nextButton = document.getElementById("nextEvent");

    const currentCounter = document.getElementById("currentEvent");
    const totalCounter = document.getElementById("totalEvents");

    if (
        eventSlides.length > 0 &&
        previousButton &&
        nextButton &&
        currentCounter &&
        totalCounter
    ) {

        let currentIndex = 0;

        totalCounter.textContent = eventSlides.length;

        function displayEvent(index) {

            eventSlides.forEach(function (slide, i) {
                slide.classList.toggle("active", i === index);
            });

            photoSlides.forEach(function (photo, i) {
                photo.classList.toggle("active", i === index);
            });

            currentCounter.textContent = index + 1;
        }

        function nextEvent() {
            currentIndex = (currentIndex + 1) % eventSlides.length;
            displayEvent(currentIndex);
        }

        function previousEvent() {
            currentIndex =
                (currentIndex - 1 + eventSlides.length) %
                eventSlides.length;

            displayEvent(currentIndex);
        }

        previousButton.addEventListener("click", previousEvent);
        nextButton.addEventListener("click", nextEvent);

        displayEvent(currentIndex);
    }


    /* =========================================================
       EVENTSIKA - MENU MOBILE RESPONSIVE
    ========================================================= */

    const mobileMenu = document.getElementById("mobileMenuButton");
    const mobilePanel = document.getElementById("navMobilePanel");

    if (mobileMenu && mobilePanel) {

        function setMenuState(isOpen) {

            // Ouvrir ou fermer le panneau complet
            mobilePanel.classList.toggle("mobile-open", isOpen);

            // Modifier l'apparence du bouton
            mobileMenu.classList.toggle("active", isOpen);

            // Accessibilité
            mobileMenu.setAttribute(
                "aria-expanded",
                String(isOpen)
            );

            mobileMenu.setAttribute(
                "aria-label",
                isOpen ? "Fermer le menu" : "Ouvrir le menu"
            );

            // Changer l'icône hamburger / fermeture
            const icon = mobileMenu.querySelector("i");

            if (icon) {
                icon.classList.toggle("fa-bars", !isOpen);
                icon.classList.toggle("fa-xmark", isOpen);
            }
        }

        function closeMobileMenu() {
            setMenuState(false);
        }

        // État initial
        closeMobileMenu();


        /* OUVERTURE / FERMETURE */

        mobileMenu.addEventListener("click", function (event) {

            event.preventDefault();
            event.stopPropagation();

            const isOpen = mobilePanel.classList.contains("mobile-open");

            setMenuState(!isOpen);
        });


        /* FERMER APRÈS UN CLIC SUR UN LIEN */

        mobilePanel.querySelectorAll("a").forEach(function (link) {

            link.addEventListener("click", function () {
                closeMobileMenu();
            });

        });


        /* FERMER EN CLIQUANT À L'EXTÉRIEUR */

        document.addEventListener("click", function (event) {

            const clickedInsidePanel =
                mobilePanel.contains(event.target);

            const clickedMenuButton =
                mobileMenu.contains(event.target);

            if (
                !clickedInsidePanel &&
                !clickedMenuButton
            ) {
                closeMobileMenu();
            }

        });


        /* FERMER AVEC LA TOUCHE ÉCHAP */

        document.addEventListener("keydown", function (event) {

            if (event.key === "Escape") {
                closeMobileMenu();
            }

        });


        /* FERMER AU RETOUR EN MODE ORDINATEUR */

        window.addEventListener("resize", function () {

            if (window.innerWidth > 1050) {
                closeMobileMenu();
            }

        });

    }

});

(() => {
    const hero = document.getElementById("heroCarousel");
    if (!hero) return;

    const thumbnails = [...hero.querySelectorAll(".hero-thumbnail")];
    const indicators = [...hero.querySelectorAll(".hero-indicator")];
    const slides = [...hero.querySelectorAll(".hero-slide")];

    // Réutilise les indicateurs et le fonctionnement existant.
    thumbnails.forEach((thumbnail, index) => {
        thumbnail.addEventListener("click", () => {
            indicators[index]?.click();
        });
    });

    function syncThumbnails() {
        const activeIndex = slides.findIndex(
            slide => slide.classList.contains("is-active")
        );

        thumbnails.forEach((thumbnail, index) => {
            const active = index === activeIndex;
            thumbnail.classList.toggle("is-active", active);
            thumbnail.setAttribute("aria-pressed", String(active));
        });
    }

    const observer = new MutationObserver(syncThumbnails);
    slides.forEach(slide => {
        observer.observe(slide, {
            attributes: true,
            attributeFilter: ["class"]
        });
    });

    syncThumbnails();
})();