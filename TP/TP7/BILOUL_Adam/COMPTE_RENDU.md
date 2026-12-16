# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** G1  ·  **Membres :** Adam Biloul  ·  **Date :** 16/12/2026


---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`

Dernière ligne de `python -m pytest` après la mise en place :

```
8 failed, 42 passed, 4 warnings in 31.74s
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
name: ci

on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:

defaults:
  run:
    working-directory: TP/TP7

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5

      - uses: actions/setup-python@v6
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt

      - run: pip install -r requirements.txt
      - run: pip install -e .
      - run: ruff check maintai tests ui
      - run: python -m maintai.dataset
      - run: python -m maintai.train
      - run: python -m pytest

      - uses: actions/upload-artifact@v6
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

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

Le premier run de la pull request :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | [Premier run](https://github.com/AdamBiloul/MaintAI-TP7/actions/runs/49846275015) |
| durée | 1 min 34 s |
| étape en échec | Run python -m pytest |
| étapes et job « skipped » | actions/upload-artifact@v6, Post Run actions/setup-python@v6 et job image |
| tests en échec | 5 failed, 45 passed, 4 warnings in 14.55s |

Les cinq tests en échec sont :

- test_each_request_is_logged_with_its_status_and_duration
- test_stats_count_requests_and_server_errors
- test_each_prediction_is_written_to_the_log
- test_hotter_machines_drift_on_temperature_only
- test_drift_command_exit_code

Ces erreurs concernent les fonctionnalités de monitoring du Sprint 2.
Le job image est ignoré car il dépend du succès du job test grâce à needs: test.

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Aucune exécution de ce workflow ne sera déclenchée car GitHub Actions recherche les workflows dans le dossier .github/workflows situé à la racine du dépôt.

---

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1 | 2026-12-16 17:38:13,895 INFO POST /v1/predict 200 1.3 ms
api-1 | 2026-12-16 17:38:13,897 INFO POST /v1/predict 200 1.3 ms
api-1 | 2026-12-16 17:39:07,983 INFO GET /stats 200 0.9 ms
```

Réponse de `GET /stats` après vos essais :

```json
{
    "requests": 101,
    "errors": 0,
    "mean_latency_ms": 1.7,
    "by_status": {
        "200": 101
    }
}
```

L'API a traité 101 requêtes avec succès, sans erreur serveur,
avec une latence moyenne de 1,7 ms.

### Détection de dérive

| Relevés envoyés | Commande | Sortie de python -m maintai.drift | Code de sortie |
|---|---|---|---|
| Normaux | `python -m maintai.simulate --key "$MAINTAI_API_KEY"` | temperature_c = 0.02, vibration_mm_s = 0.06, load_pct = 0.02, runtime_hours = 0.12. Pas de dérive. | 0 |
| Puis plus chauds | `python -m maintai.simulate --key "$MAINTAI_API_KEY" --hotter 15 --seed 2` | temperature_c = 0.76 (DÉRIVE), vibration_mm_s = 0.03, load_pct = 0.04, runtime_hours = 0.13. | 1 |

### Interprétation

Lors de la première simulation, 50 relevés normaux ont été
envoyés à l'API et 10 alertes ont été générées. Aucune dérive
n'a été détectée.

Lors de la deuxième simulation, 50 relevés supplémentaires
avec une augmentation de 15 °C ont été envoyés, générant
19 alertes.

Les 100 relevés cumulés ont été comparés aux 5 000 relevés
d'entraînement. La température présente un écart de 0,76,
supérieur au seuil fixé à 0,5. Une dérive est donc détectée
uniquement sur cette variable.

Le code de sortie 1 permet de signaler automatiquement
cette dérive. Il faut vérifier les capteurs et envisager
un réentraînement du modèle si nécessaire.

### Le run de la pull request après le Sprint 2

- Lien : [GitHub Actions - Run 4](https://github.com/AdamBiloul/MaintAI-TP7/actions/runs/49857364437)
- Durée estimée : 2 min 22 s
- Résultat : Success
- Tests : 50 passed, 4 warnings in 11.63s
- Job test : réussi
- Job image : réussi
- Artefact généré : maintai-modele

---

## 4. Sprint 3 : publier et déployer

### Publication de l'image Docker

Nom complet de l'image publiée :

```
ghcr.io/adambiloul/maintai:v0.5.0
```

L'image a été construite et publiée automatiquement sur GitHub
Container Registry après la création du tag v0.5.0.

- [Run de publication v0.5.0](https://github.com/AdamBiloul/MaintAI-TP7/actions/runs/49863585667)
- [Run de publication v0.5.1](https://github.com/AdamBiloul/MaintAI-TP7/actions/runs/49869038484)

### Déploiement

Membre : Adam Biloul

Conformément aux indications du professeur, le déploiement
a été réalisé sur ma propre machine dans un dossier indépendant
nommé maintai-prod, séparé du code source.

Sortie de `docker compose ps` (colonnes principales) :

```
NAME                  IMAGE                                  SERVICE   STATUS          PORTS
maintai-prod-api-1    ghcr.io/adambiloul/maintai:v0.5.0     api       Up 10 seconds   8000->8000
maintai-prod-ui-1     ghcr.io/adambiloul/maintai:v0.5.0     ui        Up 10 seconds   8501->8501
```

### Vérification des services

| Essai | Adresse utilisée | Réponse |
|---|---|---|
| GET /health | http://localhost:8000/health | {"status":"ok","model_loaded":true} |
| Interface Streamlit | http://localhost:8501 | Interface accessible, 5000 relevés, taux de panne de 13,6 % et température moyenne de 59,8 °C |
| Simulation avec +15 °C | http://localhost:8000 | 50 relevés envoyés et 16 alertes générées |

### Surveillance en production

Sortie de `docker compose exec api python -m maintai.drift` :

```
50 relevés reçus, comparés à 5000 relevés d'entraînement
temperature_c    écart 1.48   DÉRIVE
vibration_mm_s   écart 0.06   ok
load_pct         écart 0.02   ok
runtime_hours    écart 0.12   ok
Dérive sur : temperature_c. Vérifiez les capteurs, puis réentraînez si besoin.
```

Code de sortie : 1

### Pourquoi l'écart était-il plus petit au Sprint 2 ?

Lors du Sprint 2, les 50 relevés normaux et les 50 relevés
plus chauds étaient enregistrés dans le même journal.
La moyenne était donc calculée sur 100 relevés, ce qui
réduisait l'effet de l'augmentation de température.

En production, le journal contenait uniquement les 50 relevés
plus chauds. L'écart obtenu est donc de 1,48 contre 0,76
lors du Sprint 2.

### Mise à jour puis retour arrière

| Étape | Valeur de MAINTAI_IMAGE | Version affichée dans /docs | Durée |
|---|---|---|---|
| Version 1 | ghcr.io/adambiloul/maintai:v0.5.0 | 0.5.0 | Non chronométrée |
| Version 2 | ghcr.io/adambiloul/maintai:v0.5.1 | 0.5.1 | 24 secondes |
| Retour arrière | ghcr.io/adambiloul/maintai:v0.5.0 | 0.5.0 | 3 secondes |

Pour effectuer la mise à jour, j'ai modifié la variable
MAINTAI_IMAGE dans le fichier .env puis téléchargé la nouvelle
image avec docker compose pull et relancé les conteneurs.

Pour le retour arrière, j'ai remis la version v0.5.0 dans
le fichier .env puis exécuté docker compose up -d.

Le retour arrière a été plus rapide car l'ancienne image
était déjà présente sur ma machine.

Après le rollback, Swagger affiche de nouveau la version
0.5.0 et la route /health confirme que le modèle est chargé.

### Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est pas nécessaire ?

Les éléments nécessaires sont :

- Docker et Docker Compose ;
- le fichier compose.yaml ;
- le fichier .env contenant la configuration ;
- l'image Docker publiée sur GHCR ;
- le dossier models contenant le modèle entraîné ;
- le dossier data contenant les données de référence ;
- le dossier logs pour conserver les prédictions.

Le déploiement ne nécessite pas d'installer Python, pip
ou les bibliothèques du projet directement sur la machine.
Il ne nécessite pas non plus de cloner le dépôt GitHub,
de disposer du Dockerfile ou de reconstruire l'image.
Le code et les dépendances sont intégrés dans l'image Docker.

---

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | En local, sur un serveur Docker et sur les machines GitHub Actions | Sur un cluster Kubernetes local ou cloud | Principalement sur le cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | Python, Docker, MLflow, DVC et GitHub. Coût faible pour notre TP | Kubernetes, Kubeflow et les ressources du cluster à maintenir | Abonnement Azure et paiement des ressources utilisées |
| Suivi des expériences | MLflow enregistre les paramètres, métriques et modèles. DVC versionne les données | Suivi des exécutions, expériences et métadonnées des pipelines | Suivi intégré des expériences avec MLflow |
| Pipeline d'entraînement planifié | GitHub Actions avec une planification cron à ajouter au workflow | Kubeflow Pipelines avec des exécutions récurrentes | Azure ML Pipelines avec des déclencheurs planifiés |
| Mise en service du modèle | API FastAPI dans une image Docker publiée sur GHCR | Déploiement sur Kubernetes avec KServe | Endpoints managés en temps réel ou par lots |
| Surveillance | Logs, route /stats, /health et détection de dérive personnalisée | Intégration avec Prometheus, Grafana et des outils de surveillance des modèles | Azure Monitor et surveillance des modèles, notamment la dérive des données |
| Quand ça vaut la complexité | Petits projets et équipes réduites | Plusieurs modèles, entraînements complexes et infrastructure Kubernetes existante | Projets nécessitant des ressources cloud évolutives et des services managés |

### Recommandation pour MaintAI

Pour MaintAI, je recommande de conserver la solution actuelle
basée sur MLflow, DVC, Docker et GitHub Actions.

Elle répond aux besoins du projet. Le modèle est relativement
simple, les données sont de petite taille et le déploiement
est réalisable sur une seule machine. Les tests automatisés
et le retour arrière fonctionnent correctement.

J'envisagerais Kubeflow si le projet devait gérer plusieurs
modèles avec des entraînements distribués sur Kubernetes.

Azure ML serait intéressant si l'entreprise utilisait déjà
Azure et souhaitait automatiser davantage la gestion des
ressources, le déploiement et la surveillance des modèles.

---

## 6. Décision : l'ADR 006

J'ai choisi de publier l'image Docker sur GHCR et de récupérer
séparément le modèle et les données depuis les artefacts du
même workflow GitHub Actions.

Pour revenir à une version précédente, il suffit de modifier
la variable MAINTAI_IMAGE dans le fichier .env et de relancer
Docker Compose, en restaurant également le modèle associé
si celui-ci a changé.

Document détaillé : [ADR 006](https://github.com/AdamBiloul/MaintAI-TP7/blob/main/TP/TP7/docs/adr/006-deploiement.md)

---

## 7. Questions de compréhension

### 1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?

L'intégration continue vérifie automatiquement la qualité
du code avec Ruff, l'installation des dépendances,
la génération des données, l'entraînement du modèle,
les tests avec pytest et la construction de l'image Docker.

Dans notre projet, les 50 tests ont réussi sur GitHub Actions.

Cependant, elle ne garantit pas que le modèle donnera toujours
de bonnes prédictions sur de nouvelles données réelles.
Elle ne garantit pas non plus que l'application restera
disponible en production. Une surveillance après le déploiement
reste donc nécessaire.

### 2. Pourquoi l'image n'est-elle publiée que pour un tag v*, et pas à chaque push ?

Un tag permet d'identifier une version précise de l'application.

Publier une image à chaque modification produirait beaucoup
de versions intermédiaires et compliquerait leur gestion.

Avec les tags v0.5.0 et v0.5.1, il est possible de choisir
la version à déployer et de revenir facilement à une version
précédente en cas de problème.

### 3. Le mot de passe de ghcr.io n'apparaît nulle part dans ci.yml. D'où vient-il ?

GitHub Actions fournit automatiquement un jeton temporaire
appelé GITHUB_TOKEN pour chaque job du workflow.

Ce jeton est accessible avec l'expression `${{ secrets.GITHUB_TOKEN }}`.
Il permet de s'authentifier auprès de GHCR sans enregistrer
de mot de passe directement dans le dépôt.

La permission packages: write autorise la publication de l'image.

### 4. /health répond ok mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?

C'est le troisième niveau, celui de la surveillance du modèle.

Le premier niveau vérifie la disponibilité du service avec
la route /health.

Le deuxième niveau surveille les requêtes, les codes HTTP,
les erreurs et les temps de réponse.

Le troisième niveau analyse les données reçues par le modèle
et permet de détecter une dérive par rapport aux données
d'entraînement.

Dans notre simulation, une augmentation de 15 °C a provoqué
une dérive de 1,48 écart-type alors que l'API fonctionnait
toujours correctement.

Toutefois, une dérive ne prouve pas que les prédictions sont
fausses. Pour mesurer réellement la perte de performance,
il faut comparer les prédictions aux résultats réels lorsque
ceux-ci deviennent disponibles.

---

## 8. Le rendu Git

- Dépôt GitHub : [MaintAI-TP7](https://github.com/AdamBiloul/MaintAI-TP7)
- Lien de la pull request : [Pull request 3](https://github.com/AdamBiloul/MaintAI-TP7/pull/3)
- La CI est verte sur la pull request : oui
- Le tag `tp7` existe sur GitHub : oui
- Avant le commit, les fichiers `.env`, `models/`, `logs/` et `data/*.csv` apparaissaient-ils dans git status ? Non.

Les fichiers sensibles et les données générées sont exclus
du dépôt grâce au fichier .gitignore.

## 9. Ce qui reste flou

Ce TP m'a permis de comprendre les différentes étapes
de l'intégration continue, de la surveillance et du
déploiement d'une application de machine learning.

Un point que je souhaiterais approfondir concerne le choix
du seuil de détection de dérive. Dans ce TP, le seuil est
fixé à 0,5 écart-type. Dans un environnement réel, il serait
intéressant de déterminer comment adapter ce seuil aux
différents capteurs afin de limiter les fausses alertes.

Je souhaiterais également approfondir l'automatisation
du réentraînement lorsqu'une dérive persistante est détectée,
avec une validation du nouveau modèle avant sa mise en production.