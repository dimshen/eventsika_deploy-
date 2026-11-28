/* ==========================================
   EVENTSIKA — DASHBOARD
========================================== */

(() => {
    "use strict";

    const THEME_KEY = "eventsika-theme";

    let previousProofFocus = null;
    let previousBodyOverflow = "";

    /* ==========================================
       JUSTIFICATIF DE PAIEMENT
    ========================================== */

    function isProofOpen() {
        return document
            .getElementById("paymentProofModal")
            ?.classList.contains("active") ?? false;
    }

    function openPaymentProof(imageUrl) {
        const modal = document.getElementById("paymentProofModal");
        const image = document.getElementById("paymentProofImage");

        if (!modal || !image || !imageUrl) return;

        if (!isProofOpen()) {
            previousProofFocus = document.activeElement;
            previousBodyOverflow = document.body.style.overflow;
        }

        image.src = imageUrl;

        modal.hidden = false;
        modal.classList.add("active");
        modal.setAttribute("role", "dialog");
        modal.setAttribute("aria-modal", "true");
        modal.setAttribute("aria-hidden", "false");
        modal.setAttribute("tabindex", "-1");

        if (
            !modal.hasAttribute("aria-label") &&
            !modal.hasAttribute("aria-labelledby")
        ) {
            modal.setAttribute("aria-label", "Justificatif de paiement");
        }

        document.body.style.overflow = "hidden";

        const closeButton = modal.querySelector(".payment-proof-close");
        (closeButton || modal).focus();
    }

    function closePaymentProof() {
        const modal = document.getElementById("paymentProofModal");

        if (!modal || !isProofOpen()) return;

        modal.classList.remove("active");
        modal.setAttribute("aria-hidden", "true");
        modal.removeAttribute("aria-modal");
        modal.hidden = true;

        document
            .getElementById("paymentProofImage")
            ?.removeAttribute("src");

        document.body.style.overflow = previousBodyOverflow;

        if (previousProofFocus?.isConnected) {
            previousProofFocus.focus();
        }

        previousProofFocus = null;
    }

    // Compatibilité avec les boutons onclick existants.
    window.openPaymentProof = openPaymentProof;
    window.closePaymentProof = closePaymentProof;

    /* ==========================================
       INITIALISATION
    ========================================== */

    function initializeDashboard() {
        if (document.body.dataset.dashboardReady === "true") return;
        document.body.dataset.dashboardReady = "true";

        const mobile = window.matchMedia("(max-width: 900px)");
        const reducedMotion = window.matchMedia(
            "(prefers-reduced-motion: reduce)"
        );

        /* MENU LATÉRAL */

        const sidebar = document.getElementById("dashboardSidebar");
        const menuButton = document.getElementById("dashboardMenuToggle");

        function setSidebarOpen(open, restoreFocus = false) {
            if (!sidebar || !menuButton) return;

            const expanded = Boolean(open && mobile.matches);

            sidebar.classList.toggle("mobile-open", expanded);

            menuButton.setAttribute("aria-expanded", String(expanded));
            menuButton.setAttribute(
                "aria-label",
                expanded ? "Fermer le menu" : "Ouvrir le menu"
            );

            const icon = menuButton.querySelector("i");

            if (icon) {
                icon.classList.toggle("fa-bars", !expanded);
                icon.classList.toggle("fa-xmark", expanded);
            }

            if (restoreFocus) menuButton.focus();
        }

        if (sidebar && menuButton) {
            menuButton.setAttribute("aria-controls", sidebar.id);

            menuButton.addEventListener("click", () => {
                setSidebarOpen(
                    !sidebar.classList.contains("mobile-open")
                );
            });

            sidebar.addEventListener("click", event => {
                if (
                    mobile.matches &&
                    event.target.closest(".dashboard-nav-link")
                ) {
                    setSidebarOpen(false);
                }
            });

            mobile.addEventListener("change", () => {
                setSidebarOpen(false);
            });

            setSidebarOpen(false);
        }

        /* MENUS PROFIL ET NOTIFICATIONS */

        const dropdowns = [];

        function createDropdown(wrapperId, buttonId, menuId) {
            const wrapper = document.getElementById(wrapperId);
            const button = document.getElementById(buttonId);
            const menu = document.getElementById(menuId);

            if (!wrapper || !button || !menu) return;

            const dropdown = {
                wrapper,
                button,
                menu,

                setOpen(open, restoreFocus = false) {
                    wrapper.classList.toggle("is-open", open);
                    menu.hidden = !open;

                    button.setAttribute("aria-expanded", String(open));

                    if (restoreFocus) button.focus();
                },
            };

            button.setAttribute("aria-controls", menu.id);

            dropdown.setOpen(false);
            dropdowns.push(dropdown);

            button.addEventListener("click", () => {
                const shouldOpen = menu.hidden;

                dropdowns.forEach(item => {
                    item.setOpen(item === dropdown && shouldOpen);
                });
            });

            menu.addEventListener("click", event => {
                if (event.target.closest("a")) {
                    dropdown.setOpen(false);
                }
            });

            wrapper.addEventListener("focusout", event => {
                if (!wrapper.contains(event.relatedTarget)) {
                    dropdown.setOpen(false);
                }
            });
        }

        createDropdown(
            "dashboardProfile",
            "dashboardProfileButton",
            "dashboardProfileMenu"
        );

        createDropdown(
            "dashboardNotifications",
            "dashboardNotificationButton",
            "dashboardNotificationMenu"
        );

        /* THÈME */

        const themeButton = document.getElementById("themeToggle");
        const themeIcon = document.getElementById("themeIcon");

        function getTheme() {
            try {
                const saved =
                    localStorage.getItem(THEME_KEY) ||
                    localStorage.getItem("theme");

                if (saved === "light" || saved === "dark") {
                    return saved;
                }
            } catch {
                // Le thème reste utilisable sans stockage local.
            }

            return document.documentElement.dataset.theme === "light"
                ? "light"
                : "dark";
        }

        function applyTheme(theme) {
            const selected = theme === "light" ? "light" : "dark";
            const dark = selected === "dark";

            document.documentElement.dataset.theme = selected;
            document.documentElement.style.colorScheme = selected;

            if (themeIcon) {
                themeIcon.classList.add("fa-solid");
                themeIcon.classList.toggle("fa-sun", dark);
                themeIcon.classList.toggle("fa-moon", !dark);
            }

            if (themeButton) {
                const label = dark
                    ? "Activer le mode clair"
                    : "Activer le mode sombre";

                themeButton.title = label;
                themeButton.setAttribute("aria-label", label);
                themeButton.setAttribute("aria-pressed", String(!dark));
            }
        }

        applyTheme(getTheme());

        themeButton?.addEventListener("click", () => {
            const theme =
                document.documentElement.dataset.theme === "dark"
                    ? "light"
                    : "dark";

            applyTheme(theme);

            try {
                localStorage.setItem(THEME_KEY, theme);
            } catch {
                // Le changement reste actif pour cette page.
            }
        });

        window.addEventListener("storage", event => {
            if (
                event.key === THEME_KEY ||
                event.key === "theme" ||
                event.key === null
            ) {
                applyTheme(getTheme());
            }
        });

        /* ANIMATIONS */

        function animateElements(selector, duration, delay, stagger) {
            if (reducedMotion.matches) return;

            document.querySelectorAll(selector).forEach((element, index) => {
                if (typeof element.animate !== "function") return;

                const animation = element.animate(
                    [
                        { opacity: 0, transform: "translateY(15px)" },
                        { opacity: 1, transform: "translateY(0)" },
                    ],
                    {
                        duration,
                        delay: delay + index * stagger,
                        easing: "ease-out",
                        fill: "backwards",
                    }
                );

                function stopForReducedMotion(event) {
                    if (event.matches) animation.cancel();
                }

                reducedMotion.addEventListener(
                    "change",
                    stopForReducedMotion
                );

                const cleanup = () => {
                    reducedMotion.removeEventListener(
                        "change",
                        stopForReducedMotion
                    );
                };

                animation.addEventListener("finish", cleanup, { once: true });
                animation.addEventListener("cancel", cleanup, { once: true });
            });
        }

        animateElements(".dashboard-stat-card", 400, 100, 80);
        animateElements(".dashboard-panel", 500, 350, 100);

        /* CLIC À L’EXTÉRIEUR */

        const proofModal = document.getElementById("paymentProofModal");

        document.addEventListener("click", event => {
            if (proofModal && event.target === proofModal) {
                closePaymentProof();
                return;
            }

            dropdowns.forEach(dropdown => {
                if (!dropdown.wrapper.contains(event.target)) {
                    dropdown.setOpen(false);
                }
            });

            if (
                sidebar &&
                menuButton &&
                mobile.matches &&
                sidebar.classList.contains("mobile-open") &&
                !sidebar.contains(event.target) &&
                !menuButton.contains(event.target)
            ) {
                setSidebarOpen(false);
            }
        });

        /* TOUCHE ÉCHAP */

        document.addEventListener("keydown", event => {
            if (event.key !== "Escape") return;

            if (isProofOpen()) {
                closePaymentProof();
                return;
            }

            const openedDropdown = dropdowns.find(
                dropdown => !dropdown.menu.hidden
            );

            if (openedDropdown) {
                openedDropdown.setOpen(false, true);
                return;
            }

            if (sidebar?.classList.contains("mobile-open")) {
                setSidebarOpen(false, true);
            }
        });

        /* NAVIGATION CLAVIER DANS LE JUSTIFICATIF */

        proofModal?.addEventListener("keydown", event => {
            if (event.key !== "Tab" || !isProofOpen()) return;

            const focusable = [...proofModal.querySelectorAll(
                'a[href], button, input, select, textarea, [tabindex]'
            )].filter(element =>
                !element.disabled &&
                element.tabIndex >= 0 &&
                !element.closest("[hidden], [inert]") &&
                element.getClientRects().length > 0
            );

            if (!focusable.length) {
                event.preventDefault();
                proofModal.focus();
                return;
            }

            const first = focusable[0];
            const last = focusable[focusable.length - 1];
            const active = document.activeElement;
            const outside = !focusable.includes(active);

            if (event.shiftKey && (active === first || outside)) {
                event.preventDefault();
                last.focus();
            } else if (!event.shiftKey && (active === last || outside)) {
                event.preventDefault();
                first.focus();
            }
        });
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeDashboard,
            { once: true }
        );
    } else {
        initializeDashboard();
    }
})();