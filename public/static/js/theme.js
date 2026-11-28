
document.addEventListener("DOMContentLoaded", () => {
    const STORAGE_KEY = "eventsika-theme";
    const root = document.documentElement;

    // Lire le thème enregistré
    function getSavedTheme() {
        try {
            return localStorage.getItem(STORAGE_KEY) === "light"
                ? "light"
                : "dark";
        } catch (error) {
            return "dark";
        }
    }

    // Appliquer le thème
    function applyTheme(theme) {
        const selectedTheme = theme === "light" ? "light" : "dark";

        root.setAttribute("data-theme", selectedTheme);
        root.style.colorScheme = selectedTheme;

        // Mettre à jour tous les boutons
        document.querySelectorAll("[data-theme-toggle]").forEach(button => {
            const icon = button.querySelector("i");

            if (icon) {
                icon.className = selectedTheme === "dark"
                    ? "fa-solid fa-sun"
                    : "fa-solid fa-moon";
            }

            button.setAttribute(
                "aria-label",
                selectedTheme === "dark"
                    ? "Activer le mode clair"
                    : "Activer le mode sombre"
            );

            button.setAttribute(
                "title",
                selectedTheme === "dark"
                    ? "Mode clair"
                    : "Mode sombre"
            );
        });
    }

    // Enregistrer le thème
    function saveTheme(theme) {
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (error) {
            // Le thème reste utilisable pendant la session
        }
    }

    // Charger le thème au démarrage
    applyTheme(getSavedTheme());

    // Écouter les clics sur les boutons
    document.querySelectorAll("[data-theme-toggle]").forEach(button => {
        button.addEventListener("click", () => {
            const currentTheme = root.getAttribute("data-theme");

            const newTheme = currentTheme === "dark"
                ? "light"
                : "dark";

            applyTheme(newTheme);
            saveTheme(newTheme);
        });
    });
});
