# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe et membres :** Yasser Hadli · **Date indiquée :** 16/12/2026

Les résultats indiqués comme « à réaliser » demandent une exécution GitHub Actions ou une autre machine : ils ne sont pas inventés. Le projet source local initial était fourni sans répertoire `.git`.

## 1. Mise en place

Le workflow livré se trouve dans `TP/TP7/Yasser_Hadli/.github/workflows/ci.yml`. Il ne sera pas exécuté automatiquement à cet emplacement : pour l'activer, il faudrait installer une copie dans `.github/workflows/` à la racine du dépôt, après autorisation. L'exemple est configuré pour le chemin individuel et la branche `TP`.

Dernière ligne de `python -m pytest -q` : `1 failed, 49 passed, 5 warnings in 220.18s` lors du premier lancement : une ancienne version 0.4.0 du package était installée, alors que le code est en 0.5.0. Après installation du package local : `50 passed, 5 warnings in 209.28s (0:03:29)`.

Vérification de la copie destinée au dépôt, le 23/12/2026 : `50 passed, 5 warnings in 98.11s (0:01:38)`. Ruff et la construction locale de l'image Docker ont également réussi.

## 2. Sprint 1 : intégration continue

Le workflow réalisé est :

```yaml
# Intégration continue de MaintAI (TP7).
# GitHub ne lit ce fichier qu'à la racine du dépôt : .github/workflows/ci.yml
# Exemple à installer à la racine du dépôt pour l'activer ; cette copie est un livrable.
# À chaque push sur TP et à chaque pull request : lint, entraînement, tests, image Docker.
# À chaque tag v* (v0.5.0, v0.5.1...) : l'image est en plus publiée sur ghcr.io.

name: ci

on:
  push:
    branches: [TP]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7/Yasser_Hadli

jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/Yasser_Hadli/requirements.txt
      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/Yasser_Hadli/models/
            TP/TP7/Yasser_Hadli/data/sensors.csv

  image:
    needs: test
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write
    steps:
      - uses: actions/checkout@v5
      - run: docker build -t maintai:ci .
      - name: Publier l'image (tags v* seulement)
        if: startsWith(github.ref, 'refs/tags/v')
        run: |
          IMAGE=ghcr.io/${GITHUB_REPOSITORY_OWNER,,}/maintai:${GITHUB_REF_NAME}
          echo "${{ secrets.GITHUB_TOKEN }}" | docker login ghcr.io -u "${{ github.actor }}" --password-stdin
          docker tag maintai:ci "$IMAGE"
          docker push "$IMAGE"
          echo "Image publiée : $IMAGE"
```

| Premier run de la pull request | Résultat |
|---|---|
| Lien, durée, étape en échec, étapes ignorées, tests en échec | À relever si une pull request est créée et le workflow installé à la racine. |

GitHub ne détecte les workflows que dans `.github/workflows` à la racine du dépôt. Un fichier situé uniquement dans `TP/TP7/.github/workflows` ne déclenche donc pas ce workflow si `TP/TP7` est un sous-dossier. Une pull request rouge signale qu'au moins une vérification a échoué : la fusion pourrait introduire une régression ou un build inutilisable.

## 3. Sprint 2 : surveillance

Le middleware mesure le temps de chaque requête, enregistre méthode, chemin, statut et durée et met à jour `/stats`. Les prédictions sont enregistrées en JSONL. La dérive compare les moyennes aux données d'entraînement, en unités d'écart-type, avec un seuil de 0,5 et au moins 30 relevés.

Essai local avec Uvicorn sur `127.0.0.1:18077` (les mesures suivantes ne sont pas des sorties Docker). Trois lignes observées :

```text
POST /v1/predict 200 59.9 ms
POST /v1/predict 200 40.8 ms
POST /v1/predict 200 19.4 ms
```

Réponse `/stats` après les essais :

```json
{"requests":101,"errors":0,"mean_latency_ms":70.5,"by_status":{"200":101}}
```

| Relevés | Résultat de dérive | Code |
|---|---|---|
| 50 normaux, seed 1 | température 0,02 ; vibration 0,06 ; charge 0,02 ; durée 0,12 : aucune dérive | 0 |
| Puis 50 plus chauds de 15 °C, seed 2, soit 100 au total | température 0,76 : dérive ; vibration 0,03 ; charge 0,04 ; durée 0,13 | 1 |

Les simulations ont produit respectivement 10 et 19 alertes. Les écarts sont exprimés en écarts-types de la référence.

Run de pull request après le sprint 2 : à réaliser sur GitHub (lien, durée et résultat à relever).

## 4. Sprint 3 : publication et déploiement

| Vérification | Résultat |
|---|---|
| Construction locale de l'image | `docker build -t maintai:tp7-local .` : construction locale réussie ; publication non effectuée. |
| Image publiée sur GHCR | À réaliser après publication d'un tag `v*` ; nom attendu `ghcr.io/<compte>/maintai:<tag>`. |
| `docker compose ps` sur le PC de déploiement | À réaliser sur ce PC. |
| `/health`, interface sur le port 8501, simulation depuis un autre PC | À réaliser depuis un second PC ; relever les adresses et les réponses. |
| `docker compose exec api python -m maintai.drift` sur le PC de déploiement | À réaliser après les simulations distantes. |
| Mise à jour et retour arrière | À réaliser avec deux images et modèles compatibles ; noter les tags, versions `/docs` et durées. |

Si le premier essai contient à la fois des relevés normaux et chauds alors que le second ne contient que des relevés chauds, le mélange réduit le déplacement moyen de la température. Le résultat exact dépend des relevés réellement présents dans chaque journal.

Le PC a besoin de Docker et Compose, du fichier `deploy/compose.yaml`, d'un `.env` local, du modèle, des données de référence et de l'accès à l'image GHCR. Il n'a pas besoin de Python installé sur l'hôte ni du code source ; Python et le code sont dans l'image. Les journaux sont stockés dans `logs/`.

## 5. Comparaison des solutions

| Critère | MLflow, DVC, Docker, Actions | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | PC/serveur Docker et runners GitHub | Kubernetes, sur site ou cloud | Service Azure et ressources de calcul Azure |
| Installation ou coût | Installer et entretenir les outils ; calcul et stockage à payer selon l'usage | Cluster et composants à exploiter ; coût de l'infrastructure | Abonnement Azure ; calcul, stockage et réseau facturés selon les ressources |
| Expériences | MLflow suit paramètres, métriques et artefacts ; DVC versionne les données | Pipelines suit exécutions, métriques et artefacts | Suivi des expériences et modèles dans l'espace Azure ML |
| Entraînement planifié | À configurer, par exemple avec une planification Actions | Pipelines et exécutions récurrentes à configurer | Pipelines et planification gérés par Azure ML |
| Mise en service | Image Docker et Compose ; opération manuelle ici | Service de modèles avec composants adaptés, par exemple KServe | Points de terminaison en ligne ou batch |
| Surveillance | `/health`, logs, `/stats` et dérive simple ; exploitation à organiser | Outils de supervision à intégrer et administrer | Azure Monitor, métriques, journaux et alertes ; surveillance du modèle à configurer |
| Complexité utile | Petit projet ou équipe | Plusieurs équipes, charges importantes et expertise Kubernetes | Besoin d'un service cloud intégré et d'une exploitation managée |

Pour MaintAI aujourd'hui, je recommande la chaîne actuelle : elle suffit pour apprendre et sert une petite application. Je réévaluerais ce choix avec plusieurs modèles, des entraînements fréquents, une forte charge ou des exigences élevées de disponibilité ; le choix dépendrait aussi du budget et de l'expertise de l'équipe.

Sources : [Kubeflow Pipelines](https://www.kubeflow.org/docs/components/pipelines/overview/), [architecture Kubeflow](https://www.kubeflow.org/docs/started/architecture/), [déploiement Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/concept-endpoints-online?view=azureml-api-2), [surveillance Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-monitor-online-endpoints?view=azureml-api-2), [coûts Azure ML](https://learn.microsoft.com/en-us/azure/machine-learning/how-to-manage-optimize-cost?view=azureml-api-2).

## 6. Décision : ADR 006

La CI construit l'image et la publie sur GHCR pour un tag `v*` ; le PC récupère l'image et reçoit séparément l'artefact contenant modèle et données. Pour revenir en arrière, on remet le tag précédent dans `.env`, on restaure le modèle et les données compatibles si nécessaire, puis on relance Compose et on vérifie le service. Voir `docs/adr/006-deploiement.md`.

## 7. Questions de compréhension

1. La CI vérifie ici le lint, la génération de données, l'entraînement, les tests et la construction de l'image. Elle ne garantit ni l'absence de bugs ni la qualité des prédictions sur de vraies données ou le bon fonctionnement sur le PC distant.
2. Un tag `v*` identifie une version destinée à être publiée ; les autres changements restent testés sans créer une nouvelle version publiée.
3. Le workflow utilise le `GITHUB_TOKEN` fourni par GitHub Actions, avec la permission `packages: write` ; aucun mot de passe personnel n'est écrit dans le fichier.
4. La surveillance du modèle peut signaler une dérive des entrées, mais ne prouve pas que les prédictions sont fausses. Pour mesurer effectivement leur qualité, il faut récupérer les résultats réels et comparer les prédictions aux étiquettes.
