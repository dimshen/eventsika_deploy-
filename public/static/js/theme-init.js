(() => {
    try {
        const theme = localStorage.getItem('eventsika-theme') || localStorage.getItem('theme');
        document.documentElement.dataset.theme = theme === 'light' ? 'light' : 'dark';
    } catch (_) { document.documentElement.dataset.theme = 'dark'; }
})();
