
document.addEventListener("DOMContentLoaded", () => {

    const config = document.getElementById("session-config");

    if (!config) return;

    const activityUrl = config.dataset.activityUrl;
    const logoutUrl = config.dataset.logoutUrl;
    const loginUrl = config.dataset.loginUrl;
    const csrfToken = config.dataset.csrf;

    const TIMEOUT = 30 *60 * 1000;
    const SYNC_INTERVAL = 60 * 1000;

    const STORAGE_KEY = "eventsika_last_activity";

    let lastActivity = Date.now();
    let lastSync = 0;
    let loggingOut = false;

    const stored = Number(localStorage.getItem(STORAGE_KEY));
    const resetActivity = config.dataset.resetActivity === "true";

    if (resetActivity) {
        lastActivity = Date.now();
        localStorage.setItem(STORAGE_KEY, String(lastActivity));
    } else if (stored > 0 && stored <= Date.now()) {
        lastActivity = stored;
    } else {
        localStorage.setItem(STORAGE_KEY, String(lastActivity));
    }

    function redirectToLogin() {
        window.location.replace(loginUrl);
    }

    async function logoutInactiveUser() {

        if (loggingOut) return;

        loggingOut = true;

        try {
            await fetch(logoutUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "X-CSRFToken": csrfToken
                }
            });
        } catch (error) {
            console.error(error);
        }

        localStorage.removeItem(STORAGE_KEY);
        redirectToLogin();
    }

    async function syncActivity() {

        if (loggingOut) return;

        const now = Date.now();

        if (now - lastSync < SYNC_INTERVAL) return;

        lastSync = now;

        try {
            const response = await fetch(activityUrl, {
                method: "POST",
                credentials: "same-origin",
                headers: {
                    "X-CSRFToken": csrfToken
                }
            });

            if (response.status === 401) {
                await logoutInactiveUser();
            }

        } catch (error) {
            console.error("Synchronisation impossible :", error);
        }
    }

    function recordActivity() {

        if (loggingOut) return;

        const now = Date.now();

        if (now - lastActivity >= TIMEOUT) {
            logoutInactiveUser();
            return;
        }

        lastActivity = now;

        localStorage.setItem(
            STORAGE_KEY,
            String(lastActivity)
        );

        syncActivity();
    }

    [
        "click",
        "keydown",
        "scroll",
        "touchstart"
    ].forEach(eventName => {
        document.addEventListener(
            eventName,
            recordActivity,
            { passive: true }
        );
    });

    window.addEventListener("storage", event => {

        if (event.key === STORAGE_KEY && event.newValue) {
            const value = Number(event.newValue);

            if (value > lastActivity) {
                lastActivity = value;
            }
        }
    });

    setInterval(() => {

        if (Date.now() - lastActivity >= TIMEOUT) {
            logoutInactiveUser();
        }

    }, 1000);

    document.addEventListener("visibilitychange", () => {

        if (document.visibilityState === "visible") {
            if (Date.now() - lastActivity >= TIMEOUT) {
                logoutInactiveUser();
            }
        }
    });
    // Synchroniser la session et consommer le signal de connexion.
    syncActivity();
});
