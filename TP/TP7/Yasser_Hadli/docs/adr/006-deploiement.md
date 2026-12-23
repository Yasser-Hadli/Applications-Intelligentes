# ADR 006 : déploiement de MaintAI avec une image versionnée

Date : 23/12/2026 · Statut : proposé

## Contexte

Le PC de déploiement doit exécuter l'API et l'interface sans installer Python ni reconstruire le projet. Le modèle et les données de référence doivent rester indépendants de l'image.

## Options étudiées

1. Copier le code et installer Python sur le PC : simple au début, mais les dépendances peuvent différer.
2. Publier une image Docker versionnée et fournir le modèle séparément : environnement reproductible, au prix de la gestion de deux artefacts compatibles.

## Décision

La CI teste le projet puis publie l'image sur GHCR pour un tag `v*`. Le PC récupère cette image avec `deploy/compose.yaml` ; l'artefact CI `maintai-modele` fournit `models/` et `data/sensors.csv`, montés en lecture seule. Un fichier `.env` local contient l'image choisie et la clé API.

Pour revenir en arrière, conserver l'ancienne image et le modèle compatible, remettre son tag dans `MAINTAI_IMAGE`, restaurer si nécessaire le modèle et ses données de référence associés, puis exécuter `docker compose up -d` et vérifier `/health`.

## Conséquences

Docker suffit sur le PC et les versions sont identifiables. Il faut protéger la clé, conserver les artefacts compatibles, gérer l'accès éventuel à GHCR et surveiller le service, les requêtes et la dérive des données.
