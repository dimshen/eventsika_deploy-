
document.addEventListener("DOMContentLoaded", () => {

    const reader = document.getElementById("qr-reader");
    const startButton = document.getElementById("start-scanner");
    const stopButton = document.getElementById("stop-scanner");
    const codeInput = document.getElementById("ticket-code");
    const status = document.getElementById("scanner-status");

    if (
        !reader ||
        !startButton ||
        !stopButton ||
        !codeInput ||
        !status
    ) {
        console.error("Éléments du scanner introuvables.");
        return;
    }

    let scanner = null;
    let scanning = false;
    let starting = false;
    let stopping = false;
    let processing = false;

    const uuidPattern =
        /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

    function setStatus(message) {
        status.textContent = message;
    }

    function updateButtons() {
        startButton.disabled = scanning || starting || stopping;
        stopButton.disabled = !scanning || stopping;
    }

    async function stopScanner() {

        if (!scanner || !scanning || stopping) {
            return;
        }

        stopping = true;
        updateButtons();

        try {
            await scanner.stop();

            scanning = false;
            setStatus("Caméra désactivée.");

        } catch (error) {
            console.error("Erreur arrêt caméra :", error);
            setStatus("Impossible d'arrêter la caméra.");

        } finally {
            stopping = false;
            updateButtons();
        }
    }

    async function startScanner() {

        if (scanning || starting || stopping) {
            return;
        }

        if (typeof Html5Qrcode === "undefined") {
            setStatus(
                "La bibliothèque Html5Qrcode n'est pas chargée."
            );
            return;
        }

        starting = true;
        processing = false;
        updateButtons();

        try {
            if (!scanner) {
                scanner = new Html5Qrcode("qr-reader");
            }

            await scanner.start(
                { facingMode: "environment" },
                {
                    fps: 10,
                    qrbox: {
                        width: 230,
                        height: 230
                    }
                },

                async (decodedText) => {

                    if (processing || stopping) {
                        return;
                    }

                    const code = decodedText.trim();

                    if (!uuidPattern.test(code)) {
                        setStatus("QR Code non reconnu.");
                        return;
                    }

                    processing = true;
                    codeInput.value = code;

                    setStatus(
                        "QR Code détecté. Vérifiez puis validez l'entrée."
                    );

                    await stopScanner();

                    codeInput.focus();
                    processing = false;
                },

                () => {
                    // Aucun QR Code détecté.
                }
            );

            scanning = true;

            setStatus(
                "Caméra active : placez le QR Code dans le cadre."
            );

        } catch (error) {

            console.error("Erreur caméra :", error);

            scanning = false;

            setStatus(
                "Impossible d'accéder à la caméra. " +
                "Vérifiez les autorisations et HTTPS."
            );

        } finally {
            starting = false;
            updateButtons();
        }
    }

    startButton.addEventListener("click", startScanner);

    stopButton.addEventListener("click", stopScanner);

    window.addEventListener("pagehide", () => {
        if (scanner && scanning) {
            scanner.stop().catch(console.error);
        }
    });

    updateButtons();
});
