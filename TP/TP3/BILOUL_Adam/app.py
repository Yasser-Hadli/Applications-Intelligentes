from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

from client import call_api

st.title("MaintAI · Surveillance des machines")
url = st.sidebar.text_input("Adresse de l’API", "http://localhost:8000")
key = st.sidebar.text_input("Clé API", type="password")
data_tab, prediction_tab = st.tabs(["Données", "Prédiction"])
with data_tab:
    csv = st.file_uploader("Relevés de capteurs", type="csv")
    default = Path(__file__).resolve().parents[2] / "TP2/BILOUL_Adam/data/sensors.csv"
    if csv or default.exists():
        try:
            df = pd.read_csv(csv or default)
            st.metric("Relevés", len(df))
            st.metric("Pannes", f"{df.failure.mean():.1%}")
            st.dataframe(df.head(100))
            st.scatter_chart(df, x="temperature_c", y="vibration_mm_s", color="failure")
        except (ValueError, KeyError, AttributeError) as exc:
            st.error(f"CSV incompatible : {exc}")
    else:
        st.info("Chargez le CSV généré au TP2.")
with prediction_tab:
    if st.button("Vérifier le service"):
        try:
            st.json(call_api(url, "/health"))
        except httpx.HTTPError as exc:
            st.error(str(exc))
    with st.form("lecture"):
        reading = {name: st.number_input(name, low, high, initial) for name, low, high, initial in [
            ("temperature_c", -40., 150., 72.), ("vibration_mm_s", 0., 50., 6.),
            ("load_pct", 0., 100., 85.), ("runtime_hours", 0., 100000., 15000.)]}
        submit = st.form_submit_button("Estimer le risque")
    if submit:
        try:
            result = call_api(url, "/v1/predict", reading, key)
            st.metric("Probabilité de panne", f"{result['failure_probability']:.1%}")
            st.write("Alerte maintenance" if result["alert"] else "Fonctionnement normal")
            st.caption(f"Seuil {result['threshold']:.0%} · modèle {result['model_version']}")
        except httpx.HTTPError as exc:
            st.error(str(exc))
