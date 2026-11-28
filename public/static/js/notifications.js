
/* ==========================================
   EVENTSIKA - NOTIFICATIONS
========================================== */

document.addEventListener("DOMContentLoaded", () => {

    const badge = document.getElementById(
        "notificationBadge"
    );

    if (!badge) return;

    const countUrl = badge.dataset.countUrl;

    async function updateNotificationCount() {

        try {
            const response = await fetch(countUrl, {
                credentials: "same-origin",
                cache: "no-store"
            });

            if (!response.ok) return;

            const data = await response.json();

            const count = Number(data.count) || 0;

            badge.textContent = count > 99 ? "99+" : count;
            badge.hidden = count === 0;

        } catch (error) {
            console.warn(
                "Notifications indisponibles :",
                error
            );
        }
    }

    updateNotificationCount();

    setInterval(updateNotificationCount, 30000);
});


/* =====================================
   MENU DÉROULANT NOTIFICATIONS
===================================== */

document.addEventListener("DOMContentLoaded", () => {

    const toggle = document.getElementById(
        "notificationToggle"
    );

    const dropdown = document.getElementById(
        "notificationDropdown"
    );

    const wrapper = document.getElementById(
        "notificationWrapper"
    );

    if (!toggle || !dropdown || !wrapper) return;

    function closeDropdown() {
        dropdown.hidden = true;
        toggle.setAttribute("aria-expanded", "false");
    }

    toggle.addEventListener("click", () => {
        const willOpen = dropdown.hidden;

        dropdown.hidden = !willOpen;

        toggle.setAttribute(
            "aria-expanded",
            String(willOpen)
        );
    });

    document.addEventListener("click", (event) => {
        if (!wrapper.contains(event.target)) {
            closeDropdown();
        }
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") {
            closeDropdown();
            toggle.focus();
        }
    });
});
