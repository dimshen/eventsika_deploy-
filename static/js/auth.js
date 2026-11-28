/* ==========================================
   EVENTSIKA — AUTH.JS
   Thème, mots de passe et formulaires
========================================== */

(() => {
    "use strict";

    const THEME_KEY = "eventsika-theme";
    const THEME_BUTTONS = "[data-theme-toggle], .es-login-theme";

    function getTheme() {
        try {
            const saved =
                localStorage.getItem(THEME_KEY) ||
                localStorage.getItem("theme");

            return saved === "light" ? "light" : "dark";
        } catch {
            return document.documentElement.dataset.theme === "light"
                ? "light"
                : "dark";
        }
    }

    function applyTheme(theme) {
        const selected = theme === "light" ? "light" : "dark";
        const dark = selected === "dark";

        document.documentElement.dataset.theme = selected;
        document.documentElement.style.colorScheme = selected;

        document.body?.classList.toggle("dark-mode", dark);

        document.querySelectorAll(THEME_BUTTONS).forEach(button => {
            const icon = button.querySelector("i");

            if (icon) {
                icon.classList.add("fa-solid");
                icon.classList.toggle("fa-sun", dark);
                icon.classList.toggle("fa-moon", !dark);
            } else if (!button.querySelector("svg")) {
                button.textContent = dark ? "☀" : "☾";
            }

            button.setAttribute(
                "aria-label",
                dark ? "Activer le mode clair" : "Activer le mode sombre"
            );

            button.setAttribute("aria-pressed", String(!dark));
        });
    }

    function toggleTheme() {
        const theme =
                document.documentElement.dataset.theme === "dark"
                    ? "light"
                    : "dark";

        applyTheme(theme);

        try {
            localStorage.setItem(THEME_KEY, theme);
        } catch {
            // Le thème reste actif même si le stockage est indisponible.
        }
    }

    function togglePassword(inputId, button) {
        const input = document.getElementById(inputId);

        if (!input || !button) return;

        const visible = input.type === "password";

        input.type = visible ? "text" : "password";

        button.setAttribute("aria-pressed", String(visible));
        button.setAttribute(
            "aria-label",
            visible ? "Masquer le mot de passe" : "Afficher le mot de passe"
        );

        const icon = button.querySelector("i");

        if (icon) {
            icon.classList.toggle("fa-eye", !visible);
            icon.classList.toggle("fa-eye-slash", visible);
        }
    }

    function showForm(mode) {
        const login = document.getElementById("loginForm");
        const register = document.getElementById("registerForm");

        if (!login || !register) return;

        const registering = mode === "register";

        [
            [login, registering],
            [register, !registering],
        ].forEach(([form, hidden]) => {
            form.hidden = hidden;
            form.classList.toggle("hidden", hidden);
        });

        const title = document.getElementById("formTitle");
        const subtitle = document.getElementById("formSubtitle");

        if (title) {
            title.textContent = registering
                ? "Créer votre compte"
                : "Heureux de vous revoir.";
        }

        if (subtitle) {
            subtitle.textContent = registering
                ? "Rejoignez EventSika et découvrez vos prochains événements."
                : "Connectez-vous pour retrouver vos événements et réservations.";
        }
    }

    function initialize() {
        applyTheme(getTheme());

        document.querySelectorAll(THEME_BUTTONS).forEach(button => {
            // Les anciens boutons onclick conservent leur gestionnaire.
            if (!button.hasAttribute("onclick")) {
                button.addEventListener("click", toggleTheme);
            }
        });

        document.querySelectorAll(
            ".es-login-password[aria-controls], [data-password-toggle]"
        ).forEach(button => {
            if (button.hasAttribute("onclick")) return;

            button.addEventListener("click", () => {
                const inputId =
                    button.getAttribute("aria-controls") ||
                    button.dataset.passwordToggle;

                togglePassword(inputId, button);
            });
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
    }

    // Compatibilité avec les anciens attributs onclick du HTML.
    window.toggleAuthTheme = toggleTheme;
    window.togglePassword = togglePassword;
    window.showRegister = () => showForm("register");
    window.showLogin = () => showForm("login");

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initialize, {
            once: true,
        });
    } else {
        initialize();
    }
})();