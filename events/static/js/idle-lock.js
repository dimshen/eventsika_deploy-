(() => {
    'use strict';
    async function init() {
        const config = document.getElementById('esIdleConfig');
        if (!config || config.dataset.ready) return;
        config.dataset.ready = 'true';
        const dialog = document.getElementById('esIdleDialog');
        const form = document.getElementById('esIdleForm');
        const password = document.getElementById('esIdlePassword');
        const error = document.getElementById('esIdleError');
        const button = form.querySelector('button');
        const csrf = form.querySelector('[name=csrfmiddlewaretoken]').value;
        let locked = false;
        let deadline = Infinity;
        let lastSent = 0;
        let pending = false;
        let busy = false;
        function displayLock() {
            locked = true;
            if (!dialog.open) dialog.showModal();
        }
        dialog.addEventListener('cancel', event => event.preventDefault());
        async function call(url, body) {
            const response = await fetch(url, {
                method: body === undefined ? 'GET' : 'POST',
                credentials: 'same-origin', cache: 'no-store',
                headers: {'X-Requested-With': 'XMLHttpRequest', 'X-CSRFToken': csrf},
                body,
            });
            if (response.status === 401) {window.location.replace(config.dataset.login); return null;}
            const data = await response.json();
            if (data.locked) displayLock();
            else if (Number.isFinite(data.remaining_ms)) deadline = Date.now() + data.remaining_ms;
            return {response, data};
        }
        async function status() {
            try {await call(config.dataset.status);} catch (_) { /* Réessayer au prochain contrôle. */ }
        }
        async function activity() {
            if (locked || busy || !pending || document.hidden) return;
            busy = true;
            pending = false;
            lastSent = Date.now();
            try {await call(config.dataset.activity, new URLSearchParams());}
            catch (_) {pending = true;}
            finally {busy = false;}
        }
        async function lock() {
            if (locked) return;
            displayLock();
            try {await call(config.dataset.lock, new URLSearchParams());}
            catch (_) {error.textContent = 'Connexion au serveur interrompue. Réessayez pour déverrouiller.';}
        }
        ['pointerdown', 'keydown', 'scroll', 'touchstart', 'input'].forEach(name => {
            document.addEventListener(name, event => {
                if (!event.isTrusted || locked) return;
                if (Date.now() >= deadline) {lock(); return;}
                pending = true;
                if (Date.now() - lastSent > 10000) activity();
            }, {passive: true, capture: true});
        });
        setInterval(() => {
            if (!locked && Date.now() >= deadline) lock();
            else if (Date.now() - lastSent > 10000) activity();
        }, 1000);
        setInterval(status, 5000);
        document.addEventListener('visibilitychange', () => {if (!document.hidden) status();});
        form.addEventListener('submit', async event => {
            event.preventDefault();
            button.disabled = true;
            error.textContent = '';
            try {
                const result = await call(config.dataset.unlock, new FormData(form));
                if (result?.data.success) {
                    password.value = '';
                    window.location.reload();
                } else {
                    error.textContent = result?.data.error || 'Impossible de vérifier le mot de passe.';
                    password.value = '';
                    password.focus();
                }
            } catch (_) {error.textContent = 'Serveur inaccessible. Veuillez réessayer.';}
            finally {button.disabled = false;}
        });
        await status();
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init, {once: true});
    else init();
})();
