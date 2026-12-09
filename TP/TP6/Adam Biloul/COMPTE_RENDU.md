# TP6 · Conteneuriser MaintAI

Auteur du rendu : Adam Biloul · Groupe non précisé · 9 décembre 2026

## 1. Mise en place

Docker Desktop fournit le moteur Linux sur macOS. Versions du client et du serveur : 29.9.3. Le premier essai a précédé le démarrage du moteur.

Extraits du terminal. Le test initial a été reproduit sur une copie du projet de départ.

```text
Hello from Docker!
Client: 29.9.3
Server: 29.9.3
================== 5 failed, 33 passed, 4 warnings in 11.38s ===================
```

## 2. Image et conteneur

1. Une image contient le système de fichiers et la commande de démarrage. Un conteneur est une instance de cette image, avec ses processus, son réseau et sa couche de fichiers modifiable.
2. Copier la liste des dépendances avant le code permet de réutiliser la couche d’installation de pip lorsqu’on change seulement le code Python.
3. Le modèle a été sérialisé avec scikit-learn 1.8.0. Une contrainte ouverte pourrait installer une version incompatible au prochain build.
4. MLflow suit les entraînements, DVC versionne les données et pytest exécute les tests. Servir une prédiction ou afficher le tableau de bord ne nécessite aucun de ces outils.

## 3. Construction de l’image

```dockerfile
FROM python:3.11-slim
WORKDIR /app

COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt

COPY maintai ./maintai
COPY ui ./ui
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv
EXPOSE 8000
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Dans le journal du second build, `CACHED` indique que Docker a retrouvé le résultat d’une instruction pour les mêmes entrées. Modifier `maintai/predict.py` invalide la copie du code mais permet de réutiliser l’installation des bibliothèques.

Mesures locales du premier build et du rebuild après ajout d’un commentaire dans une copie de `maintai/predict.py`.

| Construction | Durée | Taille sur disque |
|---|---:|---:|
| Première construction de `maintai:0.4.0` | 8 min 30,31 s | 1,16 Go |
| Après modification de `maintai/predict.py` | 1,68 s | 1,16 Go |

## 4. Lancement du conteneur

```sh
docker run -d --name tp6-modele -p 8000:8000 --env-file .env -v "$PWD/models:/app/models:ro" maintai:0.4.0
```

Sans volume, le chargement du modèle au démarrage échoue. Le processus peut répondre à `/health` et signaler `model_loaded: false`. Une prédiction authentifiée renvoie HTTP 503.

Si Uvicorn écoute sur `127.0.0.1`, son journal indique un démarrage réussi. Cette adresse appartient à la boucle locale du conteneur. Le trafic redirigé depuis le port 8002 de l’hôte arrive sur une autre interface.

Sorties des essais, dans l’ordre : santé avec modèle, prédiction sans clé, prédiction avec clé, santé et prédiction sans volume, puis démarrage sur l’interface de boucle locale.

```text
{"status":"ok","model_loaded":true}
{"detail":"Clé API absente ou invalide"} HTTP 401
{"failure_probability":0.9475,"alert":true,"threshold":0.3,"model_version":"2026-12-09T15:56:15Z"} HTTP 200
{"status":"ok","model_loaded":false}
{"detail":"Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API"} HTTP 503
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
curl: (56) Recv failure: Connection reset by peer
```

## 5. Docker Compose

```yaml
services:
  api:
    build: .
    image: maintai:0.4.0
    env_file: .env
    ports:
      - "8000:8000"
    volumes:
      - ./models:/app/models:ro

  ui:
    image: maintai:0.4.0
    pull_policy: never
    command: ["python", "-m", "streamlit", "run", "ui/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

La barre latérale utilise `http://api:8000`, valeur de `MAINTAI_API_URL` fournie au service UI. Compose résout le nom de service `api` sur le réseau du projet. Dans le conteneur UI, `localhost` désigne l’UI elle-même, où seul Streamlit écoute sur le port 8501.

Services démarrés et essais depuis l’UI (`http://api:8000/health`, puis `http://localhost:8000/health`).

```text
NAME        IMAGE           COMMAND                  SERVICE   CREATED        STATUS        PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       1 second ago   Up 1 second   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        1 second ago   Up 1 second   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
{"status":"ok","model_loaded":true}
httpx.ConnectError: [Errno 111] Connection refused
```

Le formulaire Streamlit a envoyé le relevé (72 °C, 6 mm/s, charge de 85 %, 15 000 h) via le réseau Compose. Il a affiché **95 %**. Après `docker compose down`, `docker compose ps` ne liste plus aucun service.

Suite de tests finale :

```text
======================= 38 passed, 4 warnings in 11.35s ========================
```

## 6. Décision d’architecture

L’API et l’interface partagent une image contenant le code et les bibliothèques aux versions figées. Les volumes en lecture seule et la variable de clé permettent de changer le modèle, les données ou le secret indépendamment de l’image. [ADR 005](docs/adr/005-image-docker.md)

## 7. Questions de compréhension

1. `FROM` apporte Python et le système de base, `RUN pip install` installe les bibliothèques et `COPY` ajoute le code. Au lancement, Compose monte le modèle dans l’API et le CSV dans l’UI, lit la clé depuis `.env` et définit l’URL interne dans l’UI.
2. Une personne qui récupère l’image peut en inspecter les couches. Injecter la clé au lancement évite de la distribuer et permet sa rotation sans reconstruire l’image.
3. Le package Python livre le code, et le suivi MLflow documente le modèle et son entraînement. Docker livre aussi une version de Python, un environnement Linux et une commande de démarrage. Compose décrit les ports, les services et les fichiers à fournir.

## 8. Rendu Git

Avant le commit, `git status --short --untracked-files=all` ne listait aucun secret, modèle, CSV ou fichier MLflow. Vérification des exclusions :

```text
$ git check-ignore .env models/model.joblib data/sensors.csv mlflow.db
.env
models/model.joblib
data/sensors.csv
mlflow.db
```

L’image se reconstruit avec le Dockerfile. [Pull request du TP6](https://github.com/AdamBiloul/tp6/pull/1) · [Tag du rendu](https://github.com/AdamBiloul/tp6/releases/tag/tp6)

## 9. Retour sur les essais

Le cas le plus trompeur était une réponse HTTP 200 de `/health` sans modèle monté. Le champ `model_loaded` et la prédiction authentifiée ont permis de vérifier séparément le démarrage du serveur et sa capacité à prédire.
