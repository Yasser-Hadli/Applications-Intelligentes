# TP2 — MaintAI

**Adam Biloul**

MaintAI estime le risque de panne d’une machine d’après sa température, sa vibration, sa charge et son nombre d’heures de fonctionnement. Les relevés d’entraînement sont synthétiques. Le risque produit par le modèle sert à illustrer le fonctionnement de l’API.

## Installation sur macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Données, entraînement et tests

```bash
python -m maintai.dataset
python -m maintai.train
python -m pytest
```

La génération crée `data/sensors.csv`. L’entraînement utilise 80 % des observations et évalue le modèle sur les 20 % restants. Les métriques sont dans `models/metrics.json` et les paramètres de prédiction dans `models/model_info.json`.

## API et client web

Copier `.env.example` vers `.env`, puis choisir une valeur pour `MAINTAI_API_KEY`.

```bash
cp .env.example .env
python -m uvicorn maintai.api.main:app --reload --env-file .env
```

- `GET /health` indique si le modèle est chargé.
- `POST /v1/predict` attend un relevé JSON et l’en-tête `X-API-Key`.
- Swagger est disponible sur [localhost:8000/docs](http://localhost:8000/docs).

Dans un deuxième terminal ouvert dans le dossier du TP, lancer `python3 -m http.server 5500 -d web`. Ouvrir [localhost:5500](http://localhost:5500), saisir la clé et valider le formulaire.

## Structure

| Chemin | Contenu |
| --- | --- |
| `maintai/` | Génération des relevés, entraînement et prédiction |
| `maintai/api/` | Routes FastAPI, validation et clé API |
| `web/` | Formulaire de test HTML, CSS et JavaScript |
| `tests/` | Tests HTTP avec pytest |
| `docs/adr/` | Décision d’architecture |

[TP2 de référence](https://github.com/Yasser-Hadli/Applications-Intelligentes/tree/TP/TP/TP2/BENHAYOUN_SADAFI_Mohamed)
