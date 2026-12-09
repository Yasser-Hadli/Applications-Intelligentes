# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Membre :** Yasser Hadli · **Date :** 09/12/2026

## 1. Mise en place

Première ligne de `docker run --rm hello-world` et versions Docker :

```text
Hello from Docker!
Client: 28.5.1 | Server: 28.5.1
```

Les tests Docker ciblés ont été exécutés :

```text
python -m pytest tests/test_docker.py -q
6 passed in 29.25s
```

Après installation du package avec `python -m pip install -e .`, la suite complète donne :

```text
python -m pytest -q
38 passed, 5 warnings in 93.06s (0:01:33)
```

## 2. Image et conteneur

1. Une **image** est un modèle immuable contenant l'application et ses dépendances. Un **conteneur** est une instance en cours d'exécution de cette image, avec sa configuration, ses ports et ses montages.
2. Les dépendances sont copiées et installées avant le code pour réutiliser la couche Docker en cache quand seul le code change.
3. `scikit-learn==1.8.0` impose la version prévue pour le modèle sérialisé ; une plage comme `>=1.5` pourrait installer une autre version et provoquer des incompatibilités.
4. MLflow et DVC servent au suivi et au versionnement ; pytest sert aux tests. Ils ne sont pas nécessaires pour servir l'API et l'interface, donc les exclure réduit l'image et ses dépendances.

## 3. Sprint 1 : le Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements-docker.txt .
RUN pip install --no-cache-dir -r requirements-docker.txt
COPY maintai/ maintai/
COPY app.py app.py
ENV MAINTAI_MODELS_DIR=/app/models \
    MAINTAI_DATA_PATH=/app/data/sensors.csv
EXPOSE 8000 8501
CMD ["uvicorn", "maintai.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Le premier build a réussi avec `docker build -t maintai:0.4.0 .`. La taille affichée par `docker image ls` est **1,13 GB**. Sa durée exacte n'a pas été relevée. Un second build, réalisé dans une copie temporaire avec un commentaire ajouté à `maintai/predict.py`, a pris **4,7 secondes** et produit une image de **1,13 GB**. Les couches précédant la copie du code ont été réutilisées (`CACHED`).

`CACHED` signifie que Docker réutilise le résultat d'une étape inchangée, par exemple l'installation des dépendances lorsque `requirements-docker.txt` n'a pas changé.

## 4. Sprint 1 : lancer un conteneur

Commande prévue dans PowerShell, après création de `.env` et du modèle :

```powershell
docker run --rm --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}/models:/app/models:ro" maintai:0.4.0
```

L'image a été vérifiée avec le client de test FastAPI dans un conteneur et une clé de test, sans montage de modèle, puis avec les services Compose et le modèle existant :

| Essai | Résultat observé |
|---|---|
| `GET /health` | `{"status": "ok", "model_loaded": false}` |
| `POST /v1/predict` sans clé | HTTP 401 |
| `POST /v1/predict` avec clé, sans modèle | HTTP 503 |
| `GET /health` avec modèle | HTTP 200, `model_loaded: true` |
| `POST /v1/predict` avec clé et modèle | HTTP 200, probabilité `0.9475`, alerte `true`, seuil `0.3` |

Sans montage du dossier `models`, l'image ne contient pas le modèle : `/health` indique `model_loaded: false` et la prédiction authentifiée renvoie 503. Si aucune clé n'est configurée, l'API renvoie 500 pour les routes protégées.

Avec `--host 127.0.0.1`, les journaux indiquent `Uvicorn running on http://127.0.0.1:8000` et l'accès depuis le PC sur le port publié 8002 échoue (`RemoteProtocolError`). Uvicorn écoute sur l'interface locale du conteneur ; `0.0.0.0` permet l'accès via son réseau.

## 5. Sprint 2 : Docker Compose

Le fichier [compose.yaml](compose.yaml) définit deux services utilisant la même image :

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
    command: ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

- `api` publie `8000:8000`, charge `.env` et monte `./models` en lecture seule.
- `ui` publie `8501:8501`, monte `./data` en lecture seule et utilise `MAINTAI_API_URL=http://api:8000`.

La barre latérale affiche par défaut `http://api:8000` dans Compose, car elle lit cette variable d'environnement. Sur le réseau Compose, `api` est le nom du service API ; `localhost` dans le conteneur UI désigne le conteneur UI lui-même. Une requête vers `localhost:8000` depuis UI ne vise donc pas l'API.

Les deux services étaient déjà démarrés et utilisent l'image construite :

```text
NAME        IMAGE           SERVICE   STATUS   PORTS
tp6-api-1   maintai:0.4.0   api       Up       0.0.0.0:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   ui        Up       0.0.0.0:8501->8501/tcp
```

Depuis le conteneur UI, une requête HTTP vers `http://api:8000/health` renvoie `200 {"status":"ok","model_loaded":true}` ; vers `http://localhost:8000/health`, elle échoue avec `httpx.ConnectError: [Errno 111] Connection refused`. L'interface répond également `200 ok` sur `http://localhost:8501/_stcore/health` depuis le PC.

## 6. Décision : l'ADR 005

Voir [ADR 005](docs/adr/005-image-docker.md). Une seule image Python contient le code et les dépendances d'exécution de l'API et de Streamlit, avec deux services Compose et des commandes distinctes. Les données, le modèle et la clé sont fournis au lancement par montages et fichier d'environnement.

## 7. Questions de compréhension

1. L'image contient Python, les bibliothèques de `requirements-docker.txt`, `maintai/` et `app.py`, copiés lors du build. Au lancement, les données et le modèle sont montés en lecture seule, et la configuration de l'API est chargée depuis `.env`.
2. La clé n'entre pas dans l'image grâce à `.dockerignore` ; elle est fournie au conteneur au lancement, ce qui évite de la distribuer avec les couches de l'image.
3. Docker ajoute une image reproductible du code et de son environnement d'exécution, ainsi qu'une configuration de lancement et de communication entre services. Le modèle reste un artefact à fournir séparément et sa compatibilité avec les bibliothèques doit être surveillée.


## 9. Points à terminer

Les services fonctionnent avec les données, le modèle et le fichier `.env` présents. La durée exacte du premier build et les informations de rendu Git restent à renseigner lorsqu'elles seront disponibles.
