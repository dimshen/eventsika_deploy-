(() => {
    const toggle = document.querySelector('.es-login-theme');

    function reflectTheme() {
        const dark = document.documentElement.dataset.theme !== 'light';
        toggle.textContent = dark ? '☀' : '☾';
        toggle.setAttribute('aria-label', dark ? 'Activer le mode clair' : 'Activer le mode sombre');
        toggle.setAttribute('aria-pressed', String(dark));
    }
    toggle?.addEventListener('click', () => {
        const theme = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
        document.documentElement.dataset.theme = theme;
        try { localStorage.setItem('theme', theme); } catch (_) {}
        reflectTheme();
    });
    if (toggle) reflectTheme();
    document.querySelectorAll('.es-login-password').forEach(button => {
        const input = document.getElementById(button.getAttribute('aria-controls'));
        if (!input) return;
        button.addEventListener('click', () => {
            const visible = input.type === 'password';
            input.type = visible ? 'text' : 'password';
            button.setAttribute('aria-pressed', String(visible));
            button.setAttribute('aria-label', visible ? 'Masquer le mot de passe' : 'Afficher le mot de passe');
        });
    });
})();
