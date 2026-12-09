# ADR 005 : le modèle par un volume, une image sans données ni secret

Date : 09/12/2026 · Auteurs : Mohamed BENHAYOUN SADAFI

## Contexte
MaintAI doit tourner sur un serveur où personne ne prépare de `.venv` : l'API et l'interface sont emballées dans l'image `maintai:0.4.0` (Python 3.11, bibliothèques figées, code). Deux questions se posent : le modèle entraîné doit-il entrer dans l'image, et que doit laisser dehors `.dockerignore` ? Le modèle change à chaque entraînement (au TP5, chaque run MLflow et chaque version DVC des données en produit un nouveau), alors que le code et les bibliothèques changent rarement ; et une image, elle, se partage.

## Options étudiées
1. **Le modèle dans l'image** (`COPY models`) : un seul livrable autonome, code et modèle figés ensemble, impossible d'oublier le modèle au lancement. Mais il faut reconstruire l'image à chaque entraînement, on obtient une image par modèle, et le modèle est lisible par quiconque a l'image.
2. **Le modèle par un volume** (`./models:/app/models:ro`) : un nouveau modèle sans reconstruire (redémarrer le conteneur suffit), une seule image pour tous les modèles, une image plus légère et partageable. Mais le modèle se livre à part, oublier le volume donne une API sans modèle (piège 1 : `model_loaded: false`, puis 503), et il faut que le modèle soit écrit par la version de scikit-learn de l'image (1.8.0).
3. **Un `.dockerignore` minimal** (tout le dossier entre dans le contexte) : rien à maintenir. Mais la clé (`.env`) et les données entreraient dans une image partageable, et le `.venv` Windows (887 Mo de paquets inutilisables sous Linux), `mlflow.db` et `mlruns/` alourdiraient le build et l'image.
4. **Un `.dockerignore` strict** (`.venv/`, caches, `.git/`, `tests/`, `data/`, `models/`, `.env`, `mlflow.db`, `mlruns/`, `.dvc/`) : une image qui ne contient que le code et ses bibliothèques, sans secret ni donnée, et un contexte de build petit. Mais les tests ne sont pas dans l'image (on teste sur le PC), et toute nouvelle ressource utile au service doit être prévue (volume ou `COPY`).

## Décision
Options 2 et 4. Le modèle arrive par un volume en lecture seule (`./models:/app/models:ro` dans `compose.yaml`, `-v ...\models:/app/models:ro` avec `docker run`), comme les données (`./data:/app/data:ro`) et la clé (`env_file: .env`). Raison principale : le modèle change à chaque entraînement alors que l'image change rarement ; les séparer évite un build complet (918 s ici) à chaque nouveau modèle. `.dockerignore` exclut le secret, les données, le modèle, le venv et les fichiers MLflow et DVC : l'image ne contient que ce qui sert à faire tourner le service.

## Conséquences
- Nouveau modèle : `python -m maintai.train`, puis redémarrer le conteneur, sans `docker build`.
- Modification du code : reconstruction rapide grâce au cache (31,8 s), sans toucher au modèle.
- Il faut toujours lancer avec le volume du modèle, depuis `TP/TP6`, sinon l'API répond 503 ; `compose.yaml` l'écrit une fois pour toutes.
- À surveiller : le modèle doit être entraîné avec scikit-learn 1.8.0, la version figée dans l'image (`model_info.json` l'indique).
- L'image `maintai:0.4.0` ne contient ni secret ni donnée : elle peut être partagée ; `.env`, `models/` et `data/` restent hors de Git et hors de l'image.
