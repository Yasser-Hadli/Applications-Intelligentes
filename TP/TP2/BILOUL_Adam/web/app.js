const form = document.querySelector("#prediction");
const output = document.querySelector("#result");
const button = form.querySelector("button");
const features = ["temperature_c", "vibration_mm_s", "load_pct", "runtime_hours"];

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const values = new FormData(form);
    const reading = Object.fromEntries(features.map((name) => [name, Number(values.get(name))]));
    button.disabled = true;
    output.textContent = "Calcul en cours…";
    try {
        const baseUrl = values.get("api_url").replace(/\/$/, "");
        const response = await fetch(baseUrl + "/v1/predict", {
            method: "POST",
            headers: {"Content-Type": "application/json", "X-API-Key": values.get("api_key")},
            body: JSON.stringify(reading),
        });
        const result = await response.json();
        if (!response.ok) {
            throw new Error(typeof result.detail === "string" ? result.detail : `Erreur HTTP ${response.status}`);
        }
        const risk = new Intl.NumberFormat("fr-FR", {style: "percent", maximumFractionDigits: 1});
        const alert = result.alert ? "Alerte de panne" : "Seuil d’alerte non atteint";
        output.textContent = `${alert} · Risque estimé ${risk.format(result.failure_probability)} · Seuil ${risk.format(result.threshold)}`;
    } catch (error) {
        output.textContent = error.message;
    } finally {
        button.disabled = false;
    }
});
