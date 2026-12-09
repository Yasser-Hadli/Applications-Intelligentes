# Compte rendu · TP6 : conteneuriser MaintAI (Docker, Docker Compose)

**Groupe :** 5 IAD G1  ·  **Membres :** Mohamed BENHAYOUN SADAFI  ·  **Date :** 09/12/2026

---

## 1. Mise en place (dans `TP/TP6`)

Sortie de `docker run hello-world` (première ligne) et de `docker version` (lignes Client et Server) :

```
Hello from Docker!

Client:
 Version:           29.8.2
Server: Docker Desktop 4.95.0 (242831)
 Engine:
  Version:          29.8.2
```

Dernière ligne de `python -m pytest` après la mise en place :

```
5 failed, 33 passed, 4 warnings in 150.42s (0:02:30)
```

## 2. Image et conteneur (pendant le premier build)

1. Quelle différence entre une image et un conteneur ?
   Une image est le résultat figé de `docker build` : un modèle en lecture seule, nommé (`maintai:0.4.0`), qui contient le système, Python, les bibliothèques et le code. Un conteneur est une copie de cette image qui tourne, isolée (ses propres fichiers, son propre réseau). Une même image peut lancer plusieurs conteneurs : au sprint 2, `maintai:0.4.0` lance à la fois `api` et `ui`.
2. Pourquoi `COPY requirements-docker.txt` est-il placé avant `COPY maintai` ?
   Chaque instruction crée une couche, et Docker réutilise les couches en cache jusqu'à la première qui change. `pip install` est l'étape lente (724 s ici) et la liste des bibliothèques change rarement, alors que le code change souvent. En copiant d'abord `requirements-docker.txt` seul, une modification du code n'invalide que les couches `COPY maintai` et `COPY ui` : le second build a pris 31,8 s au lieu de 918 s.
3. Pourquoi `requirements-docker.txt` contient-il `scikit-learn==1.8.0` et pas `scikit-learn>=1.5` ?
   Le modèle `model.joblib` est un objet scikit-learn sérialisé par la version 1.8.0 (`"sklearn_version": "1.8.0"` dans `model_info.json`). Le charger avec une autre version donne un `InconsistentVersionWarning`, voire une erreur ou des prédictions différentes (TP4). Avec `>=1.5`, chaque build installerait la dernière version disponible : l'image ne serait plus reproductible et pourrait ne plus lire le modèle.
4. Pourquoi ni `mlflow`, ni `dvc`, ni `pytest` dans l'image ?
   L'image sert le modèle (l'API et l'interface) : on n'y entraîne pas (MLflow, DVC) et on n'y teste pas (pytest), cela se fait sur le PC. Les ajouter alourdirait l'image (le paquet `mlflow` seul fait 72 Mo sans ses dépendances ; le venv complet du PC fait 887 Mo, contre 685 Mo de bibliothèques dans l'image), rallongerait le build et ajouterait des dépendances inutiles, donc autant de failles possibles.

## 3. Sprint 1 : le Dockerfile

Votre `Dockerfile` :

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

| Build | Durée | Taille de l'image (`docker images`) |
|---|---|---|
| premier build | 918 s (dont 724 s pour `RUN pip install`) | 1.13 GB (260 MB compressée) |
| après une modification de `maintai/predict.py` | 31,8 s | 1.13 GB (260 MB compressée) |

Que signifie `CACHED` dans le journal du second build ?

```
#6 [2/6] WORKDIR /app
#6 CACHED
#7 [3/6] COPY requirements-docker.txt .
#7 CACHED
#8 [4/6] RUN pip install --no-cache-dir -r requirements-docker.txt
#8 CACHED
#9 [5/6] COPY maintai ./maintai
#9 DONE 2.6s
#10 [6/6] COPY ui ./ui
#10 DONE 0.5s
```

`CACHED` signifie que Docker a réutilisé la couche du build précédent sans réexécuter l'instruction, parce que l'instruction et les fichiers qu'elle copie n'ont pas changé. Ici `WORKDIR`, `COPY requirements-docker.txt` et surtout `RUN pip install` sont en cache ; la modification de `predict.py` n'invalide que `COPY maintai` et la couche suivante `COPY ui`, refaites en quelques secondes.

## 4. Sprint 1 : lancer un conteneur

Votre commande `docker run` :

```
docker run -d --name maintai-api -p 8000:8000 --env-file .env -v "${PWD}\models:/app/models:ro" maintai:0.4.0
```

| Essai | Réponse |
|---|---|
| `GET /health` | 200 `{"status":"ok","model_loaded":true}` |
| `POST /v1/predict` sans clé | 401 `{"detail":"Clé API absente ou invalide"}` |
| `POST /v1/predict` avec la clé | 200 `{"failure_probability":0.9553,"alert":true,"threshold":0.3,"model_version":"2026-12-09T15:17:38Z"}` |

**Piège 1.** Sans l'option `-v ...models...`, que répondent `/health` et `/v1/predict` ? Pourquoi ?

```
GET /health                   -> 200 {"status":"ok","model_loaded":false}
POST /v1/predict avec la clé  -> 503 {"detail":"Modèle non chargé : lancez python -m maintai.train puis redémarrez l'API"}
docker exec maintai-api ls /app/models
ls: cannot access '/app/models': No such file or directory
```

`/health` répond `model_loaded: false` et `/v1/predict` répond 503 « Modèle non chargé ». L'image ne contient pas le modèle (`models/` est dans `.dockerignore`) : sans le volume, `/app/models` n'existe pas dans le conteneur, `Predictor.load` lève `FileNotFoundError` et l'API démarre quand même, mais sans modèle.

**Piège 2.** Avec `--host 127.0.0.1`, que disent `docker logs test` et `http://localhost:8002/health` ? Pourquoi ?

```
docker logs test
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)

curl http://localhost:8002/health
curl: (52) Empty reply from server
```

Les logs montrent que l'API tourne, mais à l'adresse `127.0.0.1:8000`, et le PC reçoit une réponse vide. Dans un conteneur, 127.0.0.1 désigne le conteneur lui-même : uvicorn n'accepte que les connexions venues de l'intérieur. Docker transmet le port publié (`-p 8002:8000`) à l'interface réseau du conteneur, pas à son 127.0.0.1, donc la connexion est coupée. Depuis l'intérieur du conteneur, la même URL répond (`{"status":"ok",...}`). D'où `--host 0.0.0.0` dans le `CMD` : écouter sur toutes les interfaces.

## 5. Sprint 2 : Docker Compose

Votre `compose.yaml` :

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
    command: ["python", "-m", "streamlit", "run", "ui/app.py",
              "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
    environment:
      MAINTAI_API_URL: http://api:8000
    ports:
      - "8501:8501"
    volumes:
      - ./data:/app/data:ro
    depends_on:
      - api
```

Sortie de `docker compose ps` :

```
NAME        IMAGE           COMMAND                  SERVICE   CREATED          STATUS          PORTS
tp6-api-1   maintai:0.4.0   "uvicorn maintai.api…"   api       44 seconds ago   Up 41 seconds   0.0.0.0:8000->8000/tcp, [::]:8000->8000/tcp
tp6-ui-1    maintai:0.4.0   "python -m streamlit…"   ui        43 seconds ago   Up 38 seconds   0.0.0.0:8501->8501/tcp, [::]:8501->8501/tcp
```

Quelle URL affiche la barre latérale de l'interface ? D'où vient-elle ?

`http://api:8000`. Elle vient de la variable d'environnement `MAINTAI_API_URL`, définie pour le service `ui` dans `compose.yaml` (`environment:`) ; `ui/app.py` la lit avec `os.getenv("MAINTAI_API_URL", "http://localhost:8000")` comme valeur par défaut du champ.

Résultat des deux commandes `docker compose exec ui ...` (avec `api` puis avec `localhost`). Pourquoi la seconde échoue-t-elle ?

```
docker compose exec ui python -c "import httpx; print(httpx.get('http://api:8000/health').text)"
{"status":"ok","model_loaded":true}

docker compose exec ui python -c "import httpx; print(httpx.get('http://localhost:8000/health').text)"
httpx.ConnectError: [Errno 111] Connection refused
```

Compose place les deux services sur un même réseau (`tp6_default`) où chacun est joignable par son nom : `api` désigne le conteneur de l'API. Dans le conteneur `ui`, `localhost` désigne le conteneur `ui` lui-même, où rien n'écoute sur le port 8000 : connexion refusée. Dans le navigateur, `localhost` est le PC, où Docker publie le port 8000 de l'API (`ports: "8000:8000"`).

Dernière ligne de `python -m pytest` à la fin du sprint 2 :

```
38 passed, 4 warnings in 200.36s (0:03:20)
```

## 6. Décision : l'ADR 005

Dans `docs/adr/005-image-docker.md`. Résumez ici votre décision en deux phrases :

Le modèle n'est pas dans l'image : il arrive au lancement par un volume en lecture seule (`./models:/app/models:ro`), comme les données et la clé (`env_file`), si bien qu'un nouvel entraînement ne demande pas de reconstruire l'image. `.dockerignore` laisse dehors le secret, les données, le modèle, le venv et les fichiers MLflow/DVC, pour une image légère et sans fuite, qui ne contient que le code et ses bibliothèques.

## 7. Questions de compréhension

1. Qu'est-ce qui entre dans l'image, et qu'est-ce qui arrive au lancement ? Donnez le moyen pour chaque élément.
   Dans l'image (par le Dockerfile) : le système et Python 3.11 (`FROM python:3.11-slim`), les bibliothèques figées (`RUN pip install -r requirements-docker.txt`), le code `maintai/` et `ui/` (`COPY`), les chemins par défaut (`ENV`) et la commande de l'API (`CMD`). Au lancement : le modèle (volume `-v ...\models:/app/models:ro`, ou `volumes:` du service `api`), les données (volume `./data:/app/data:ro` du service `ui`), la clé API (`--env-file .env`, ou `env_file:`), l'URL de l'API pour l'interface (`environment:`) et la commande de l'interface (`command:`).
2. Pourquoi la clé API n'est-elle jamais dans l'image ?
   Une image se partage (registre, copie entre machines) et tout ce qu'elle contient se lit : il suffit de lancer `env` dedans ou de regarder ses couches (`docker history`). Une clé écrite dans l'image serait donc donnée à tous ceux qui ont l'image, et la changer obligerait à reconstruire. Passée au lancement par `.env` (ni dans Git, ni dans l'image), elle reste sur la machine qui exécute. Vérifié : `env` dans `maintai:0.4.0` ne montre que `MAINTAI_MODELS_DIR` et `MAINTAI_DATA_PATH`.
3. Livrer un modèle (TP4, TP5) : qu'est-ce que Docker ajoute à la liste ?
   Au TP4 : le code, le modèle et les versions exactes des bibliothèques ; au TP5 : le suivi MLflow et les données versionnées avec DVC. Docker ajoute l'environnement d'exécution complet : le système, Python 3.11 et les bibliothèques figées, emballés dans l'image `maintai:0.4.0`, avec leur recette (`Dockerfile`, `compose.yaml`) versionnée dans Git. Le modèle, les données et la clé restent en dehors et arrivent au lancement.

## 8. Le rendu Git

- Lien de la pull request : pas de pull request, le groupe pousse directement sur la branche `TP` de https://github.com/Yasser-Hadli/Applications-Intelligentes (dossier `TP/TP6/BENHAYOUN_SADAFI_Mohamed`)
- Le tag `tp6` existe sur GitHub : oui
- `git status` avant le commit : `.env`, `models/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

Comment livrer le modèle sur un vrai serveur, où il n'y a pas de dossier `models` local à monter : faut-il le copier à côté, le récupérer depuis MLflow au démarrage, ou faire une image par modèle ?
