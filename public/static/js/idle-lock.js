/* ==========================================
   EVENTSIKA — VERROUILLAGE APRÈS INACTIVITÉ
   La durée est définie et vérifiée par Django.
========================================== */

(() => {
    "use strict";

    function initializeIdleLock() {
        const config = document.getElementById("esIdleConfig");
        const dialog = document.getElementById("esIdleDialog");
        const form = document.getElementById("esIdleForm");
        const password = document.getElementById("esIdlePassword");
        const errorBox = document.getElementById("esIdleError");

        if (!config || !dialog || !form || !password || !errorBox) {
            return;
        }

        if (config.dataset.ready === "true") return;

        const csrfInput = form.querySelector(
            '[name="csrfmiddlewaretoken"]'
        );
        const submitButton = form.querySelector(
            'button[type="submit"]'
        );

        const urls = {
            status: config.dataset.status,
            activity: config.dataset.activity,
            lock: config.dataset.lock,
            unlock: config.dataset.unlock,
            login: config.dataset.login
        };

        if (
            !csrfInput ||
            !submitButton ||
            Object.values(urls).some(url => !url)
        ) {
            console.error(
                "EventSika : configuration du verrouillage incomplète."
            );
            return;
        }

        config.dataset.ready = "true";

        const SYNC_DELAY = 10000;
        const STATUS_DELAY = 5000;

        let locked = false;
        let initialized = false;
        let deadline = Infinity;
        let activityPending = false;
        let activityBusy = false;
        let statusBusy = false;
        let unlockBusy = false;
        let lastActivitySent = 0;
        let previousFocus = null;
        let previousOverflow = "";

        function redirectToLogin() {
            window.location.replace(urls.login);
        }

        function displayLock() {
            if (!locked) {
                previousFocus = document.activeElement;
                previousOverflow = document.body.style.overflow;
            }

            locked = true;
            activityPending = false;
            document.body.style.overflow = "hidden";

            if (typeof dialog.showModal !== "function") {
                window.location.replace(urls.unlock);
                return;
            }

            if (!dialog.open) {
                try {
                    dialog.showModal();
                    password.focus();
                } catch (error) {
                    window.location.replace(urls.unlock);
                }
            }
        }

        function hideLock() {
            locked = false;
            password.value = "";
            errorBox.textContent = "";
            document.body.style.overflow = previousOverflow;

            if (dialog.open) {
                dialog.close();
            }

            if (previousFocus?.isConnected) {
                previousFocus.focus();
            }

            previousFocus = null;
        }

        function applyServerState(data) {
            initialized = true;

            if (data.locked === true) {
                displayLock();
                return;
            }

            if (
                data.locked === false &&
                Number.isFinite(data.remaining_ms)
            ) {
                deadline = Date.now() + data.remaining_ms;

                // Un autre onglet a pu déverrouiller la session.
                if (locked && !unlockBusy) {
                    hideLock();
                }
            }
        }

        async function request(url, body) {
            const controller = new AbortController();
            const timeout = window.setTimeout(
                () => controller.abort(),
                10000
            );

            const headers = {
                "X-Requested-With": "XMLHttpRequest"
            };

            if (body !== undefined) {
                headers["X-CSRFToken"] = csrfInput.value;
            }

            try {
                const response = await fetch(url, {
                    method: body === undefined ? "GET" : "POST",
                    credentials: "same-origin",
                    cache: "no-store",
                    headers,
                    body,
                    signal: controller.signal
                });

                if (response.status === 401) {
                    redirectToLogin();
                    return null;
                }

                const contentType = response.headers.get(
                    "content-type"
                ) || "";

                if (!contentType.includes("application/json")) {
                    throw new Error(
                        response.status === 403
                            ? "Vérification CSRF refusée. Rechargez la page."
                            : "Réponse du serveur invalide."
                    );
                }

                const data = await response.json();

                return { response, data };
            } finally {
                window.clearTimeout(timeout);
            }
        }

        async function checkStatus() {
            if (statusBusy || unlockBusy) return;

            statusBusy = true;

            try {
                const result = await request(urls.status);

                if (!result) return;

                if (result.response.ok) {
                    applyServerState(result.data);
                } else {
                    throw new Error(
                        result.data.error ||
                        "Impossible de vérifier la session."
                    );
                }
            } catch (error) {
                console.warn(
                    "EventSika : vérification de session impossible.",
                    error
                );

                if (locked) {
                    errorBox.textContent =
                        "Connexion au serveur interrompue. " +
                        "Réessayez dans quelques instants.";
                }
            } finally {
                statusBusy = false;
            }
        }

        async function synchronizeActivity() {
            if (
                !initialized ||
                locked ||
                activityBusy ||
                !activityPending ||
                document.hidden
            ) {
                return;
            }

            activityBusy = true;
            activityPending = false;
            lastActivitySent = Date.now();

            try {
                const result = await request(
                    urls.activity,
                    new URLSearchParams()
                );

                if (!result) return;

                if (
                    result.response.ok ||
                    result.response.status === 423
                ) {
                    applyServerState(result.data);
                } else {
                    throw new Error(
                        result.data.error ||
                        "Synchronisation refusée."
                    );
                }
            } catch (error) {
                activityPending = true;

                console.warn(
                    "EventSika : activité non synchronisée.",
                    error
                );
            } finally {
                activityBusy = false;
            }
        }

        async function lockSession() {
            if (locked) return;

            displayLock();

            try {
                const result = await request(
                    urls.lock,
                    new URLSearchParams()
                );

                if (!result) return;

                if (!result.response.ok) {
                    throw new Error(
                        result.data.error ||
                        "Verrouillage non confirmé."
                    );
                }
            } catch (error) {
                errorBox.textContent =
                    "Connexion au serveur interrompue. " +
                    "Le mot de passe reste nécessaire pour continuer.";
            }
        }

        function recordActivity(event) {
            if (
                !event.isTrusted ||
                !initialized ||
                locked ||
                document.hidden
            ) {
                return;
            }

            if (Date.now() >= deadline) {
                void lockSession();
                return;
            }

            activityPending = true;

            if (Date.now() - lastActivitySent >= SYNC_DELAY) {
                void synchronizeActivity();
            }
        }

        [
            "pointerdown",
            "keydown",
            "scroll",
            "touchstart",
            "input"
        ].forEach(eventName => {
            document.addEventListener(
                eventName,
                recordActivity,
                {
                    capture: true,
                    passive: true
                }
            );
        });

        // Échap ne doit pas fermer le verrouillage.
        dialog.addEventListener("cancel", event => {
            event.preventDefault();
        });

        form.addEventListener("submit", async event => {
            event.preventDefault();

            if (unlockBusy) return;

            if (!password.value) {
                errorBox.textContent =
                    "Veuillez saisir votre mot de passe.";
                password.focus();
                return;
            }

            unlockBusy = true;
            submitButton.disabled = true;
            errorBox.textContent = "";

            try {
                const result = await request(
                    urls.unlock,
                    new FormData(form)
                );

                if (!result) return;

                if (
                    result.response.ok &&
                    result.data.success === true
                ) {
                    password.value = "";

                    // Réafficher la page avec la session déverrouillée.
                    window.location.reload();
                    return;
                }

                errorBox.textContent =
                    result.data.error ||
                    "Impossible de déverrouiller la session.";

                password.value = "";
                password.focus();
            } catch (error) {
                errorBox.textContent =
                    error.message ||
                    "Serveur inaccessible. Veuillez réessayer.";
            } finally {
                unlockBusy = false;
                submitButton.disabled = false;
            }
        });

        window.setInterval(() => {
            if (!initialized || locked) return;

            if (Date.now() >= deadline) {
                void lockSession();
                return;
            }

            if (
                activityPending &&
                Date.now() - lastActivitySent >= SYNC_DELAY
            ) {
                void synchronizeActivity();
            }
        }, 1000);

        window.setInterval(() => {
            if (!document.hidden) {
                void checkStatus();
            }
        }, STATUS_DELAY);

        document.addEventListener("visibilitychange", () => {
            if (!document.hidden) {
                void checkStatus();
            }
        });

        window.addEventListener("pageshow", event => {
            if (event.persisted) {
                void checkStatus();
            }
        });

        void checkStatus();
    }

    if (document.readyState === "loading") {
        document.addEventListener(
            "DOMContentLoaded",
            initializeIdleLock,
            { once: true }
        );
    } else {
        initializeIdleLock();
    }
})();