# Compte rendu · TP7 : intégration continue, surveillance et déploiement

**Groupe :** 5 IAD G1  ·  **Membres :** Mohamed BENHAYOUN SADAFI  ·  **Date :** 23/12/2026

---

## 1. Mise en place (dans `TP/TP7`)

Où se trouve votre fichier `ci.yml` dans le dépôt (chemin complet depuis la racine) ?

`.github/workflows/ci.yml`, à la racine du dépôt personnel https://github.com/mohamed314159/Running-github-test ; le projet est dans `TP/TP7`, d'où `working-directory: TP/TP7` dans le fichier.

Dernière ligne de `python -m pytest` après la mise en place :

```
8 failed, 42 passed
```

## 2. Sprint 1 : le fichier ci.yml

Votre fichier `ci.yml` (les deux jobs) :

```yaml
jobs:
  test:
    runs-on: ubuntu-latest             # une machine Linux neuve, prêtée par GitHub
    steps:
      - uses: actions/checkout@v5      # 1. récupérer le code du commit
      - uses: actions/setup-python@v6  # 2. installer Python, comme sur nos PC
        with:
          python-version: "3.11"
          cache: pip
          cache-dependency-path: TP/TP7/requirements.txt
      - run: pip install -r requirements.txt   # 3. les bibliothèques, versions figées
      - run: pip install -e .
      - run: ruff check maintai tests ui       # 4. le style et les erreurs simples
      - run: python -m maintai.dataset         # 5. les données et le modèle
      - run: python -m maintai.train
      - run: python -m pytest
      - uses: actions/upload-artifact@v6       # 7. le modèle produit, téléchargeable depuis la page du run
        with:
          name: maintai-modele
          path: |
            TP/TP7/models/
            TP/TP7/data/sensors.csv

  image:
    needs: test                        # seulement si les tests sont verts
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

Le premier run (push « TP7 : starter et sprint 1 » sur `main`) :

| Question | Réponse |
|---|---|
| lien du run (onglet Actions) | https://github.com/mohamed314159/Running-github-test/actions/runs/49859087550 |
| durée | 1 min 15 s (job `test` : 1 min 12 s) |
| étape en échec | `Run python -m pytest` |
| étapes et job « skipped » | l'étape `actions/upload-artifact@v6` et tout le job `image` |
| tests en échec (journal de l'étape rouge) | les 5 de `tests/test_monitoring.py` : `5 failed, 45 passed, 4 warnings in 11.29s` |

```
FAILED tests/test_monitoring.py::test_each_request_is_logged_with_its_status_and_duration - StopIteration
FAILED tests/test_monitoring.py::test_stats_count_requests_and_server_errors - assert 0 == (0 + 3)
FAILED tests/test_monitoring.py::test_each_prediction_is_written_to_the_log - FileNotFoundError: [Errno 2] No such file or directory: '/tmp/pytest-of-runner/pytest-0/maintai0/logs/predictions.jsonl'
FAILED tests/test_monitoring.py::test_hotter_machines_drift_on_temperature_only - assert False
FAILED tests/test_monitoring.py::test_drift_command_exit_code - assert 0 == 1
```

**Piège.** Avec `ci.yml` resté dans `TP/TP7/.github/workflows/`, que montre l'onglet Actions ? Pourquoi ?

Rien : aucun run ne démarre, l'onglet propose seulement de créer un workflow. GitHub ne lit les workflows que dans `.github/workflows/` à la racine du dépôt ; un `.github` placé dans un sous-dossier est un dossier ordinaire.

Pourquoi ne faut-il pas fusionner une pull request rouge ?

Le rouge dit qu'au moins une vérification échoue sur le code proposé : ici 5 tests. Fusionner mettrait ce code cassé sur `main`, que tout le monde récupère et d'où partent les images publiées ; le job `image` ne tournerait d'ailleurs pas (`needs: test`). On corrige d'abord sur la branche, jusqu'au vert.

## 3. Sprint 2 : surveiller

Trois lignes de `docker compose logs api` :

```
api-1  | INFO:     ... "POST /v1/predict HTTP/1.1" 200 OK
api-1  | ... INFO POST /v1/predict 200 … ms
api-1  | INFO:     ... "GET /stats HTTP/1.1" 200 OK
```

Réponse de `GET /stats` après vos essais :

```
{"requests":101,"errors":0,"mean_latency_ms":…,"by_status":{"200":101}}
```

| Relevés envoyés | Commande | Sortie de `python -m maintai.drift` (variable, écart) | Code de sortie |
|---|---|---|---|
| normaux | `simulate --key ...` | `temperature_c 0.02`, `vibration_mm_s 0.06`, `load_pct 0.02`, `runtime_hours 0.12` : « Pas de dérive. » | 0 |
| puis plus chauds | `simulate --key ... --hotter 15 --seed 2` | `temperature_c 0.76 DÉRIVE`, `vibration_mm_s 0.03`, `load_pct 0.04`, `runtime_hours 0.13` | 1 |

Le run après le sprint 2 (push « TP7 : sprint 2 » sur `main`) : https://github.com/mohamed314159/Running-github-test/actions/runs/49861183063, 2 min 45 s (job `test` 1 min 30 s, job `image` 1 min 4 s), vert, avec l'artefact `maintai-modele`.

## 4. Sprint 3 : publier et déployer

Le nom complet de l'image publiée (dernière ligne de l'étape « Publier l'image ») :

```
Image publiée : ghcr.io/mohamed314159/maintai:v0.5.0
```

Run du tag `v0.5.0` : https://github.com/mohamed314159/Running-github-test/actions/runs/49864821661 (vert).

Sur le PC de déploiement (prénom du membre : Mohamed), sortie de `docker compose ps` après le retour arrière : les services `api` et `ui` tournent sur l'image `maintai:0.5.0`.

| Essai | Adresse utilisée | Réponse |
|---|---|---|
| `GET /health` | `http://localhost:8000/health` | `{"status":"ok","model_loaded":true}` |
| l'interface Streamlit | `http://localhost:8501` | l'interface s'affiche |
| `simulate --url ... --hotter 15` | `http://localhost:8000` | 50 relevés envoyés |

Le déploiement a été fait sur mon propre PC, dans un dossier séparé du projet (`%USERPROFILE%\maintai-prod`), et non depuis un autre PC.

Sortie de `docker compose exec api python -m maintai.drift` sur le PC de déploiement :

```
  temperature_c    écart  1.48   DÉRIVE
```

Pourquoi l'écart de `temperature_c` est-il plus grand ici qu'au sprint 2, pour des relevés aussi chauds ?

Le déploiement part d'un journal vide : il ne contient que les 50 relevés plus chauds, dont la moyenne est loin de celle de l'entraînement. Au sprint 2, le journal contenait d'abord 50 relevés normaux puis 50 chauds ; la moyenne des 100 était à mi-chemin, d'où un écart environ deux fois plus petit (0,76 contre 1,48).

Mise à jour puis retour arrière :

| Étape | Valeur de `MAINTAI_IMAGE` | Version affichée dans `/docs` | Durée |
|---|---|---|---|
| version 1 | `maintai:0.5.0` | 0.5.0 | — |
| version 2 | `maintai:0.5.1` | 0.5.1 | ≈ 65 s |
| retour arrière | `maintai:0.5.0` | 0.5.0 | ≈ 65 s |

Que faut-il sur le PC de déploiement ? Qu'est-ce qui n'y est **pas** ?

Il faut Docker, `compose.yaml`, un `.env` (nom de l'image et clé API), le dossier `models/` et les données ; l'image vient du registre. Il n'y a pas le code source, ni Python, ni le venv, ni les tests, ni Git.

## 5. Comparaison : MLflow + Docker + GitHub Actions, Kubeflow, Azure ML

| Critère | Notre chaîne (MLflow, DVC, Docker, Actions) | Kubeflow | Azure ML |
|---|---|---|---|
| Où ça tourne | nos PC et les machines prêtées par GitHub | un cluster Kubernetes (chez soi ou dans un cloud) | le cloud Microsoft Azure |
| Ce qu'il faut installer ou payer | des outils gratuits ; Actions gratuit dans une limite de minutes | un cluster Kubernetes à installer et à maintenir | un abonnement Azure, paiement au calcul et au stockage |
| Suivi des expériences | MLflow | Kubeflow Pipelines (métadonnées des runs), souvent avec MLflow | intégré (runs, métriques ; compatible MLflow) |
| Pipeline d'entraînement planifié | à écrire nous-mêmes (Actions planifié, scripts) | Kubeflow Pipelines | pipelines Azure ML, planifiables |
| Mise en service du modèle | image Docker + `docker compose` | KServe sur le cluster | points de terminaison gérés |
| Surveillance | `/stats`, journal JSONL, `maintai.drift` faits main | à ajouter (Prometheus, Grafana…) | surveillance des données et du modèle intégrée |
| Quand ça vaut la complexité | une petite équipe, un ou deux modèles | beaucoup de modèles et une équipe qui maîtrise déjà Kubernetes | une entreprise déjà sur Azure, qui veut un service géré |

Pour MaintAI aujourd'hui, que recommandez-vous, et à partir de quand changeriez-vous d'avis ?

Notre chaîne : un seul modèle, une petite équipe, un déploiement sur un PC ; elle est gratuite et chaque pièce est comprise. Je changerais d'avis quand il faudra réentraîner automatiquement plusieurs modèles, servir beaucoup de clients ou plusieurs sites, ou si l'entreprise utilise déjà Azure.

## 6. Décision : l'ADR 006

L'image est construite et publiée par la CI sur ghcr.io pour chaque tag `v*`, et le PC de déploiement la récupère par son nom dans `.env` (`MAINTAI_IMAGE`), tandis que le modèle, les données et la clé restent sur le PC et arrivent par des volumes et `.env`. Pour revenir en arrière, on remet l'ancien tag dans `MAINTAI_IMAGE` et on relance `docker compose up -d`.

## 7. Questions de compréhension

1. Intégration continue : que vérifie-t-elle, et que ne vérifie-t-elle pas ?
   À chaque push et pull request, sur une machine neuve : que les bibliothèques s'installent, que le code respecte `ruff`, que les données et le modèle se construisent, que les tests passent et que l'image Docker se construit. Elle ne vérifie pas que le modèle est bon sur les vraies données de l'usine, ni ce que les tests ne couvrent pas, ni le comportement en service (dérive, charge, panne).
2. Pourquoi l'image n'est-elle publiée que pour un tag `v*`, et pas à chaque push ?
   Un tag marque une version choisie et stable, avec un nom fixe (`v0.5.0`) qu'on peut déployer et vers lequel on peut revenir. Publier à chaque push remplirait le registre d'images intermédiaires, éventuellement non testées en service, sans nom clair.
3. Le mot de passe de ghcr.io n'apparaît nulle part dans `ci.yml`. D'où vient-il ?
   De `secrets.GITHUB_TOKEN` : un jeton créé par GitHub pour chaque run, qui expire à la fin du run ; `permissions: packages: write` l'autorise à publier. Il est passé à `docker login` par l'entrée standard et masqué dans les journaux.
4. `/health` répond `ok` mais les prédictions sont fausses. Lequel des trois niveaux de surveillance peut le voir ?
   Aucun directement pour la vérité, mais la surveillance des données (la dérive, `maintai.drift`) est celle qui peut le signaler : si les relevés ne ressemblent plus à ceux de l'entraînement, le modèle se trompe probablement. `/health` dit seulement que l'API tourne, et `/stats` compte les requêtes et les erreurs HTTP, pas la qualité des réponses.

## 8. Le rendu Git

- Lien de la pull request : pas de pull request ; le groupe pousse directement sur la branche `TP` de https://github.com/Yasser-Hadli/Applications-Intelligentes (dossier `TP/TP7/BENHAYOUN_SADAFI_Mohamed`). La CI tourne dans le dépôt personnel https://github.com/mohamed314159/Running-github-test.
- La CI est verte : oui (run du sprint 2 et run du tag `v0.5.0`)
- Le tag `tp7` existe sur GitHub : oui
- `git status` avant le commit : `.env`, `models/`, `logs/` ou `data/*.csv` apparaissaient-ils ? non

## 9. Ce qui reste flou

Comment la dérive devrait-elle déclencher un réentraînement automatiquement, sans qu'un modèle moins bon parte en service ?
