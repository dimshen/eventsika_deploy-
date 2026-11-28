
document.addEventListener("DOMContentLoaded", () => {

    const form = document.getElementById(
        "ticket-reservation-form"
    );

    if (!form) return;

    const ticketSelect = form.querySelector(
        'select[name="ticket"]'
    );

    const quantityInput = form.querySelector(
        'input[name="quantity"]'
    );

    const ticketCards = form.querySelectorAll(
        ".ticket-option[data-ticket-id]"
    );

    const totalElement = document.getElementById(
        "ticket-total"
    );

    const submitButton = document.getElementById(
        "ticket-submit"
    );

    let selectedTicket = null;

    const formatter = new Intl.NumberFormat("fr-FR", {
        maximumFractionDigits: 0
    });

    function updateTotal() {

        const quantity = Number(quantityInput.value);

        if (
            !selectedTicket ||
            !Number.isInteger(quantity) ||
            quantity < 1 ||
            quantity > Number(selectedTicket.dataset.remaining)
        ) {
            totalElement.textContent = "0 Ar";
            submitButton.disabled = true;
            return;
        }

        const price = Number(
            selectedTicket.dataset.price.replace(",", ".")
        );

        const total = price * quantity;

        totalElement.textContent =
            formatter.format(total) + " Ar";

        submitButton.disabled = false;
    }

    ticketCards.forEach(card => {

        const radio = card.querySelector(
            'input[type="radio"]'
        );

        radio.addEventListener("change", () => {

            selectedTicket = card;

            ticketSelect.value = card.dataset.ticketId;

            quantityInput.max = card.dataset.remaining;

            updateTotal();
        });
    });

    quantityInput.addEventListener("input", updateTotal);

    form.addEventListener("submit", event => {

        updateTotal();

        if (submitButton.disabled) {
            event.preventDefault();
        }
    });
});
